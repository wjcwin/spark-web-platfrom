"""AlertChannel model - compatible with SQLite and PostgreSQL."""

from datetime import datetime
from typing import Any
from uuid import uuid4

from sqlalchemy import String, Boolean, DateTime, JSON
from sqlalchemy.orm import Mapped, mapped_column

from src.lib.database import Base


class AlertChannel(Base):
    """Alert channel model."""

    __tablename__ = "alert_channels"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    type: Mapped[str] = mapped_column(String(50), nullable=False)
    config: Mapped[Any] = mapped_column(JSON, nullable=False)
    verified: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Type constants
    TYPE_EMAIL = "email"
    TYPE_WECOM = "wecom"
    TYPE_DINGTALK = "dingtalk"
    TYPE_FEISHU = "feishu"

    def __repr__(self) -> str:
        return f"<AlertChannel(id={self.id}, name={self.name}, type={self.type})>"