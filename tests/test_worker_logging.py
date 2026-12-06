from dotenv import load_dotenv

load_dotenv()

import pytest
from uuid import uuid4
from unittest.mock import MagicMock

from worker.tasks import make_log_callback


def test_successful_log_persistence():
    db = MagicMock()
    execution_id = uuid4()

    callback = make_log_callback(db, execution_id)

    event = {
        "type": "retry",
        "step": "Processing",
        "step_index": 2,
        "attempt": 1,
        "message": "Retrying after failure",
        "status": "retrying",
        "event_metadata": {
            "next_attempt": 2,
            "max_retries": 3,
            "delay_seconds": 1,
        },
    }

    callback(event)

    db.add.assert_called_once()
    db.commit.assert_called_once()
    db.rollback.assert_not_called()

    log_row = db.add.call_args.args[0]

    assert log_row.execution_id == execution_id
    assert log_row.step == "Processing"
    assert log_row.step_index == 2
    assert log_row.attempt == 1
    assert log_row.event_type == "retry"
    assert log_row.message == "Retrying after failure"
    assert log_row.status == "retrying"
    assert log_row.sequence == 1
    assert log_row.event_metadata == event["event_metadata"]


def test_failed_database_commit(caplog):
    db = MagicMock()
    execution_id = uuid4()

    callback = make_log_callback(db, execution_id)

    db.commit.side_effect = RuntimeError("Database failure")

    event = {
        "type": "attempt",
        "step": "Processing",
        "step_index": 1,
        "attempt": 1,
        "status": "started",
    }

    with pytest.raises(RuntimeError, match="Database failure"):
        callback(event)

    db.add.assert_called_once()
    db.commit.assert_called_once()
    db.rollback.assert_called_once()

    assert "Failed to persist execution log" in caplog.text
    assert str(execution_id) in caplog.text


def test_logging_after_failed_commit():
    db = MagicMock()
    execution_id = uuid4()

    callback = make_log_callback(db, execution_id)

    db.commit.side_effect = [
        None,
        RuntimeError("Database failure"),
        None,
    ]

    event = {
        "type": "user_log",
        "step": "Processing",
        "step_index": 1,
        "attempt": 1,
        "status": "success",
    }

    # First event succeeds.
    callback(event)

    # Second event fails.
    with pytest.raises(RuntimeError, match="Database failure"):
        callback(event)

    # Third event succeeds.
    callback(event)

    assert db.add.call_count == 3
    assert db.commit.call_count == 3
    db.rollback.assert_called_once()

    sequences = [
        call.args[0].sequence
        for call in db.add.call_args_list
    ]

    assert sequences == [1, 2, 3]