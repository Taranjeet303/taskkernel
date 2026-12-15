from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.orm import Session, load_only

from api.schemas import ExecutionResponse, ExecutionLogResponse, PaginatedExecutionResponse, PaginatedExecutionLogResponse
from db.session import get_db
from models.models import Script, Execution, ExecutionStatus, ExecutionLog
from datetime import datetime, timezone, timedelta
from pydantic import AwareDatetime
from api.services.trace_builder import build_execution_trace
from api.schemas import ExecutionTraceResponse, ErrorEnvelope
from worker.tasks import run_script_execution_task
from api.rate_limiter import enforce_rate_limit
from flowscript.security import (
    is_playground_mode,
    PLAYGROUND_EXECUTION_RATE_LIMIT,
)
from api.visitor import get_visitor_id
from api.queue_limits import (
    enforce_queue_capacity,
    acquire_queue_lock,
)
import logging

router = APIRouter()
logger = logging.getLogger(__name__)

MAX_TRACE_LOGS = 5000
# Maximum time an execution can remain RUNNING before being considered stuck.
EXECUTION_TIMEOUT_SECONDS = 360
def owned_execution_query(
    db: Session,
    visitor_id: str | None,
):
    query = db.query(Execution)

    if is_playground_mode():
        query = query.filter(
            Execution.script.has(
                Script.owner_id == visitor_id
            )
        )

    return query


def get_owned_execution(
    db: Session,
    execution_id: UUID,
    visitor_id: str | None,
):
    execution = (
        owned_execution_query(db, visitor_id)
        .filter(Execution.id == execution_id)
        .first()
    )

    if execution is None:
        raise HTTPException(
            status_code=404,
            detail="Execution not found",
        )

    return execution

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

def cleanup_stuck_executions(
    db: Session,
    visitor_id: str | None,
):
    now = datetime.now(timezone.utc)

    cutoff = now - timedelta(
        seconds=EXECUTION_TIMEOUT_SECONDS
    )

    updated = (
        owned_execution_query(db, visitor_id)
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

@router.post(
    "/scripts/{script_id}/run",
    response_model=ExecutionResponse,
    description=(
        "Submit a saved FlowScript script for asynchronous execution. "
        "Creates an execution record with SUBMITTED status and "
        "dispatches the task to a Celery worker. Returns immediately "
        "with the execution ID and initial status."
    ),
    responses={
        404: {
            "model": ErrorEnvelope,
            "description": "Script not found"
        },
        429: {
            "model": ErrorEnvelope,
            "description": "Rate limit exceeded"
        },
        503: {
            "model": ErrorEnvelope,
            "description": "Rate limiting service unavailable"
        },
    }
)
def run_script(
    script_id: UUID,
    request: Request,
    db: Session = Depends(get_db),
    visitor_id: str | None = Depends(get_visitor_id),
):
    # 0. Enforce playground rate limit
    enforce_rate_limit(
        request,
        action="run_script",
        limit=PLAYGROUND_EXECUTION_RATE_LIMIT,
    )
    if is_playground_mode():
       acquire_queue_lock(db)

    # 1. Find the saved script
    query = db.query(Script).filter(
        Script.id == script_id
    )

    if is_playground_mode():
        query = query.filter(
            Script.owner_id == visitor_id
        )

    script = query.first()

    if script is None:
        raise HTTPException(
            status_code=404,
            detail="Script not found"
        )
    # Enforce playground queue capacity
    enforce_queue_capacity(db, visitor_id)

    # 2. Create execution record
    execution = Execution(
        script_id=script.id,
        status=ExecutionStatus.SUBMITTED
    )

    db.add(execution)
    db.commit()
    db.refresh(execution)

    # 3. Send execution to Celery
    try:
        run_script_execution_task.delay(
            str(execution.id)
        )

    except Exception:
        logger.exception(
            "Failed to dispatch execution %s",
            execution.id,
        )

        db.query(Execution).filter(
            Execution.id == execution.id,
            Execution.status == ExecutionStatus.SUBMITTED,
        ).update(
            {
                Execution.status: ExecutionStatus.FAILED,
                Execution.error_type: "SYSTEM_ERROR",
                Execution.exception_type: "DispatchError",
                Execution.error_message: (
                    "Failed to submit execution to worker."
                ),
                Execution.finished_at: datetime.now(timezone.utc),
            },
            synchronize_session=False,
        )

        db.commit()

        raise HTTPException(
            status_code=503,
            detail="Execution service temporarily unavailable.",
        )

    # 4. Return immediately
    return execution

@router.get(
    "/executions/{execution_id}",
    response_model=ExecutionResponse,
    description=(
        "Retrieve detailed information about a specific execution, "
        "including its status, start and finish timestamps, "
        "error classification, and error location. "
        "Checks for stale running executions before returning."
    ),
    responses={
        404: {
            "model": ErrorEnvelope,
            "description": "Execution not found"
        }
    }
)
def get_execution(
    execution_id: UUID,
    db: Session = Depends(get_db),
    visitor_id: str | None = Depends(get_visitor_id),
):
    execution = get_owned_execution(
        db,
        execution_id,
        visitor_id,
    )

    cleanup_stuck_execution(db, execution)

    return execution


@router.get(
    "/executions",
    response_model=PaginatedExecutionResponse,
    description=(
        "Retrieve a paginated list of execution summaries. "
        "Supports filtering by execution status, script ID, "
        "error type, and execution start date range. "
        "Results are ordered by start time from newest to oldest, "
        "with executions that have not started placed last."
    )
)
def list_executions(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    status: ExecutionStatus | None = Query(default=None),
    script_id: UUID | None = Query(default=None),
    error_type: str | None = Query(default=None),
    started_after: AwareDatetime | None = Query(
    default=None,
    description=(
        "Filter executions started on or after this timestamp. "
        "Format: YYYY-MM-DDTHH:MM:SSZ (UTC) "
        "or YYYY-MM-DDTHH:MM:SS+05:30 (IST). "
        "Timezone is required."
    ),
    examples=["2026-11-20T00:00:00Z"]
),
    started_before: AwareDatetime | None = Query(
    default=None,
    description=(
        "Filter executions started on or before this timestamp. "
        "Format: YYYY-MM-DDTHH:MM:SSZ (UTC) "
        "or YYYY-MM-DDTHH:MM:SS+05:30 (IST). "
        "Timezone is required."
    ),
    examples=["2026-11-25T23:59:59Z"]
),
    db: Session = Depends(get_db),
    visitor_id: str | None = Depends(get_visitor_id),
):

    # Validate date range
    if started_after is not None and started_before is not None:
        if started_after > started_before:
            raise HTTPException(
                status_code=422,
                detail="started_after cannot be later than started_before"
            )

    # 1. Clean up stale executions
    cleanup_stuck_executions(db, visitor_id)

    # 2. Build ownership-filtered query
    query = owned_execution_query(db, visitor_id)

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

    if started_after is not None:
        query = query.filter(
            Execution.started_at >= started_after
        )

    if started_before is not None:
        query = query.filter(
            Execution.started_at <= started_before
        )    

    # 4. Count matching executions
    total = query.count()

    # 5. Apply ordering and pagination
    executions = (
        query
        .options(
        load_only(
            Execution.id,
            Execution.script_id,
            Execution.status,
            Execution.started_at,
            Execution.finished_at,
            Execution.error_type
        )
    )
        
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
    response_model=PaginatedExecutionLogResponse,
    description=(
        "Retrieve execution logs in ascending sequence order "
        "using cursor-based pagination. Supports filtering by "
        "event type and log status. Use next_after_seq as the "
        "after_seq parameter to retrieve the next page. "
        "The has_more field indicates whether additional logs exist."
    ),
    responses={
        404: {
            "model": ErrorEnvelope,
            "description": "Execution not found"
        }
    }
)
def get_execution_logs(
    execution_id: UUID,
    limit: int = Query(default=20, ge=1, le=100),
    after_seq: int = Query(default=0, ge=0),
    event_type: str | None = Query(
    default=None,
    min_length=1,
    max_length=50,
),
    status: str | None = Query(
        default=None,
        min_length=1,
        max_length=50,
    ),
    db: Session = Depends(get_db),
    visitor_id: str | None = Depends(get_visitor_id),
):
    # 1. Verify execution ownership
    get_owned_execution(
        db,
        execution_id,
        visitor_id,
    )

    # 2. Fetch logs after the cursor
    query = db.query(ExecutionLog).filter(
    ExecutionLog.execution_id == execution_id,
    ExecutionLog.sequence > after_seq,
)

    if event_type is not None:
        query = query.filter(
            ExecutionLog.event_type == event_type
        )

    if status is not None:
        query = query.filter(
            ExecutionLog.status == status
        )

    logs = (
        query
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

@router.get(
    "/executions/{execution_id}/trace",
    response_model=ExecutionTraceResponse,
    description=(
        "Retrieve a structured execution trace grouped by steps "
        "and attempts, including lifecycle events, retry events, "
        "built-in calls, execution durations, and error details. "
        "Supports partial traces for running executions. "
        "The trace_complete field indicates whether the trace "
        "passes completeness checks. Supports a maximum of "
        "5000 log events."
    ),
    responses={
        404: {
            "model": ErrorEnvelope,
            "description": "Execution not found"
        },
        409: {
            "model": ErrorEnvelope,
            "description": "Execution trace exceeds the supported log limit"
        }
    }
)
def get_execution_trace(
    execution_id: UUID,
    db: Session = Depends(get_db),
    visitor_id: str | None = Depends(get_visitor_id),
):

    execution = get_owned_execution(
        db,
        execution_id,
        visitor_id,
    )

    cleanup_stuck_execution(db, execution)

    logs = (
        db.query(ExecutionLog)
        .filter(
            ExecutionLog.execution_id == execution_id
        )
        .order_by(ExecutionLog.sequence.asc())
        .limit(MAX_TRACE_LOGS + 1)
        .all()
    )

    if len(logs) > MAX_TRACE_LOGS:
        raise HTTPException(
            status_code=409,
            detail=(
                "Execution trace exceeds the maximum "
                "supported log count. Use the paginated "
                "logs endpoint instead."
            ),
        )

    return build_execution_trace(execution, logs)