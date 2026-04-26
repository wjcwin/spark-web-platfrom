"""SparkTask model - Spark-on-K8s task type."""

from typing import Any

from sqlalchemy import String, JSON, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base_task import BaseTask


class SparkTask(BaseTask):
    """Spark task configuration model."""

    __tablename__ = "spark_tasks"

    # Foreign key to base_tasks (joined table inheritance)
    id: Mapped[str] = mapped_column(
        String(36), ForeignKey("base_tasks.id"), primary_key=True
    )

    # Spark-specific fields
    image: Mapped[str] = mapped_column(String(500), nullable=False)
    main_class: Mapped[str | None] = mapped_column(String(500), nullable=True)
    main_application_file: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    arguments: Mapped[Any] = mapped_column(JSON, default=list)
    spark_config: Mapped[Any] = mapped_column(JSON, default=dict)
    driver_config: Mapped[Any] = mapped_column(JSON, default=dict)
    executor_config: Mapped[Any] = mapped_column(JSON, default=dict)

    __mapper_args__ = {
        "polymorphic_identity": "spark",
    }

    def __repr__(self) -> str:
        return f"<SparkTask(id={self.id}, name={self.name})>"