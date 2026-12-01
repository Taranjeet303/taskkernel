from pydantic import BaseModel, ConfigDict
from uuid import UUID
from datetime import datetime
from models.models import ExecutionStatus

class RunRequest(BaseModel):
    source : str

class ScriptCreate(BaseModel):
    name : str
    source : str    

class ScriptSummary(BaseModel):
    id: UUID
    name: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ScriptResponse(ScriptSummary):
    source: str


class ExecutionSummary(BaseModel):
    id: UUID
    script_id: UUID
    status: ExecutionStatus
    started_at: datetime | None
    finished_at: datetime | None
    error_type: str | None

    model_config = ConfigDict(from_attributes=True)


class ExecutionResponse(ExecutionSummary):
    error_message: str | None
    exception_type: str | None
    error_line: int | None
    error_col: int | None

class ExecutionLogResponse(BaseModel):
    id: UUID
    execution_id: UUID

    step: str
    event_type: str
    name: str | None

    message: str
    status: str

    line: int | None
    col: int | None

    args: dict | None
    result_summary: dict | None

    duration_ms: int | None
    timestamp: datetime

    sequence: int

    model_config = ConfigDict(from_attributes=True)

class PaginatedScriptResponse(BaseModel):
    items : list[ScriptSummary]   
    total : int 
    limit : int
    offset : int

class PaginatedExecutionResponse(BaseModel):
    items : list[ExecutionSummary]   
    total : int 
    limit : int
    offset : int

class PaginatedExecutionLogResponse(BaseModel):
    items : list[ExecutionLogResponse]
    limit : int
    after_seq : int
    next_after_seq : int
    has_more : bool