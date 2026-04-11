"""Alert service for managing alert channels and sending notifications."""

from datetime import datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.alert_channel import AlertChannel
from src.models.execution_record import ExecutionRecord
from src.integrations.alerting import AlertSender
from src.lib.logging import get_logger

logger = get_logger(__name__)


class AlertService:
    """Service for managing alert channels and sending alerts."""

    def __init__(
        self,
        session: AsyncSession,
        alert_sender: AlertSender | None = None,
    ):
        self.session = session
        self.alert_sender = alert_sender or AlertSender()

    async def create_channel(
        self,
        name: str,
        channel_type: str,
        config: dict[str, Any],
    ) -> AlertChannel:
        """Create a new alert channel."""
        channel = AlertChannel(
            name=name,
            type=channel_type,
            config=config,
            verified=False,
        )
        self.session.add(channel)
        await self.session.commit()
        await self.session.refresh(channel)
        logger.info(f"Created alert channel: {channel.id}")
        return channel

    async def get_channel(self, channel_id: str) -> AlertChannel | None:
        """Get an alert channel by ID."""
        result = await self.session.execute(
            select(AlertChannel).where(AlertChannel.id == channel_id)
        )
        return result.scalar_one_or_none()

    async def list_channels(self) -> list[AlertChannel]:
        """List all alert channels."""
        result = await self.session.execute(
            select(AlertChannel).order_by(AlertChannel.created_at.desc())
        )
        return list(result.scalars().all())

    async def update_channel(
        self,
        channel_id: str,
        **updates: Any,
    ) -> AlertChannel | None:
        """Update an alert channel."""
        channel = await self.get_channel(channel_id)
        if not channel:
            return None

        for key, value in updates.items():
            if hasattr(channel, key) and value is not None:
                setattr(channel, key, value)

        channel.updated_at = datetime.utcnow()
        await self.session.commit()
        await self.session.refresh(channel)
        return channel

    async def delete_channel(self, channel_id: str) -> bool:
        """Delete an alert channel."""
        channel = await self.get_channel(channel_id)
        if not channel:
            return False

        await self.session.delete(channel)
        await self.session.commit()
        return True

    async def verify_channel(self, channel_id: str) -> bool:
        """Verify an alert channel by sending a test message."""
        channel = await self.get_channel(channel_id)
        if not channel:
            return False

        success = await self.alert_sender.send_alert(
            channel_type=channel.type,
            config=channel.config,
            message="Verification test from Spark Task Management Platform",
        )

        if success:
            channel.verified = True
            await self.session.commit()

        return success

    async def send_execution_alert(
        self,
        execution: ExecutionRecord,
        task_name: str,
        channel_ids: list[str],
    ) -> None:
        """Send alert for execution failure."""
        if execution.status != ExecutionRecord.STATUS_FAILED:
            return

        message = f"""Spark Task Failed

Task: {task_name}
Execution ID: {execution.id}
Status: {execution.status}
Time: {execution.end_time or execution.start_time}
Error: {execution.error_message or 'Unknown error'}

Please check the execution logs for details.
"""

        for channel_id in channel_ids:
            channel = await self.get_channel(channel_id)
            if channel and channel.verified:
                await self.alert_sender.send_alert(
                    channel_type=channel.type,
                    config=channel.config,
                    message=message,
                )