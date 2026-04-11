"""BuildRecord model - compatible with SQLite and PostgreSQL."""

from datetime import datetime
from uuid import uuid4

from sqlalchemy import String, Text, Integer, DateTime
from sqlalchemy.orm import Mapped, mapped_column

from src.lib.database import Base


class BuildRecord(Base):
    """Build record model."""

    __tablename__ = "build_records"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    repo_id: Mapped[str] = mapped_column(String(36), nullable=False)
    branch: Mapped[str] = mapped_column(String(255), nullable=False)
    commit_hash: Mapped[str | None] = mapped_column(String(40), nullable=True)
    status: Mapped[str] = mapped_column(String(50), nullable=False)
    image_tag: Mapped[str | None] = mapped_column(String(500), nullable=True)
    build_log: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    # Status constants
    STATUS_PENDING = "pending"
    STATUS_RUNNING = "running"
    STATUS_SUCCESS = "success"
    STATUS_FAILED = "failed"

    def __repr__(self) -> str:
        return f"<BuildRecord(id={self.id}, status={self.status})>"