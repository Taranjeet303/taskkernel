import os
from enum import Enum
from .errors import FlowRuntimeError


class ExecutionMode(str, Enum):
    SELF_HOSTED = "self_hosted"
    PLAYGROUND = "playground"


def get_execution_mode() -> ExecutionMode:
    mode = os.getenv("EXECUTION_MODE", "playground")

    try:
        return ExecutionMode(mode.strip().lower())
    except ValueError:
        raise RuntimeError(
            "Invalid EXECUTION_MODE configuration"
        )


def is_playground_mode() -> bool:
    return get_execution_mode() == ExecutionMode.PLAYGROUND

# Public playground security policy

PLAYGROUND_ALLOWED_BUILTINS = frozenset({
    "print",
    "log",
    "wait",
    "retry",
    "http_get",
})

PLAYGROUND_MAX_WAIT_SECONDS = 5
PLAYGROUND_MAX_RETRY_ATTEMPTS = 2


def enforce_builtin_policy(name, args, line=0, col=0):

    if not is_playground_mode():
        return

    # Deny built-ins that are not explicitly permitted.
    if name not in PLAYGROUND_ALLOWED_BUILTINS:
        raise FlowRuntimeError(
            f"{name}() is not available in playground mode.",
            line,
            col,
        )

    # Restrict wait duration.
    if name == "wait" and len(args) == 1:
        seconds = args[0]

        if (
            isinstance(seconds, (int, float))
            and not isinstance(seconds, bool)
            and seconds > PLAYGROUND_MAX_WAIT_SECONDS
        ):
            raise FlowRuntimeError(
                f"Playground wait duration cannot exceed "
                f"{PLAYGROUND_MAX_WAIT_SECONDS} seconds.",
                line,
                col,
            )

    # Restrict retry attempts.
    if name == "retry" and len(args) == 1:
        attempts = args[0]

        if (
            isinstance(attempts, int)
            and not isinstance(attempts, bool)
            and attempts > PLAYGROUND_MAX_RETRY_ATTEMPTS
        ):
            raise FlowRuntimeError(
                f"Playground allows a maximum of "
                f"{PLAYGROUND_MAX_RETRY_ATTEMPTS} retries.",
                line,
                col,
            )
PLAYGROUND_ALLOWED_URLS = frozenset({
    "https://jsonplaceholder.typicode.com/todos/1",
    "https://jsonplaceholder.typicode.com/posts/1",
    "https://jsonplaceholder.typicode.com/users/1",
})


def enforce_http_policy(url, line=0, col=0):

    if not is_playground_mode():
        return

    if url not in PLAYGROUND_ALLOWED_URLS:
        raise FlowRuntimeError(
            "This URL is not permitted in playground mode. "
            "Use an approved demo URL.",
            line,
            col,
        )

# Playground resource limits

PLAYGROUND_MAX_SCRIPT_BYTES = 20 * 1024

PLAYGROUND_SCRIPT_RATE_LIMIT = 10
PLAYGROUND_EXECUTION_RATE_LIMIT = 5
PLAYGROUND_RATE_LIMIT_WINDOW = 60

PLAYGROUND_MAX_ACTIVE_EXECUTIONS = 2
PLAYGROUND_MAX_GLOBAL_ACTIVE_EXECUTIONS = 20

PLAYGROUND_STATEMENT_BUDGET = 10_000
PLAYGROUND_MAX_HTTP_RESPONSE_BYTES = 256 * 1024
PLAYGROUND_MAX_LOG_EVENTS = 500        
PLAYGROUND_MAX_REQUEST_BYTES = 128 * 1024
PLAYGROUND_SUBMISSION_TIMEOUT_SECONDS = 900

def validate_security_config():
    app_env = os.getenv(
        "APP_ENV", "development"
    ).strip().lower()

    if app_env not in {"development", "production"}:
        raise RuntimeError(
            "APP_ENV must be development or production."
        )

    # Validate execution mode
    get_execution_mode()

    cookie_secure = os.getenv(
        "COOKIE_SECURE", "true"
    ).lower()

    if cookie_secure not in {"true", "false"}:
        raise RuntimeError(
            "COOKIE_SECURE must be true or false."
        )

    if app_env == "production":
        if not is_playground_mode():
            raise RuntimeError(
                "Public production deployment requires playground mode."
            )

        if cookie_secure != "true":
            raise RuntimeError(
                "Production deployment requires secure cookies."
            )