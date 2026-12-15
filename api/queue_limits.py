from fastapi import HTTPException
from sqlalchemy import text
from sqlalchemy.orm import Session

from models.models import Script, Execution, ExecutionStatus

from flowscript.security import (
    is_playground_mode,
    PLAYGROUND_MAX_ACTIVE_EXECUTIONS,
    PLAYGROUND_MAX_GLOBAL_ACTIVE_EXECUTIONS,
    PLAYGROUND_SUBMISSION_TIMEOUT_SECONDS,
)
from datetime import datetime, timezone, timedelta


QUEUE_LOCK_ID = 492001
EXECUTION_TIMEOUT_SECONDS = 360

ACTIVE_STATUSES = (
    ExecutionStatus.SUBMITTED,
    ExecutionStatus.RUNNING,
)
def acquire_queue_lock(db: Session):
    db.execute(
        text("SELECT pg_advisory_xact_lock(:lock_id)"),
        {"lock_id": QUEUE_LOCK_ID},
    )

def enforce_queue_capacity(
    db: Session,
    visitor_id: str | None,
):
    if not is_playground_mode():
        return

    if visitor_id is None:
        raise HTTPException(
            status_code=403,
            detail="Visitor session required.",
        )

    # 1. Acquire transaction-level advisory lock
    acquire_queue_lock(db)

    # Recover abandoned executions
    cleanup_global_stale_executions(db)
    cleanup_stale_submitted_executions(db)


    # 2. Count visitor's active executions
    visitor_active = (
        db.query(Execution)
        .join(Script, Execution.script_id == Script.id)
        .filter(
            Script.owner_id == visitor_id,
            Execution.status.in_(ACTIVE_STATUSES),
        )
        .count()
    )

    if visitor_active >= PLAYGROUND_MAX_ACTIVE_EXECUTIONS:
        raise HTTPException(
            status_code=429,
            detail="You already have 2 active executions.",
        )

    # 3. Count global active executions
    global_active = (
        db.query(Execution)
        .filter(
            Execution.status.in_(ACTIVE_STATUSES)
        )
        .count()
    )

    if global_active >= PLAYGROUND_MAX_GLOBAL_ACTIVE_EXECUTIONS:
        raise HTTPException(
            status_code=503,
            detail="Execution queue is full. Try again later.",
        )

def cleanup_stale_submitted_executions(db: Session):
    now = datetime.now(timezone.utc)

    cutoff = now - timedelta(
        seconds=PLAYGROUND_SUBMISSION_TIMEOUT_SECONDS
    )

    updated = (
        db.query(Execution)
        .filter(
            Execution.status == ExecutionStatus.SUBMITTED,
            Execution.submitted_at <= cutoff,
        )
        .update(
            {
                Execution.status: ExecutionStatus.FAILED,
                Execution.error_type: "SYSTEM_ERROR",
                Execution.exception_type: "SubmissionTimeout",
                Execution.error_message: (
                    "Execution did not start within "
                    "the allowed queue waiting time."
                ),
                Execution.finished_at: now,
            },
            synchronize_session=False,
        )
    )

    return updated    

def cleanup_global_stale_executions(db: Session):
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

    return updated    