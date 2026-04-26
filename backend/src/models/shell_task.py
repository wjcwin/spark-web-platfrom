"""ShellTask model - shell command task type."""

from sqlalchemy import String, Text, Integer, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base_task import BaseTask


class ShellTask(BaseTask):
    """Shell command task configuration model."""

    __tablename__ = "shell_tasks"

    # Foreign key to base_tasks (joined table inheritance)
    id: Mapped[str] = mapped_column(
        String(36), ForeignKey("base_tasks.id"), primary_key=True
    )

    # Shell-specific fields
    command: Mapped[str] = mapped_column(Text, nullable=False)
    working_directory: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    timeout: Mapped[int] = mapped_column(Integer, default=300)

    __mapper_args__ = {
        "polymorphic_identity": "shell",
    }

    def __repr__(self) -> str:
        return f"<ShellTask(id={self.id}, name={self.name}, command={self.command[:50]}...)>"