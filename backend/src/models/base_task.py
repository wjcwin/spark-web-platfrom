"""BaseTask model - abstract base class for all task types."""

from datetime import datetime
from typing import Any
from uuid import uuid4

from sqlalchemy import String, Text, Integer, DateTime, JSON
from sqlalchemy.orm import Mapped, mapped_column

from src.lib.database import Base


class BaseTask(Base):
    """Abstract base class for all task types."""

    __tablename__ = "base_tasks"
    __abstract__ = False  # Joined Table Inheritance

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    name: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    task_type: Mapped[str] = mapped_column(String(50), nullable=False)
    retry_count: Mapped[int] = mapped_column(Integer, default=0)
    retry_interval: Mapped[int] = mapped_column(Integer, default=60)
    alert_channels: Mapped[Any] = mapped_column(JSON, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Task type constants
    TYPE_SPARK = "spark"
    TYPE_SHELL = "shell"

    __mapper_args__ = {
        "polymorphic_on": "task_type",
        "polymorphic_identity": "base",
    }

    def __repr__(self) -> str:
        return f"<BaseTask(id={self.id}, name={self.name}, type={self.task_type})>"