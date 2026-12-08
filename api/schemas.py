from pydantic import BaseModel, ConfigDict, Field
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
    step_index: int | None = None
    attempt: int | None = None
    event_type: str
    name: str | None

    message: str
    status: str

    line: int | None
    col: int | None

    args: dict | None
    result_summary: dict | None
    event_metadata: dict | None = None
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

class TraceEvent(BaseModel):
    sequence: int
    event_type: str
    name: str | None = None
    message: str
    status: str

    line: int | None = None
    col: int | None = None

    args: dict | None = None
    result_summary: dict | None = None
    event_metadata: dict | None = None

    duration_ms: int | None = None
    timestamp: datetime

    model_config = ConfigDict(from_attributes=True)    

class AttemptTrace(BaseModel):
    attempt: int
    status: str

    started_at: datetime | None = None
    finished_at: datetime | None = None
    duration_ms: int | None = None

    events: list[TraceEvent] = Field(default_factory=list)

class StepTrace(BaseModel):
    step_index: int
    step: str
    status: str

    started_at: datetime | None = None
    finished_at: datetime | None = None
    duration_ms: int | None = None

    attempts: list[AttemptTrace] = Field(default_factory=list)
    events: list[TraceEvent] = Field(default_factory=list)

class ExecutionTraceResponse(ExecutionResponse):
    duration_ms: int | None = None

    steps: list[StepTrace] = Field(default_factory=list)
    ungrouped_events: list[TraceEvent] = Field(
        default_factory=list
    )

    trace_complete: bool

class ErrorDetail(BaseModel):
    field: str
    message: str


class ErrorResponse(BaseModel):
    code: str
    message: str
    details: list[ErrorDetail] | None = None


class ErrorEnvelope(BaseModel):
    error: ErrorResponse    