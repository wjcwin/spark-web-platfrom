"""Termination service for stopping running tasks."""

from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.execution_record import ExecutionRecord
from src.services.execution_service import ExecutionService
from src.integrations.spark_operator import SparkOperatorClient
from src.lib.logging import get_logger

logger = get_logger(__name__)


class TerminationService:
    """Service for terminating running executions."""

    def __init__(
        self,
        session: AsyncSession,
        spark_client: SparkOperatorClient | None = None,
    ):
        self.session = session
        self.spark_client = spark_client or SparkOperatorClient()
        self.execution_service = ExecutionService(session)

    async def terminate_execution(self, execution_id: str) -> ExecutionRecord:
        """Terminate a running execution."""
        execution = await self.execution_service.get_execution(execution_id)

        if not execution:
            raise ValueError(f"Execution not found: {execution_id}")

        if execution.is_terminal():
            logger.warning(f"Execution {execution_id} already in terminal state: {execution.status}")
            return execution

        # Delete SparkApplication from Kubernetes
        if execution.spark_app_id:
            try:
                await self.spark_client.delete_spark_application(execution.spark_app_id)
                logger.info(f"Deleted SparkApplication: {execution.spark_app_id}")
            except Exception as e:
                logger.error(f"Failed to delete SparkApplication: {e}")

        # Update execution status
        execution.status = ExecutionRecord.STATUS_TERMINATED
        execution.end_time = datetime.utcnow()

        if execution.start_time:
            execution.duration = int(
                (execution.end_time - execution.start_time).total_seconds()
            )

        await self.session.commit()
        await self.session.refresh(execution)

        logger.info(f"Terminated execution: {execution_id}")
        return execution