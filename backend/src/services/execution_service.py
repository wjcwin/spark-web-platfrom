"""Execution service for managing task executions."""

from datetime import datetime
from typing import Any

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.base_task import BaseTask
from src.models.execution_record import ExecutionRecord
from src.models.spark_task import SparkTask
from src.services.spark_application_builder import SparkApplicationBuilder
from src.integrations.spark_operator import SparkOperatorClient
from src.lib.logging import get_logger

logger = get_logger(__name__)


class ExecutionService:
    """Service for managing task executions."""

    def __init__(
        self,
        session: AsyncSession,
        spark_builder: SparkApplicationBuilder | None = None,
        spark_client: SparkOperatorClient | None = None,
    ):
        self.session = session
        self.spark_builder = spark_builder or SparkApplicationBuilder()
        # Lazy initialization - don't create SparkOperatorClient here
        self._spark_client = spark_client

    def _get_spark_client(self) -> SparkOperatorClient:
        """Get Spark client (lazy)."""
        if self._spark_client is None:
            self._spark_client = SparkOperatorClient()
        return self._spark_client

    async def execute_task(
        self,
        task: BaseTask,  # Changed from SparkTask to BaseTask
        trigger_source: str = ExecutionRecord.TRIGGER_MANUAL,
    ) -> ExecutionRecord:
        """Execute a task based on its type."""
        # Create execution record
        execution = ExecutionRecord(
            task_id=task.id,
            task_type=task.task_type,  # New field
            status=ExecutionRecord.STATUS_PENDING,
            trigger_source=trigger_source,
        )
        self.session.add(execution)
        await self.session.commit()
        await self.session.refresh(execution)

        try:
            # Dispatch based on task type
            if task.task_type == BaseTask.TYPE_SHELL:
                return await self._execute_shell_task(task, execution)
            elif task.task_type == BaseTask.TYPE_SPARK:
                return await self._execute_spark_task(task, execution)
            else:
                raise ValueError(f"Unknown task type: {task.task_type}")

        except Exception as e:
            execution.status = ExecutionRecord.STATUS_FAILED
            execution.error_message = str(e)
            execution.end_time = datetime.utcnow()
            await self.session.commit()
            logger.error(f"Failed to execute task: {e}")
            raise

    async def _execute_spark_task(
        self,
        task,  # Will be SparkTask polymorphic
        execution: ExecutionRecord,
    ) -> ExecutionRecord:
        """Execute a Spark task (original logic)."""
        spark_client = self._get_spark_client()

        # Check if Kubernetes is available
        if not spark_client.is_available():
            execution.status = ExecutionRecord.STATUS_FAILED
            execution.error_message = "Kubernetes is not available. Please configure kubeconfig or run in-cluster."
            execution.end_time = datetime.utcnow()
            await self.session.commit()
            logger.warning(f"Spark task execution skipped: Kubernetes unavailable for task {task.id}")
            return execution

        # Build SparkApplication
        app_name, manifest = self.spark_builder.build_application(
            task_id=task.id,
            task_name=task.name,
            image=task.image,
            main_class=task.main_class,
            main_application_file=task.main_application_file,
            arguments=task.arguments,
            spark_config=task.spark_config,
            driver_config=task.driver_config,
            executor_config=task.executor_config,
        )

        # Submit to Kubernetes
        await spark_client.submit_spark_application(manifest)

        # Update execution record
        execution.status = ExecutionRecord.STATUS_SUBMITTED
        execution.spark_app_id = app_name
        execution.start_time = datetime.utcnow()
        await self.session.commit()

        logger.info(f"Submitted execution: {execution.id}, app: {app_name}")
        return execution

    async def _execute_shell_task(
        self,
        task,  # Will be ShellTask polymorphic
        execution: ExecutionRecord,
    ) -> ExecutionRecord:
        """Execute a shell task synchronously."""
        from src.services.shell_executor import ShellExecutor

        execution.status = ExecutionRecord.STATUS_RUNNING
        execution.start_time = datetime.utcnow()
        await self.session.commit()

        # Execute command
        executor = ShellExecutor()
        result = await executor.execute(
            command=task.command,
            working_directory=task.working_directory,
            timeout=task.timeout,
        )

        # Update execution with results
        execution.end_time = datetime.utcnow()
        execution.duration = int(
            (execution.end_time - execution.start_time).total_seconds()
        )

        # Build logs
        log_content = f"Command: {task.command}\n"
        log_content += f"Working Directory: {task.working_directory or 'default'}\n"
        log_content += f"Exit Code: {result['exit_code']}\n\n"
        log_content += f"STDOUT:\n{result['stdout']}\n\n"
        log_content += f"STDERR:\n{result['stderr']}\n"

        if result['error']:
            log_content += f"\nError: {result['error']}\n"

        execution.logs = log_content

        if result["success"]:
            execution.status = ExecutionRecord.STATUS_COMPLETED
            logger.info(f"Shell task completed: {execution.id}")
        else:
            execution.status = ExecutionRecord.STATUS_FAILED
            execution.error_message = result.get("error", "Command failed")
            logger.warning(f"Shell task failed: {execution.id}, error: {execution.error_message}")

        await self.session.commit()
        return execution

    async def get_execution(self, execution_id: str) -> ExecutionRecord | None:
        """Get an execution by ID."""
        result = await self.session.execute(
            select(ExecutionRecord).where(ExecutionRecord.id == execution_id)
        )
        return result.scalar_one_or_none()

    async def list_executions(
        self,
        page: int = 1,
        page_size: int = 20,
        task_id: str | None = None,
        workflow_id: str | None = None,
        status: str | None = None,
        include_steps: bool = False,
    ) -> tuple[list[ExecutionRecord], int]:
        """List executions with pagination.

        By default, only returns top-level executions:
        - Standalone task executions (has task_id, no workflow_id)
        - Workflow executions (has workflow_id, no task_id)

        Workflow step executions are hidden unless include_steps=True.
        """
        query = select(ExecutionRecord)

        # By default, exclude workflow step executions
        # Step executions have both workflow_id AND task_id
        if not include_steps:
            # Only show: (no workflow_id) OR (no task_id)
            query = query.where(
                (ExecutionRecord.workflow_id.is_(None)) |
                (ExecutionRecord.task_id.is_(None))
            )

        if task_id:
            query = query.where(ExecutionRecord.task_id == task_id)
        if workflow_id:
            query = query.where(ExecutionRecord.workflow_id == workflow_id)
        if status:
            query = query.where(ExecutionRecord.status == status)

        # Count total
        count_query = select(func.count()).select_from(query.subquery())
        total_result = await self.session.execute(count_query)
        total = total_result.scalar()

        # Get paginated results
        query = query.order_by(ExecutionRecord.created_at.desc())
        query = query.offset((page - 1) * page_size).limit(page_size)

        result = await self.session.execute(query)
        executions = list(result.scalars().all())

        return executions, total

    async def update_execution_status(
        self,
        execution: ExecutionRecord,
        status: str,
        error_message: str | None = None,
    ) -> ExecutionRecord:
        """Update execution status."""
        execution.status = status
        if error_message:
            execution.error_message = error_message

        if status in (
            ExecutionRecord.STATUS_COMPLETED,
            ExecutionRecord.STATUS_FAILED,
            ExecutionRecord.STATUS_TERMINATED,
        ):
            execution.end_time = datetime.utcnow()
            if execution.start_time:
                execution.duration = int(
                    (execution.end_time - execution.start_time).total_seconds()
                )

        await self.session.commit()
        await self.session.refresh(execution)
        return execution

    async def sync_execution_status(self, execution: ExecutionRecord) -> ExecutionRecord:
        """Sync execution status from Kubernetes."""
        if not execution.spark_app_id:
            return execution

        spark_client = self._get_spark_client()

        # If Kubernetes is not available, skip sync
        if not spark_client.is_available():
            logger.debug(f"Skipping status sync for execution {execution.id}: Kubernetes unavailable")
            return execution

        try:
            status_info = await spark_client.get_spark_application_status(
                execution.spark_app_id
            )

            state = status_info.get("state", "UNKNOWN")

            # Map Spark operator states to our states
            state_mapping = {
                "SUBMITTED": ExecutionRecord.STATUS_SUBMITTED,
                "RUNNING": ExecutionRecord.STATUS_RUNNING,
                "COMPLETED": ExecutionRecord.STATUS_COMPLETED,
                "FAILED": ExecutionRecord.STATUS_FAILED,
                "UNKNOWN": execution.status,
                "UNAVAILABLE": execution.status,
            }

            new_status = state_mapping.get(state, execution.status)

            if status_info.get("web_ui_url"):
                execution.webui_url = status_info["web_ui_url"]

            if new_status != execution.status:
                await self.update_execution_status(
                    execution,
                    new_status,
                    status_info.get("error_message"),
                )

            return execution

        except Exception as e:
            logger.error(f"Failed to sync execution status: {e}")
            return execution

    async def terminate_execution(self, execution: ExecutionRecord) -> ExecutionRecord:
        """Terminate a running execution."""
        if execution.is_terminal():
            return execution

        spark_client = self._get_spark_client()

        if execution.spark_app_id and spark_client.is_available():
            await spark_client.delete_spark_application(execution.spark_app_id)

        return await self.update_execution_status(
            execution, ExecutionRecord.STATUS_TERMINATED
        )