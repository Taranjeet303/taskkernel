from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.orm import Session, load_only

from api.schemas import ScriptCreate, ScriptResponse, PaginatedScriptResponse
from db.session import get_db
from models.models import Script
from api.schemas import ErrorEnvelope
from api.rate_limiter import enforce_rate_limit
from api.visitor import get_visitor_id

from flowscript.security import (
    is_playground_mode,
    PLAYGROUND_MAX_SCRIPT_BYTES,
    PLAYGROUND_SCRIPT_RATE_LIMIT,
)
from api.queue_limits import acquire_queue_lock
from models.models import Execution

router = APIRouter()

@router.post(
    "/scripts",
    response_model=ScriptResponse,
    description=(
        "Create and store a new FlowScript script with a name "
        "and source code. Returns the saved script and its unique ID."
    ),
    responses={
       
        413: {
            "model": ErrorEnvelope,
            "description": "Script source exceeds size limit",
        },
        429: {
            "model": ErrorEnvelope,
            "description": "Rate limit exceeded",
        },
        503: {
            "model": ErrorEnvelope,
            "description": "Rate limiting service unavailable",
        },
    },
)
def create_script(
    script_create: ScriptCreate,
    request: Request,
    db: Session = Depends(get_db),
    visitor_id: str | None = Depends(get_visitor_id),
):
    enforce_rate_limit(
        request,
        action="create_script",
        limit=PLAYGROUND_SCRIPT_RATE_LIMIT,
    )

    if is_playground_mode():
        source_size = len(
            script_create.source.encode("utf-8")
        )

        if source_size > PLAYGROUND_MAX_SCRIPT_BYTES:
            raise HTTPException(
                status_code=413,
                detail="Script source cannot exceed 20 KB.",
            )

    script = Script(
        name=script_create.name,
        source=script_create.source,
        owner_id=visitor_id,
    )
    db.add(script)
    db.commit()
    db.refresh(script)

    return script

@router.get(
    "/scripts",
    response_model=PaginatedScriptResponse,
    description=(
        "Retrieve a paginated list of saved scripts, ordered by "
        "creation date from newest to oldest. Supports offset "
        "pagination and case-insensitive name filtering. "
        "Script source code is excluded from the list response."
    )
)
def list_scripts(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    name: str | None = Query(
        default=None,
        min_length=1,
        max_length=255,
        description="Case-insensitive search by script name"
    ),
    db: Session = Depends(get_db),
    visitor_id: str | None = Depends(get_visitor_id),
):
    
    # 1. Build the base query
    query = db.query(Script)

    if is_playground_mode():
        query = query.filter(
            Script.owner_id == visitor_id
        )

    # Apply optional filtering
    if name is not None:
        query = query.filter(
        Script.name.icontains(name, autoescape=True)
    )

    # 2. Count total records before pagination
    total = query.count()

    # 3. Apply ordering and pagination
    scripts = (
         query
         .options(
         load_only(
            Script.id,
            Script.name,
            Script.created_at
        )
    )
        .order_by(
            Script.created_at.desc(),
            Script.id.desc(),
        )
        .offset(offset)
        .limit(limit)
        .all()
    )

    # 4. Return paginated response
    return {
        "items": scripts,
        "total": total,
        "limit": limit,
        "offset": offset,
    }



@router.get(
    "/scripts/{script_id}",
    response_model=ScriptResponse,
    description=(
        "Retrieve a specific script by its unique ID, "
        "including its name, source code, and creation timestamp."
    ),
    responses={
        404: {
            "model": ErrorEnvelope,
            "description": "Script not found"
        }
    }
)
def get_script(
    script_id: UUID,
    db: Session = Depends(get_db),
    visitor_id: str | None = Depends(get_visitor_id),
):
    query = db.query(Script).filter(
        Script.id == script_id
    )

    if is_playground_mode():
        query = query.filter(
            Script.owner_id == visitor_id
        )

    script = query.first()

    if script is None:
        raise HTTPException(
            status_code=404,
            detail="Script not found"
        )

    return script

@router.delete(
    "/scripts/{script_id}",
    description=(
        "Permanently delete a saved script and its associated "
        "executions. Returns a confirmation message upon "
        "successful deletion."
    ),
    responses={
        404: {
            "model": ErrorEnvelope,
            "description": "Script not found"
        },
        409: {
            "model": ErrorEnvelope,
            "description": "Script has execution history",
        },
    }
)
def delete_script(
    script_id: UUID,
    db: Session = Depends(get_db),
    visitor_id: str | None = Depends(get_visitor_id),
):
    if is_playground_mode():
      acquire_queue_lock(db)
    query = db.query(Script).filter(
        Script.id == script_id
    )

    if is_playground_mode():
        query = query.filter(
            Script.owner_id == visitor_id
        )

    script = query.first()

    if script is None:
        raise HTTPException(
            status_code=404,
            detail="Script not found"
        )
    if is_playground_mode():
        has_executions = (
            db.query(Execution.id)
            .filter(Execution.script_id == script.id)
            .first()
        )

        if has_executions is not None:
            raise HTTPException(
                status_code=409,
                detail="Cannot delete a script with execution history.",
            )

    db.delete(script)
    db.commit()

    return {
        "message": "Script deleted successfully"
    }