from models.models import Execution, ExecutionLog, ExecutionStatus

from api.schemas import (
    TraceEvent,
    AttemptTrace,
    StepTrace,
    ExecutionTraceResponse,
)
def apply_lifecycle_event(
    target: StepTrace | AttemptTrace,
    event: TraceEvent,
) -> None:

    if event.status == "started":
        target.started_at = event.timestamp

        if target.finished_at is None:
            target.status = "started"

    elif event.status in ("success", "failed", "recovered"):
        target.status = event.status
        target.finished_at = event.timestamp
        target.duration_ms = event.duration_ms

def has_complete_lifecycle(
    events: list[TraceEvent],
    event_type: str,
    terminal_statuses: set[str],
) -> bool:

    lifecycle_events = [
        event
        for event in events
        if event.event_type == event_type
    ]

    if len(lifecycle_events) != 2:
        return False

    start_event, terminal_event = lifecycle_events

    return (
        start_event.status == "started"
        and terminal_event.status in terminal_statuses
        and start_event.sequence < terminal_event.sequence
    )    
def is_trace_complete(
    execution: Execution,
    logs: list[ExecutionLog],
    steps: list[StepTrace],
    ungrouped_events: list[TraceEvent],
) -> bool:

    # 1. Execution must have reached a terminal state
    if execution.status not in {
        ExecutionStatus.SUCCEEDED,
        ExecutionStatus.FAILED,
        ExecutionStatus.TIMED_OUT,
    }:
        return False

    # 2. Structured step information must exist
    if not steps:
        return False

    # 3. Check for missing or duplicate sequence numbers
    for expected_sequence, log in enumerate(logs, start=1):

        if log.sequence != expected_sequence:
            return False

    # 4. Detect ungrouped lifecycle events
    for event in ungrouped_events:

        if event.event_type in {"step", "attempt", "retry"}:
            return False

    # 5. Validate each logical step
    for expected_index, step in enumerate(steps, start=1):

        if step.step_index != expected_index:
            return False

        if not has_complete_lifecycle(
            step.events,
            "step",
            {"success", "failed", "recovered"},
        ):
            return False

        if not step.attempts:
            return False

        # 6. Validate every attempt
        for expected_attempt, attempt in enumerate(
            step.attempts,
            start=1,
        ):

            if attempt.attempt != expected_attempt:
                return False

            if not has_complete_lifecycle(
                attempt.events,
                "attempt",
                {"success", "failed"},
            ):
                return False

    return True    

def build_execution_trace(
    execution: Execution,
    logs: list[ExecutionLog],
) -> ExecutionTraceResponse:

    steps_by_index: dict[int, StepTrace] = {}

    attempts_by_key: dict[
        tuple[int, int], AttemptTrace
    ] = {}

    ungrouped_events: list[TraceEvent] = []

    for log in logs:

        event = TraceEvent.model_validate(log)

        # Historical or flow-level events
        if log.step_index is None:
            ungrouped_events.append(event)
            continue

        # Find or create the logical step
        if log.step_index not in steps_by_index:

            steps_by_index[log.step_index] = StepTrace(
                step_index=log.step_index,
                step=log.step,
                status="unknown",
            )

        step = steps_by_index[log.step_index]

        # Events belonging directly to the logical step
        if log.attempt is None:

            step.events.append(event)

            if log.event_type == "step":
                apply_lifecycle_event(step, event)

            continue

        # Events belonging to a specific attempt
        attempt_key = (
            log.step_index,
            log.attempt,
        )

        if attempt_key not in attempts_by_key:

            attempt = AttemptTrace(
                attempt=log.attempt,
                status="unknown",
            )

            attempts_by_key[attempt_key] = attempt

            step.attempts.append(attempt)

        attempt = attempts_by_key[attempt_key]

        attempt.events.append(event)

        if log.event_type == "attempt":
            apply_lifecycle_event(attempt, event)

    # Calculate overall execution duration
    duration_ms = None

    if (
        execution.started_at is not None
        and execution.finished_at is not None
    ):
        duration_ms = int(
            (
                execution.finished_at
                - execution.started_at
            ).total_seconds() * 1000
        )
    steps = list(steps_by_index.values())

    trace_complete = is_trace_complete(
            execution,
            logs,
            steps,
            ungrouped_events,
        )

    return ExecutionTraceResponse(
        id=execution.id,
        script_id=execution.script_id,
        status=execution.status,
        started_at=execution.started_at,
        finished_at=execution.finished_at,
        error_type=execution.error_type,
        error_message=execution.error_message,
        exception_type=execution.exception_type,
        error_line=execution.error_line,
        error_col=execution.error_col,
        duration_ms=duration_ms,
        steps=steps,
        ungrouped_events=ungrouped_events,
        trace_complete=trace_complete,
    )        