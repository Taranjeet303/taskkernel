from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session, load_only

from api.schemas import ScriptCreate, ScriptResponse, PaginatedScriptResponse
from db.session import get_db
from models.models import Script


router = APIRouter()

@router.post("/scripts", response_model=ScriptResponse)
def create_script(
    script_create : ScriptCreate,
    db : Session = Depends(get_db)
):
    # 1.Create a script 
    script = Script(
        name=script_create.name,
        source=script_create.source

    )
    db.add(script)
    db.commit()
    db.refresh(script)

    return script



@router.get("/scripts", response_model=PaginatedScriptResponse)
def list_scripts(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    name: str | None = Query(
    default=None,
    min_length=1,
    max_length=255,
    description="Case-insensitive search by script name"
),
    db : Session = Depends(get_db)
):
    
    # 1. Build the base query
    query = db.query(Script)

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



@router.get("/scripts/{script_id}", response_model=ScriptResponse)
def get_script(
    script_id: UUID,
    db: Session = Depends(get_db)
):
    script = db.query(Script).filter(Script.id == script_id).first()

    if script is None:
        raise HTTPException(
            status_code=404,
            detail="Script not found"
        )

    return script

@router.delete("/scripts/{script_id}")
def delete_script(
    script_id: UUID,
    db: Session = Depends(get_db)
):
    script = db.query(Script).filter(Script.id == script_id).first()

    if script is None:
        raise HTTPException(
            status_code=404,
            detail="Script not found"
        )

    # Executions belong to the script, so deleting the script
    # also deletes its associated executions.
    db.delete(script)
    db.commit()

    return {
        "message": "Script deleted successfully"
    }

