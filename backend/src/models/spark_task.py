"""SparkTask model - compatible with SQLite and PostgreSQL."""

from datetime import datetime
from typing import Any
from uuid import uuid4

from sqlalchemy import String, Text, Integer, DateTime, JSON
from sqlalchemy.orm import Mapped, mapped_column

from src.lib.database import Base


class SparkTask(Base):
    """Spark task configuration model."""

    __tablename__ = "spark_tasks"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    name: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    image: Mapped[str] = mapped_column(String(500), nullable=False)
    main_class: Mapped[str | None] = mapped_column(String(500), nullable=True)
    main_application_file: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    arguments: Mapped[Any] = mapped_column(JSON, default=list)
    spark_config: Mapped[Any] = mapped_column(JSON, default=dict)
    driver_config: Mapped[Any] = mapped_column(JSON, default=dict)
    executor_config: Mapped[Any] = mapped_column(JSON, default=dict)
    retry_count: Mapped[int] = mapped_column(Integer, default=0)
    retry_interval: Mapped[int] = mapped_column(Integer, default=60)
    alert_channels: Mapped[Any] = mapped_column(JSON, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

    def __repr__(self) -> str:
        return f"<SparkTask(id={self.id}, name={self.name})>"