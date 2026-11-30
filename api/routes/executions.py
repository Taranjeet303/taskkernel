from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from api.schemas import ExecutionResponse, ExecutionLogResponse, PaginatedExecutionResponse, PaginatedExecutionLogResponse
from db.session import get_db
from models.models import Script, Execution, ExecutionStatus, ExecutionLog
from datetime import datetime, timezone, timedelta

from worker.tasks import run_script_execution_task
router = APIRouter()

# Maximum time an execution can remain RUNNING before being considered stuck.
EXECUTION_TIMEOUT_SECONDS = 360

def cleanup_stuck_execution(db: Session, execution: Execution):
    if execution.status != ExecutionStatus.RUNNING:
        return

    if execution.started_at is None:
        return

    now = datetime.now(timezone.utc)
    cutoff = now - timedelta(seconds=EXECUTION_TIMEOUT_SECONDS)

    updated = (
        db.query(Execution)
        .filter(
            Execution.id == execution.id,
            Execution.status == ExecutionStatus.RUNNING,
            Execution.started_at <= cutoff,
        )
        .update(
            {
                Execution.status: ExecutionStatus.FAILED,
                Execution.error_type: "WORKER_LOST",
                Execution.exception_type: None,
                Execution.error_message: (
                    "Worker appears to have been lost while executing this script."
                ),
                Execution.error_line: None,
                Execution.error_col: None,
                Execution.finished_at: now,
            },
            synchronize_session=False,
        )
    )

    db.commit()
    db.refresh(execution)

def cleanup_stuck_executions(db: Session):
    now = datetime.now(timezone.utc)

    cutoff = now - timedelta(
        seconds=EXECUTION_TIMEOUT_SECONDS
    )

    updated = (
        db.query(Execution)
        .filter(
            Execution.status == ExecutionStatus.RUNNING,
            Execution.started_at <= cutoff,
        )
        .update(
            {
                Execution.status: ExecutionStatus.FAILED,
                Execution.error_type: "WORKER_LOST",
                Execution.exception_type: None,
                Execution.error_message: (
                    "Worker appears to have been lost "
                    "while executing this script."
                ),
                Execution.error_line: None,
                Execution.error_col: None,
                Execution.finished_at: now,
            },
            synchronize_session=False,
        )
    )

    db.commit()

    return updated    

@router.post("/scripts/{script_id}/run", response_model=ExecutionResponse)
def run_script(
    script_id: UUID,
    db: Session = Depends(get_db)
):
    # 1. Find the saved script
    script = (
        db.query(Script)
        .filter(Script.id == script_id)
        .first()
    )

    if script is None:
        raise HTTPException(
            status_code=404,
            detail="Script not found"
        )

    # 2. Create execution record
    execution = Execution(
        script_id=script.id,
        status=ExecutionStatus.SUBMITTED
    )

    db.add(execution)
    db.commit()
    db.refresh(execution)

    # 3. Send execution to Celery
    run_script_execution_task.delay(
        str(execution.id)
    )

    # 4. Return immediately
    return execution

@router.get(
    "/executions/{execution_id}",
    response_model=ExecutionResponse
)
def get_execution(
    execution_id: UUID,
    db: Session = Depends(get_db)
):
    execution = (
        db.query(Execution)
        .filter(Execution.id == execution_id)
        .first()
    )

    if execution is None:
        raise HTTPException(
            status_code=404,
            detail="Execution not found"
        )
    cleanup_stuck_execution(db, execution)

    return execution


@router.get(
    "/executions",
    response_model=PaginatedExecutionResponse
)
def list_executions(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    status: ExecutionStatus | None = Query(default=None),
    script_id: UUID | None = Query(default=None),
    error_type: str | None = Query(default=None),
    db: Session = Depends(get_db),
):
    # 1. Clean up stale executions
    cleanup_stuck_executions(db)

    # 2. Build base query
    query = db.query(Execution)

    # 3. Apply optional filters
    if status is not None:
        query = query.filter(
            Execution.status == status
        )

    if script_id is not None:
        query = query.filter(
            Execution.script_id == script_id
        )

    if error_type is not None:
        query = query.filter(
            Execution.error_type == error_type
        )

    # 4. Count matching executions
    total = query.count()

    # 5. Apply ordering and pagination
    executions = (
        query
        .order_by(
            Execution.started_at.desc().nulls_last(),
            Execution.id.desc(),
        )
        .offset(offset)
        .limit(limit)
        .all()
    )

    # 6. Return paginated response
    return {
        "items": executions,
        "total": total,
        "limit": limit,
        "offset": offset,
    }

@router.get(
    "/executions/{execution_id}/logs",
    response_model=PaginatedExecutionLogResponse
)
def get_execution_logs(
    execution_id: UUID,
    limit: int = Query(default=20, ge=1, le=100),
    after_seq: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    # 1. Verify execution exists
    execution = (
        db.query(Execution)
        .filter(Execution.id == execution_id)
        .first()
    )

    if execution is None:
        raise HTTPException(
            status_code=404,
            detail="Execution not found"
        )

    # 2. Fetch logs after the cursor
    logs = (
        db.query(ExecutionLog)
        .filter(
            ExecutionLog.execution_id == execution_id,
            ExecutionLog.sequence > after_seq,
        )
        .order_by(ExecutionLog.sequence.asc())
        .limit(limit + 1)
        .all()
    )

    # 3. Check whether more logs exist
    has_more = len(logs) > limit

    # 4. Remove the extra record
    logs = logs[:limit]

    # 5. Calculate the next cursor
    next_after_seq = (
        logs[-1].sequence if logs else after_seq
    )

    # 6. Return paginated response
    return {
        "items": logs,
        "limit": limit,
        "after_seq": after_seq,
        "next_after_seq": next_after_seq,
        "has_more": has_more,
    }