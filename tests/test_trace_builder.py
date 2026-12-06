from datetime import datetime, timezone, timedelta
from uuid import uuid4

from models.models import (
    Execution,
    ExecutionLog,
    ExecutionStatus,
)

from api.services.trace_builder import (
    build_execution_trace,
)


BASE_TIME = datetime(
    2026, 1, 1, 12, 0, 0,
    tzinfo=timezone.utc,
)


def make_execution(
    status=ExecutionStatus.SUCCEEDED,
):
    finished_at = None

    if status in {
        ExecutionStatus.SUCCEEDED,
        ExecutionStatus.FAILED,
        ExecutionStatus.TIMED_OUT,
    }:
        finished_at = BASE_TIME + timedelta(seconds=5)

    return Execution(
        id=uuid4(),
        script_id=uuid4(),
        status=status,
        started_at=BASE_TIME,
        finished_at=finished_at,
    )


def make_log(
    execution_id,
    sequence,
    event_type,
    status,
    step_index=1,
    attempt=None,
    step="Processing",
    duration_ms=None,
    event_metadata=None,
):
    return ExecutionLog(
        id=uuid4(),
        execution_id=execution_id,
        sequence=sequence,
        event_type=event_type,
        status=status,
        step_index=step_index,
        attempt=attempt,
        step=step,
        message=f"{event_type}: {status}",
        duration_ms=duration_ms,
        event_metadata=event_metadata,
        timestamp=BASE_TIME + timedelta(
            milliseconds=sequence * 100
        ),
    )
def make_successful_logs(
    execution_id,
    step_index=1,
    step="Processing",
    start_sequence=1,
):
    return [
        make_log(
            execution_id, start_sequence,
            "step", "started",
            step_index=step_index,
            step=step,
        ),
        make_log(
            execution_id, start_sequence + 1,
            "attempt", "started",
            step_index=step_index,
            attempt=1,
            step=step,
        ),
        make_log(
            execution_id, start_sequence + 2,
            "builtin_call", "success",
            step_index=step_index,
            attempt=1,
            step=step,
        ),
        make_log(
            execution_id, start_sequence + 3,
            "attempt", "success",
            step_index=step_index,
            attempt=1,
            step=step,
            duration_ms=200,
        ),
        make_log(
            execution_id, start_sequence + 4,
            "step", "success",
            step_index=step_index,
            step=step,
            duration_ms=400,
        ),
    ]
def test_successful_execution_trace():
    execution = make_execution()
    logs = make_successful_logs(execution.id)

    trace = build_execution_trace(execution, logs)

    assert trace.trace_complete is True
    assert trace.duration_ms == 5000
    assert len(trace.steps) == 1
    assert trace.ungrouped_events == []

    step = trace.steps[0]

    assert step.step_index == 1
    assert step.status == "success"
    assert step.duration_ms == 400
    assert len(step.events) == 2
    assert len(step.attempts) == 1

    attempt = step.attempts[0]

    assert attempt.attempt == 1
    assert attempt.status == "success"
    assert attempt.duration_ms == 200
    assert len(attempt.events) == 3

    assert step.started_at == logs[0].timestamp
    assert step.finished_at == logs[4].timestamp

    assert attempt.started_at == logs[1].timestamp
    assert attempt.finished_at == logs[3].timestamp
def test_retry_and_recovery_trace():
    execution = make_execution()
    eid = execution.id

    logs = [
        make_log(eid, 1, "step", "started"),

        make_log(
            eid, 2, "attempt", "started",
            attempt=1,
        ),
        make_log(
            eid, 3, "attempt", "failed",
            attempt=1,
        ),
        make_log(
            eid, 4, "retry", "retrying",
            attempt=1,
            event_metadata={
                "next_attempt": 2,
                "max_retries": 1,
                "delay_seconds": 1,
            },
        ),

        make_log(
            eid, 5, "attempt", "started",
            attempt=2,
        ),
        make_log(
            eid, 6, "attempt", "failed",
            attempt=2,
        ),
        make_log(
            eid, 7, "builtin_call", "success",
            attempt=2,
            event_metadata={
                "phase": "final_on_fail",
            },
        ),

        make_log(eid, 8, "step", "recovered"),
    ]

    trace = build_execution_trace(execution, logs)

    step = trace.steps[0]

    assert trace.trace_complete is True
    assert step.status == "recovered"
    assert len(step.attempts) == 2

    first, second = step.attempts

    assert first.status == "failed"
    assert second.status == "failed"

    retry_event = first.events[-1]

    assert retry_event.event_type == "retry"
    assert retry_event.event_metadata["next_attempt"] == 2
    assert retry_event.event_metadata["delay_seconds"] == 1

    recovery_event = second.events[-1]

    assert recovery_event.event_metadata["phase"] == (
        "final_on_fail"
    )
def test_duplicate_step_labels():
    execution = make_execution()

    logs = make_successful_logs(
        execution.id,
        step_index=1,
        step="Processing",
        start_sequence=1,
    )

    logs += make_successful_logs(
        execution.id,
        step_index=2,
        step="Processing",
        start_sequence=6,
    )

    trace = build_execution_trace(execution, logs)

    assert trace.trace_complete is True
    assert len(trace.steps) == 2

    first, second = trace.steps

    assert first.step == second.step
    assert first.step_index == 1
    assert second.step_index == 2

    assert first.attempts[0].attempt == 1
    assert second.attempts[0].attempt == 1

    assert first.attempts[0].events[0].sequence == 2
    assert second.attempts[0].events[0].sequence == 7
def test_failed_execution_complete_trace():
    execution = make_execution(
        ExecutionStatus.FAILED
    )

    logs = make_successful_logs(execution.id)

    logs[3].status = "failed"
    logs[4].status = "failed"

    trace = build_execution_trace(execution, logs)

    assert trace.status == ExecutionStatus.FAILED
    assert trace.trace_complete is True
    assert trace.steps[0].status == "failed"
    assert trace.steps[0].attempts[0].status == "failed"
def test_running_execution_incomplete_trace():
    execution = make_execution(
        ExecutionStatus.RUNNING
    )

    logs = make_successful_logs(execution.id)[:3]

    trace = build_execution_trace(execution, logs)

    assert trace.trace_complete is False
    assert trace.finished_at is None
    assert trace.duration_ms is None

    step = trace.steps[0]
    attempt = step.attempts[0]

    assert step.status == "started"
    assert attempt.status == "started"

    assert step.finished_at is None
    assert attempt.finished_at is None
def test_missing_terminal_event():
    execution = make_execution()

    logs = make_successful_logs(execution.id)

    logs.pop()

    trace = build_execution_trace(execution, logs)

    assert trace.trace_complete is False
    assert trace.steps[0].status == "started"
    assert trace.steps[0].finished_at is None
def test_sequence_gap():
    execution = make_execution()

    logs = make_successful_logs(execution.id)

    del logs[2]

    trace = build_execution_trace(execution, logs)

    assert trace.trace_complete is False

    assert trace.steps[0].status == "success"
    assert trace.steps[0].attempts[0].status == "success"
def test_historical_execution_trace():
    execution = make_execution()

    logs = [
        make_log(
            execution.id, 1,
            "builtin_call", "success",
            step_index=None,
        ),
        make_log(
            execution.id, 2,
            "step", "success",
            step_index=None,
        ),
    ]

    trace = build_execution_trace(execution, logs)

    assert trace.trace_complete is False
    assert trace.steps == []
    assert len(trace.ungrouped_events) == 2

    assert trace.ungrouped_events[0].sequence == 1
    assert trace.ungrouped_events[1].sequence == 2
def test_duplicate_lifecycle_event():
    execution = make_execution()

    logs = make_successful_logs(execution.id)

    logs.append(
        make_log(
            execution.id, 6,
            "step", "success",
        )
    )

    trace = build_execution_trace(execution, logs)

    assert trace.trace_complete is False
    assert len(trace.steps[0].events) == 3
def test_empty_execution_logs():
    execution = make_execution()

    trace = build_execution_trace(execution, [])

    assert trace.trace_complete is False
    assert trace.steps == []
    assert trace.ungrouped_events == []
    assert trace.duration_ms == 5000
def test_duplicate_sequence_number():
    execution = make_execution()

    logs = make_successful_logs(execution.id)

    logs[2].sequence = 2

    trace = build_execution_trace(execution, logs)

    assert trace.trace_complete is False                                        