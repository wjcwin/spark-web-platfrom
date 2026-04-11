"""SchedulePlan model - compatible with SQLite and PostgreSQL."""

from datetime import datetime
from uuid import uuid4

from sqlalchemy import String, DateTime
from sqlalchemy.orm import Mapped, mapped_column

from src.lib.database import Base


class SchedulePlan(Base):
    """Schedule plan model."""

    __tablename__ = "schedule_plans"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    target_id: Mapped[str] = mapped_column(String(36), nullable=False)
    target_type: Mapped[str] = mapped_column(String(50), nullable=False)
    cron_expression: Mapped[str] = mapped_column(String(100), nullable=False)
    next_run_time: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    status: Mapped[str] = mapped_column(String(50), default="active")
    last_run_time: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Target type constants
    TARGET_TASK = "task"
    TARGET_WORKFLOW = "workflow"

    # Status constants
    STATUS_ACTIVE = "active"
    STATUS_PAUSED = "paused"

    def __repr__(self) -> str:
        return f"<SchedulePlan(id={self.id}, cron={self.cron_expression})>"