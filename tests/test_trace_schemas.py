from datetime import datetime, timezone
from uuid import uuid4

import pytest
from pydantic import ValidationError

from api.schemas import (
    TraceEvent,
    AttemptTrace,
    StepTrace,
    ExecutionTraceResponse,
)


def make_event():
    return {
        "sequence": 1,
        "event_type": "builtin_call",
        "name": "log",
        "message": "Workflow started",
        "status": "success",
        "timestamp": datetime.now(timezone.utc),
    }


def make_execution_data():
    return {
        "id": uuid4(),
        "script_id": uuid4(),
        "status": "succeeded",
        "started_at": datetime.now(timezone.utc),
        "finished_at": datetime.now(timezone.utc),
        "error_type": None,
        "error_message": None,
        "exception_type": None,
        "error_line": None,
        "error_col": None,
        "trace_complete": True,
    }


def test_nested_trace_validation():
    data = make_execution_data()

    data["steps"] = [
        {
            "step_index": 1,
            "step": "Initialization",
            "status": "success",
            "duration_ms": 100,
            "attempts": [
                {
                    "attempt": 1,
                    "status": "success",
                    "duration_ms": 80,
                    "events": [make_event()],
                }
            ],
        }
    ]

    trace = ExecutionTraceResponse.model_validate(data)

    assert isinstance(trace.steps[0], StepTrace)

    attempt = trace.steps[0].attempts[0]
    assert isinstance(attempt, AttemptTrace)

    event = attempt.events[0]
    assert isinstance(event, TraceEvent)

    assert event.name == "log"
    assert attempt.attempt == 1
    assert trace.steps[0].step_index == 1
    assert trace.trace_complete is True


def test_invalid_nested_data():
    data = make_execution_data()

    data["steps"] = [
        {
            "step_index": 1,
            "step": "Processing",
            "status": "success",
            "attempts": [
                {
                    "attempt": "invalid_number",
                    "status": "success",
                }
            ],
        }
    ]

    with pytest.raises(ValidationError):
        ExecutionTraceResponse.model_validate(data)


def test_incomplete_trace():
    data = make_execution_data()

    data["status"] = "running"
    data["finished_at"] = None
    data["trace_complete"] = False

    data["steps"] = [
        {
            "step_index": 1,
            "step": "Processing",
            "status": "started",
            "attempts": [
                {
                    "attempt": 1,
                    "status": "started",
                }
            ],
        }
    ]

    trace = ExecutionTraceResponse.model_validate(data)

    step = trace.steps[0]
    attempt = step.attempts[0]

    assert trace.finished_at is None
    assert trace.trace_complete is False

    assert step.finished_at is None
    assert step.duration_ms is None

    assert attempt.finished_at is None
    assert attempt.duration_ms is None


def test_independent_default_lists():
    first = AttemptTrace(
        attempt=1,
        status="started",
    )

    second = AttemptTrace(
        attempt=2,
        status="started",
    )

    first.events.append(
        TraceEvent.model_validate(make_event())
    )

    assert len(first.events) == 1
    assert len(second.events) == 0


def test_ungrouped_historical_events():
    data = make_execution_data()

    data["trace_complete"] = False
    data["ungrouped_events"] = [make_event()]

    trace = ExecutionTraceResponse.model_validate(data)

    assert trace.steps == []
    assert len(trace.ungrouped_events) == 1
    assert trace.ungrouped_events[0].sequence == 1
    assert trace.trace_complete is False