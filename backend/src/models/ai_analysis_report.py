"""AIAnalysisReport model - compatible with SQLite and PostgreSQL."""

from datetime import datetime
from uuid import uuid4

from sqlalchemy import String, Text, Integer, DateTime
from sqlalchemy.orm import Mapped, mapped_column

from src.lib.database import Base


class AIAnalysisReport(Base):
    """AI analysis report model."""

    __tablename__ = "ai_analysis_reports"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    execution_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    task_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    workflow_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    analysis_type: Mapped[str] = mapped_column(String(50), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    tokens_used: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)

    # Analysis type constants
    TYPE_SINGLE = "single"
    TYPE_TREND = "trend"

    def __repr__(self) -> str:
        return f"<AIAnalysisReport(id={self.id}, type={self.analysis_type})>"