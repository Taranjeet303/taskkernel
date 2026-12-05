from dotenv import load_dotenv

load_dotenv()
import pytest

from flowscript.lexer import Lexer
from flowscript.parser import Parser
from flowscript.interpreter import Interpreter
from flowscript.errors import FlowRuntimeError
from textwrap import dedent


def prepare_execution(source):
    events = []

    interpreter = Interpreter(
        log_callback=events.append
    )

    source = dedent(source).strip()

    tokens = Lexer(source).tokenize()
    program = Parser(tokens).parse()

    return interpreter, program, events


def get_events(events, event_type):
    return [
        event for event in events
        if event["type"] == event_type
    ]
def test_successful_step():
    source = '''
    flow test_flow {
        step "Initialization" {
            log("Hello")
        }
    }
    '''

    interpreter, program, events = prepare_execution(source)
    interpreter.run(program)

    steps = get_events(events, "step")
    attempts = get_events(events, "attempt")

    assert len(steps) == 2

    assert [e["status"] for e in steps] == [
        "started", "success"
    ]

    assert [e["status"] for e in attempts] == [
        "started", "success"
    ]

    assert all(e["step_index"] == 1 for e in events)

    assert all(e["attempt"] is None for e in steps)

    assert all(e["attempt"] == 1 for e in attempts)

    assert steps[-1]["duration_ms"] >= 0
def test_multiple_steps_with_duplicate_labels():
    source = '''
    flow test_flow {
        step "Processing" {
            log("First step")
        }

        step "Processing" {
            log("Second step")
        }

        step "Finalization" {
            log("Finished")
        }
    }
    '''

    interpreter, program, events = prepare_execution(source)
    interpreter.run(program)

    steps = get_events(events, "step")
    attempts = get_events(events, "attempt")

    assert len(steps) == 6

    assert [e["step_index"] for e in steps] == [
        1, 1, 2, 2, 3, 3
    ]

    assert all(e["attempt"] == 1 for e in attempts)

    assert all(e["attempt"] is None for e in steps)
def test_unhandled_script_failure():
    source = '''
    flow test_flow {
        step "Failing Step" {
            log(undefined_variable)
        }
    }
    '''

    interpreter, program, events = prepare_execution(source)

    with pytest.raises(FlowRuntimeError):
        interpreter.run(program)

    steps = get_events(events, "step")
    attempts = get_events(events, "attempt")

    assert [e["status"] for e in steps] == [
        "started", "failed"
    ]

    assert [e["status"] for e in attempts] == [
        "started", "failed"
    ]

    assert steps[-1]["attempt"] is None

    assert steps[-1]["event_metadata"]["error_type"] == (
        "SCRIPT_ERROR"
    )

    assert interpreter.current_step is None
    assert interpreter.current_step_index is None
    assert interpreter.current_attempt is None
def test_recovery_without_retry():
    source = '''
    flow test_flow {
        step "Recoverable Step" {
            log(undefined_variable)
        } on_fail {
            log("Recovered from failure")
        }
    }
    '''

    interpreter, program, events = prepare_execution(source)
    interpreter.run(program)

    steps = get_events(events, "step")
    attempts = get_events(events, "attempt")
    retries = get_events(events, "retry")

    assert [e["status"] for e in steps] == [
        "started", "recovered"
    ]

    assert [e["status"] for e in attempts] == [
        "started", "failed"
    ]

    assert len(retries) == 0

    recovery_events = [
        e for e in events
        if (e.get("event_metadata") or {}).get("phase")
        == "on_fail"
    ]

    assert len(recovery_events) > 0

    assert all(
        e["attempt"] == 1
        for e in recovery_events
    )

    assert interpreter.in_on_fail is False
    assert interpreter.retry_disabled is False        
def test_retry_exhaustion(monkeypatch):
    delays = []

    monkeypatch.setattr(
        "flowscript.interpreter.time.sleep",
        delays.append
    )

    source = '''
    flow test_flow {
        step "Retry Step" {
            log(undefined_variable)
        } on_fail {
            log("Handling failure")
            retry(2)
        }
    }
    '''

    interpreter, program, events = prepare_execution(source)
    interpreter.run(program)

    steps = get_events(events, "step")
    attempts = get_events(events, "attempt")
    retries = get_events(events, "retry")

    assert [e["status"] for e in steps] == [
        "started", "recovered"
    ]

    assert [e["attempt"] for e in attempts] == [
        1, 1, 2, 2, 3, 3
    ]

    assert [e["status"] for e in attempts] == [
        "started", "failed",
        "started", "failed",
        "started", "failed"
    ]

    assert len(retries) == 2

    assert [e["attempt"] for e in retries] == [1, 2]

    assert [
        e["event_metadata"]["next_attempt"]
        for e in retries
    ] == [2, 3]

    assert [
        e["event_metadata"]["delay_seconds"]
        for e in retries
    ] == [1, 2]

    assert delays == [1, 2]

    final_recovery_events = [
        e for e in events
        if (e.get("event_metadata") or {}).get("phase")
        == "final_on_fail"
    ]

    assert len(final_recovery_events) > 0

    assert all(
        e["attempt"] == 3
        for e in final_recovery_events
    )

    assert interpreter.in_on_fail is False
    assert interpreter.retry_disabled is False
def test_unexpected_system_error(monkeypatch):
    source = '''
    flow test_flow {
        step "System Error Step" {
            log("Hello")
        }
    }
    '''

    interpreter, program, events = prepare_execution(source)

    def broken_execute_block(*args, **kwargs):
        raise TypeError("Sensitive internal information")

    monkeypatch.setattr(
        interpreter,
        "execute_block",
        broken_execute_block
    )

    with pytest.raises(TypeError):
        interpreter.run(program)

    steps = get_events(events, "step")
    attempts = get_events(events, "attempt")

    assert [e["status"] for e in steps] == [
        "started", "failed"
    ]

    assert [e["status"] for e in attempts] == [
        "started", "failed"
    ]

    assert steps[-1]["event_metadata"]["error_type"] == (
        "SYSTEM_ERROR"
    )

    assert steps[-1]["event_metadata"]["exception_type"] == (
        "TypeError"
    )

    assert attempts[-1]["event_metadata"]["error_type"] == (
        "SYSTEM_ERROR"
    )

    assert all(
        "Sensitive internal information"
        not in e.get("message", "")
        for e in events
    )

    assert interpreter.current_step_index is None
    assert interpreter.current_attempt is None            
def test_context_enrichment():
    events = []

    interpreter = Interpreter(
        log_callback=events.append
    )

    interpreter.current_step_index = 2
    interpreter.current_attempt = 3

    original_event = {
        "type": "builtin_call",
        "status": "success"
    }

    interpreter.emit_log(original_event)

    assert events[-1]["step_index"] == 2
    assert events[-1]["attempt"] == 3

    assert "step_index" not in original_event
    assert "attempt" not in original_event

    interpreter.emit_log({
        "type": "step",
        "attempt": None
    })

    assert events[-1]["attempt"] is None

    interpreter.in_on_fail = True

    original_event = {
        "type": "builtin_call",
        "event_metadata": {
            "custom_value": 10
        }
    }

    interpreter.emit_log(original_event)

    assert events[-1]["event_metadata"] == {
        "custom_value": 10,
        "phase": "on_fail"
    }

    assert original_event["event_metadata"] == {
        "custom_value": 10
    }

    interpreter.retry_disabled = True

    interpreter.emit_log({
        "type": "builtin_call"
    })

    assert events[-1]["event_metadata"]["phase"] == (
        "final_on_fail"
    )
def test_failure_inside_recovery_handler():
    source = '''
    flow test_flow {
        step "Recovery Failure" {
            log(undefined_variable)
        } on_fail {
            log(another_undefined_variable)
        }
    }
    '''

    interpreter, program, events = prepare_execution(source)

    with pytest.raises(FlowRuntimeError):
        interpreter.run(program)

    steps = get_events(events, "step")
    attempts = get_events(events, "attempt")

    assert [e["status"] for e in steps] == [
        "started", "failed"
    ]

    assert [e["status"] for e in attempts] == [
        "started", "failed"
    ]

    assert interpreter.in_on_fail is False
    assert interpreter.retry_disabled is False

    assert interpreter.current_step_index is None
    assert interpreter.current_attempt is None        
def test_success_after_retry(monkeypatch):
    source = '''
    flow test_flow {
        step "Retry Success" {
            log("Processing")
        } on_fail {
            retry(2)
        }
    }
    '''

    interpreter, program, events = prepare_execution(source)

    original_execute_block = interpreter.execute_block
    delays = []

    monkeypatch.setattr(
        "flowscript.interpreter.time.sleep",
        delays.append
    )

    def controlled_execute_block(body, env):
        if (
            interpreter.current_attempt == 1
            and not interpreter.in_on_fail
        ):
            raise FlowRuntimeError(
                "Temporary failure", 1, 1
            )

        return original_execute_block(body, env)

    monkeypatch.setattr(
        interpreter,
        "execute_block",
        controlled_execute_block
    )

    interpreter.run(program)

    steps = get_events(events, "step")
    attempts = get_events(events, "attempt")
    retries = get_events(events, "retry")

    assert [e["status"] for e in steps] == [
        "started", "success"
    ]

    assert [e["status"] for e in attempts] == [
        "started", "failed",
        "started", "success"
    ]

    assert [e["attempt"] for e in attempts] == [
        1, 1, 2, 2
    ]

    assert len(retries) == 1
    assert delays == [1]

    assert steps[-1]["attempt"] is None    