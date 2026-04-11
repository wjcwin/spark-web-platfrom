"""Workflow execution engine."""

from datetime import datetime
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from src.models.workflow import Workflow
from src.models.execution_record import ExecutionRecord
from src.models.spark_task import SparkTask
from src.services.workflow_service import WorkflowService
from src.services.execution_service import ExecutionService
from src.lib.logging import get_logger

logger = get_logger(__name__)


class WorkflowEngine:
    """Engine for executing workflows."""

    def __init__(
        self,
        session: AsyncSession,
        workflow_service: WorkflowService | None = None,
        execution_service: ExecutionService | None = None,
    ):
        self.session = session
        self.workflow_service = workflow_service or WorkflowService(session)
        self.execution_service = execution_service or ExecutionService(session)

    async def execute_workflow(
        self,
        workflow: Workflow,
        trigger_source: str = ExecutionRecord.TRIGGER_MANUAL,
    ) -> ExecutionRecord:
        """Execute a workflow."""
        # Create main execution record
        execution = ExecutionRecord(
            workflow_id=workflow.id,
            status=ExecutionRecord.STATUS_PENDING,
            trigger_source=trigger_source,
        )
        self.session.add(execution)
        await self.session.commit()
        await self.session.refresh(execution)

        # Get execution order
        task_ids = self.workflow_service.get_execution_order(workflow.tasks)

        try:
            execution.status = ExecutionRecord.STATUS_RUNNING
            execution.start_time = datetime.utcnow()
            await self.session.commit()

            # Execute tasks in order
            for step_index, task_id in enumerate(task_ids):
                # Get task
                task = await self.session.get(SparkTask, task_id)
                if not task:
                    logger.warning(f"Task not found: {task_id}, skipping")
                    continue

                # Execute task
                task_execution = await self.execution_service.execute_task(task)

                # Wait for completion (in production, this would be async)
                # For now, we'll just track the step
                task_execution.workflow_step_index = step_index
                await self.session.commit()

                # Check for failure
                if task_execution.status == ExecutionRecord.STATUS_FAILED:
                    if workflow.failure_policy == Workflow.POLICY_STOP:
                        execution.status = ExecutionRecord.STATUS_FAILED
                        execution.error_message = f"Task {task_id} failed"
                        break
                    elif workflow.failure_policy == Workflow.POLICY_SKIP:
                        logger.info(f"Skipping failed task: {task_id}")
                        continue
                    else:  # continue
                        logger.warning(f"Task {task_id} failed, continuing workflow")

            if execution.status == ExecutionRecord.STATUS_RUNNING:
                execution.status = ExecutionRecord.STATUS_COMPLETED

        except Exception as e:
            execution.status = ExecutionRecord.STATUS_FAILED
            execution.error_message = str(e)
            logger.error(f"Workflow execution failed: {e}")

        execution.end_time = datetime.utcnow()
        if execution.start_time:
            execution.duration = int(
                (execution.end_time - execution.start_time).total_seconds()
            )
        await self.session.commit()
        await self.session.refresh(execution)

        return execution