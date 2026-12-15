from datetime import datetime, timezone
from enum import Enum
from uuid import UUID, uuid4

from sqlalchemy import DateTime, Enum as SQLEnum, ForeignKey, Integer, Text, String, Index, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


# -------------------------
# Execution status
# -------------------------

class ExecutionStatus(str, Enum):
    SUBMITTED = "submitted"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    TIMED_OUT = "timed_out"


# -------------------------
# Script
# -------------------------

class Script(Base):
    __tablename__ = "scripts"

    id: Mapped[UUID] = mapped_column(
        primary_key=True,
        default=uuid4
    )

    owner_id: Mapped[str | None] = mapped_column(
        String(64),
        nullable=True,
        index=True
)

    name: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    source: Mapped[str] = mapped_column(
        Text,
        nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    executions: Mapped[list["Execution"]] = relationship(
        back_populates="script",
        cascade="all, delete-orphan"
    )


# -------------------------
# Execution
# -------------------------

class Execution(Base):
    __tablename__ = "executions"

    id: Mapped[UUID] = mapped_column(
        primary_key=True,
        default=uuid4
    )

    script_id: Mapped[UUID] = mapped_column(
        ForeignKey("scripts.id"),
        nullable=False
    )

    status: Mapped[ExecutionStatus] = mapped_column(
        SQLEnum(ExecutionStatus),
        nullable=False,
        default=ExecutionStatus.SUBMITTED
    )

    submitted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
)

    started_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    finished_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    error_message: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    # NEW: Failure category
    error_type: Mapped[str | None] = mapped_column(
        String(30),
        nullable=True
    )

    # NEW: Actual exception class
    exception_type: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True
    )

    error_line: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True
    )

    error_col: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True
    )

    script: Mapped["Script"] = relationship(
        back_populates="executions"
    )

    logs: Mapped[list["ExecutionLog"]] = relationship(
        back_populates="execution"
    )
    __table_args__ = (
    Index(
        "ix_executions_script_id_started_at",
        "script_id",
        started_at.desc().nulls_last(),
        id.desc(),
    ),
    Index(
        "ix_executions_status",
        "status",
    ),
)


# -------------------------
# Execution Log
# -------------------------

class ExecutionLog(Base):
    __tablename__ = "execution_logs"

    id: Mapped[UUID] = mapped_column(
        primary_key=True,
        default=uuid4
    )

    execution_id: Mapped[UUID] = mapped_column(
        ForeignKey("executions.id"),
        nullable=False
    )

    step: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    step_index: Mapped[int | None] =mapped_column(
        Integer, 
        nullable=True
    )
    
    attempt: Mapped[int | None] =mapped_column(
        Integer, 
        nullable=True
    )

    event_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False
    )

    name: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True
    )

    message: Mapped[str] = mapped_column(
        Text,
        nullable=False
    )

    status: Mapped[str] = mapped_column(
        String(50),
        nullable=False
    )

    line: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True
    )

    col: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True
    )

    args: Mapped[dict | None] = mapped_column(
        JSONB,
        nullable=True
    )

    result_summary: Mapped[dict | None] = mapped_column(
        JSONB,
        nullable=True
    )

    event_metadata: Mapped[dict| None] = mapped_column(
        JSONB,
        nullable=True
    )

    duration_ms: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True
    )

    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    sequence: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    execution: Mapped["Execution"] = relationship(
        back_populates="logs"
    )

    __table_args__ = (
    Index(
        "ix_execution_logs_execution_id_sequence",
        "execution_id",
        "sequence",
    ),
)