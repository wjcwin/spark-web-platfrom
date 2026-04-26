"""ExecutionRecord model - compatible with SQLite and PostgreSQL."""

from datetime import datetime
from uuid import uuid4

from sqlalchemy import String, Text, Integer, DateTime
from sqlalchemy.orm import Mapped, mapped_column

from src.lib.database import Base


class ExecutionRecord(Base):
    """Execution record model."""

    __tablename__ = "execution_records"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    task_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    task_type: Mapped[str] = mapped_column(String(50), nullable=False, default="spark")
    workflow_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    workflow_step_index: Mapped[int | None] = mapped_column(Integer, nullable=True)
    spark_app_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    status: Mapped[str] = mapped_column(String(50), nullable=False)
    trigger_source: Mapped[str] = mapped_column(String(50), nullable=False)
    start_time: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    end_time: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    duration: Mapped[int | None] = mapped_column(Integer, nullable=True)
    logs: Mapped[str | None] = mapped_column(Text, nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    retry_count: Mapped[int] = mapped_column(Integer, default=0)
    webui_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)

    # Status constants
    STATUS_PENDING = "PENDING"
    STATUS_SUBMITTED = "SUBMITTED"
    STATUS_RUNNING = "RUNNING"
    STATUS_COMPLETED = "COMPLETED"
    STATUS_FAILED = "FAILED"
    STATUS_RETRYING = "RETRYING"
    STATUS_TERMINATED = "TERMINATED"

    # Task type constants
    TYPE_SPARK = "spark"
    TYPE_SHELL = "shell"

    # Trigger source constants
    TRIGGER_MANUAL = "manual"
    TRIGGER_SCHEDULED = "scheduled"
    TRIGGER_RETRY = "retry"

    def __repr__(self) -> str:
        return f"<ExecutionRecord(id={self.id}, status={self.status})>"

    def is_terminal(self) -> bool:
        """Check if execution is in terminal state."""
        return self.status in (
            self.STATUS_COMPLETED,
            self.STATUS_FAILED,
            self.STATUS_TERMINATED,
        )

    def is_running(self) -> bool:
        """Check if execution is running."""
        return self.status in (self.STATUS_SUBMITTED, self.STATUS_RUNNING)