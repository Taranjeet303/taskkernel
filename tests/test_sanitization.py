from flowscript.sanitization import (
    sanitize_url,
    sanitize_text,
    sanitize_data,
)


def test_url_sanitization():
    url = (
        "https://user:secret123@example.com/"
        "webhook/private_token?api_key=abc123#private"
    )

    assert sanitize_url(url) == "https://example.com"


def test_database_connection_string():
    message = (
        "Connection failed: "
        "postgresql://admin:secret123@localhost:5432/mydb"
    )

    sanitized = sanitize_text(message)

    assert "secret123" not in sanitized
    assert "admin" not in sanitized
    assert "[REDACTED]" in sanitized


def test_credentials_in_text():
    message = (
        "password=secret123 api_key=abc123"
    )

    sanitized = sanitize_text(message)

    assert "secret123" not in sanitized
    assert "abc123" not in sanitized


def test_bearer_token():
    message = "Bearer my_private_token"

    assert sanitize_text(message) == "Bearer [REDACTED]"


def test_nested_sensitive_data():
    data = {
        "user": {
            "name": "Alex",
            "password": "secret123",
        },
        "headers": {
            "Authorization": "Bearer abc123",
        },
        "items": [
            {"api_key": "private_key123"}
        ],
    }

    sanitized = sanitize_data(data)

    assert sanitized["user"]["name"] == "Alex"
    assert sanitized["user"]["password"] == "[REDACTED]"
    assert sanitized["headers"]["Authorization"] == "[REDACTED]"
    assert sanitized["items"][0]["api_key"] == "[REDACTED]"


def test_original_data_not_modified():
    data = {
        "password": "secret123",
        "attempt": 2,
    }

    sanitized = sanitize_data(data)

    assert data["password"] == "secret123"
    assert sanitized["password"] == "[REDACTED]"
    assert sanitized["attempt"] == 2


def test_normal_data_preserved():
    data = {
        "message": "Step completed",
        "status": "success",
        "step_index": 1,
        "attempt": 2,
        "duration_ms": 150,
        "result_summary": {
            "success": True,
            "row_count": 5,
        },
    }

    assert sanitize_data(data) == data


def test_sanitization_is_idempotent():
    data = {
        "password": "secret123",
        "url": "https://example.com/private?token=abc123",
        "message": "api_key=abc123",
    }

    once = sanitize_data(data)
    twice = sanitize_data(once)

    assert once == twice