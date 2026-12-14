import logging

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

logger = logging.getLogger(__name__)


ERROR_CODES = {
    400: "BAD_REQUEST",
    401: "UNAUTHORIZED",
    403: "FORBIDDEN",
    404: "NOT_FOUND",
    405: "METHOD_NOT_ALLOWED",
    409: "CONFLICT",
    413: "PAYLOAD_TOO_LARGE",
    422: "VALIDATION_ERROR",
    429: "TOO_MANY_REQUESTS",
    500: "INTERNAL_SERVER_ERROR",
    503: "SERVICE_UNAVAILABLE",
}

def build_error_response(
    status_code: int,
    code: str,
    message: str,
    details: list | None = None,
    headers: dict | None = None,
):
    return JSONResponse(
        status_code=status_code,
        content={
            "error": {
                "code": code,
                "message": message,
                "details": details,
            }
        },
        headers=headers,
    )


async def http_exception_handler(
    request: Request,
    exc: HTTPException,
):
    code = ERROR_CODES.get(
        exc.status_code, "HTTP_ERROR"
    )

    if exc.status_code == 503:
        message = "Service temporarily unavailable. Try again later."
    elif exc.status_code >= 500:
        message = "An internal server error occurred."
    elif isinstance(exc.detail, str):
        message = exc.detail
    else:
        message = "Request failed."

    return build_error_response(
        status_code=exc.status_code,
        code=code,
        message=message,
        headers=exc.headers,
    )


async def validation_exception_handler(
    request: Request,
    exc: RequestValidationError,
):
    details = []

    for error in exc.errors():
        details.append({
            "field": ".".join(
                str(part) for part in error["loc"]
            ),
            "message": error["msg"],
        })

    return build_error_response(
        status_code=422,
        code="VALIDATION_ERROR",
        message="Request validation failed",
        details=details,
    )


async def internal_exception_handler(
    request: Request,
    exc: Exception,
):
    logger.error(
        "Unhandled API exception",
        exc_info=exc,
    )

    return build_error_response(
        status_code=500,
        code="INTERNAL_SERVER_ERROR",
        message="An internal server error occurred.",
    )