"""Workflow model - compatible with SQLite and PostgreSQL."""

from datetime import datetime
from typing import Any
from uuid import uuid4

from sqlalchemy import String, Text, DateTime, JSON
from sqlalchemy.orm import Mapped, mapped_column

from src.lib.database import Base


class Workflow(Base):
    """Workflow model."""

    __tablename__ = "workflows"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    name: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    tasks: Mapped[Any] = mapped_column(JSON, nullable=False)
    failure_policy: Mapped[str] = mapped_column(String(50), default="stop")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Failure policy constants
    POLICY_STOP = "stop"
    POLICY_CONTINUE = "continue"
    POLICY_SKIP = "skip"

    def __repr__(self) -> str:
        return f"<Workflow(id={self.id}, name={self.name})>"

    def get_task_nodes(self) -> list[dict]:
        """Get task nodes from workflow."""
        return self.tasks.get("nodes", [])

    def get_task_edges(self) -> list[dict]:
        """Get task edges from workflow."""
        return self.tasks.get("edges", [])

    def get_task_ids(self) -> list[str]:
        """Get all task IDs in workflow."""
        nodes = self.get_task_nodes()
        return [node.get("id") for node in nodes if node.get("id")]