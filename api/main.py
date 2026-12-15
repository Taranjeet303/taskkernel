from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException
from api.schemas import ErrorEnvelope
from api.routes import scripts, executions
from api.exception_handlers import (
    http_exception_handler,
    validation_exception_handler,
    internal_exception_handler,
)
import os
import redis

from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from db.session import engine
from api.body_limit import RequestBodyLimitMiddleware
from flowscript.security import validate_security_config

redis_client = redis.Redis.from_url(
    os.environ["REDIS_URL"],
    socket_connect_timeout=3,
    socket_timeout=3,
    retry_on_timeout=False
)
validate_security_config()
app = FastAPI(
    title="TaskKernel",
    version="1.0.0",
    description=(
        "A backend workflow execution engine powered by FlowScript. "
        "Supports asynchronous script execution, execution tracking, "
        "structured traces, and paginated execution logs."
    ),
    responses={
        422: {
            "model": ErrorEnvelope,
            "description": "Request validation failed"
        },
        500: {
            "model": ErrorEnvelope,
            "description": "Internal server error"
        }
    }
)
app.add_middleware(RequestBodyLimitMiddleware)

app.add_exception_handler(
    HTTPException,
    http_exception_handler,
)

app.add_exception_handler(
    RequestValidationError,
    validation_exception_handler,
)

app.add_exception_handler(
    Exception,
    internal_exception_handler,
)


@app.get(
    "/health",
    tags=["Health"],
    summary="Check service readiness",
    responses={
        503: {
            "description": "One or more dependencies are unavailable"
        }
    }
)
def health_check():
    checks = {
        "postgres": "down",
        "redis": "down"
    }

    # Check PostgreSQL
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))

        checks["postgres"] = "up"

    except SQLAlchemyError:
        pass

    # Check Redis
    try:
        if redis_client.ping():
            checks["redis"] = "up"

    except redis.exceptions.RedisError:
        pass

    healthy = all(
        status == "up" for status in checks.values()
    )

    return JSONResponse(
        status_code=200 if healthy else 503,
        content={
            "status": "ok" if healthy else "unhealthy",
            "checks": checks
        }
    )

app.include_router(
    scripts.router,
    tags=["Scripts"]
)

app.include_router(
    executions.router,
    tags=["Executions"]
)

