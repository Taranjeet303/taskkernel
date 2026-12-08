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


@app.get("/health")
def health_check():
    return {"status": "ok"}


app.include_router(
    scripts.router,
    tags=["Scripts"]
)

app.include_router(
    executions.router,
    tags=["Executions"]
)

