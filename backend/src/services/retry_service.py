"""Retry service for handling task retries."""

from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.execution_record import ExecutionRecord
from src.models.spark_task import SparkTask
from src.services.execution_service import ExecutionService
from src.lib.logging import get_logger

logger = get_logger(__name__)


class RetryService:
    """Service for handling task retries."""

    def __init__(self, session: AsyncSession):
        self.session = session
        self.execution_service = ExecutionService(session)

    async def should_retry(
        self,
        execution: ExecutionRecord,
        task: SparkTask,
    ) -> bool:
        """Check if execution should be retried."""
        if execution.status != ExecutionRecord.STATUS_FAILED:
            return False

        if execution.trigger_source == ExecutionRecord.TRIGGER_RETRY:
            # Already a retry, check if more retries allowed
            pass

        if execution.retry_count >= task.retry_count:
            logger.info(f"Max retries ({task.retry_count}) reached for execution {execution.id}")
            return False

        return True

    async def schedule_retry(
        self,
        execution: ExecutionRecord,
        task: SparkTask,
    ) -> ExecutionRecord | None:
        """Schedule a retry for failed execution."""
        if not await self.should_retry(execution, task):
            return None

        # Increment retry count
        execution.retry_count += 1
        execution.status = ExecutionRecord.STATUS_RETRYING
        await self.session.commit()
        await self.session.refresh(execution)

        logger.info(f"Scheduling retry {execution.retry_count}/{task.retry_count} for execution {execution.id}")

        # In production, this would schedule via APScheduler or similar
        # For now, we'll trigger immediately
        return await self.execute_retry(execution, task)

    async def execute_retry(
        self,
        execution: ExecutionRecord,
        task: SparkTask,
    ) -> ExecutionRecord:
        """Execute a retry."""
        # Create new execution record
        new_execution = ExecutionRecord(
            task_id=task.id,
            trigger_source=ExecutionRecord.TRIGGER_RETRY,
            retry_count=execution.retry_count,
            status=ExecutionRecord.STATUS_PENDING,
        )
        self.session.add(new_execution)
        await self.session.commit()
        await self.session.refresh(new_execution)

        # Execute the task
        return await self.execution_service.execute_task(task)