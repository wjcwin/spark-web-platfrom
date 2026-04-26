"""Log API endpoints."""

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from src.lib.database import get_async_session
from src.services.execution_service import ExecutionService
from src.services.log_service import LogService
from src.models.execution_record import ExecutionRecord
from src.models.base_task import BaseTask

router = APIRouter()


class LogResponse(BaseModel):
    """Log response."""

    logs: str


class StepLog(BaseModel):
    """Log for a single workflow step."""

    step_index: int
    task_id: str
    task_name: str | None
    task_type: str
    status: str
    duration: int | None
    logs: str
    error_message: str | None


class WorkflowLogsResponse(BaseModel):
    """Structured logs response for workflow executions."""

    workflow_name: str | None
    workflow_status: str
    workflow_duration: int | None
    total_steps: int
    steps: list[StepLog]


async def _get_task_name(session: AsyncSession, task_id: str) -> str | None:
    """Get task name by ID."""
    if not task_id:
        return None
    result = await session.execute(
        select(BaseTask.name).where(BaseTask.id == task_id)
    )
    return result.scalar_one_or_none()


@router.get("/executions/{execution_id}/logs")
async def get_execution_logs(
    execution_id: str,
    tail_lines: int = Query(default=1000, ge=1, le=100000),
    session: AsyncSession = Depends(get_async_session),
):
    """Get execution logs."""
    execution_service = ExecutionService(session)
    execution = await execution_service.get_execution(execution_id)

    if not execution:
        raise HTTPException(status_code=404, detail="Execution not found")

    # For shell tasks, logs are stored directly in execution.logs
    if execution.task_type == ExecutionRecord.TYPE_SHELL:
        if execution.logs:
            return LogResponse(logs=execution.logs)
        else:
            return LogResponse(logs="No logs available yet. Task may still be running.")

    # For workflow executions, return structured logs by step
    if execution.workflow_id:
        # Get workflow name
        from src.models.workflow import Workflow
        workflow_result = await session.execute(
            select(Workflow.name).where(Workflow.id == execution.workflow_id)
        )
        workflow_name = workflow_result.scalar_one_or_none()

        # Get all step executions for this workflow
        result = await session.execute(
            select(ExecutionRecord)
            .where(ExecutionRecord.workflow_id == execution.workflow_id)
            .where(ExecutionRecord.task_id.isnot(None))  # Only step executions
            .order_by(ExecutionRecord.workflow_step_index)
        )
        step_executions = list(result.scalars().all())

        if not step_executions:
            return WorkflowLogsResponse(
                workflow_name=workflow_name,
                workflow_status=execution.status,
                workflow_duration=execution.duration,
                total_steps=0,
                steps=[],
            )

        # Build structured step logs
        steps_logs: list[StepLog] = []
        for step in step_executions:
            task_name = await _get_task_name(session, step.task_id) if step.task_id else None

            # Get logs for this step
            step_logs = ""
            if step.logs:
                step_logs = step.logs
            else:
                # Try to get logs from Kubernetes for Spark tasks
                if step.spark_app_id and step.task_type != ExecutionRecord.TYPE_SHELL:
                    log_service = LogService()
                    k8s_logs = await log_service.collect_logs(
                        spark_app_id=step.spark_app_id,
                        tail_lines=tail_lines,
                    )
                    if k8s_logs and not k8s_logs.startswith("Kubernetes is not available"):
                        step_logs = k8s_logs
                        # Cache logs
                        step.logs = k8s_logs
                        await session.commit()

            steps_logs.append(StepLog(
                step_index=step.workflow_step_index or 0,
                task_id=step.task_id or "",
                task_name=task_name,
                task_type=step.task_type,
                status=step.status,
                duration=step.duration,
                logs=step_logs or "(No logs available)",
                error_message=step.error_message,
            ))

        return WorkflowLogsResponse(
            workflow_name=workflow_name,
            workflow_status=execution.status,
            workflow_duration=execution.duration,
            total_steps=len(step_executions),
            steps=steps_logs,
        )

    # For Spark tasks, get logs from Kubernetes
    if not execution.spark_app_id:
        raise HTTPException(status_code=400, detail="Execution not yet submitted to Kubernetes")

    log_service = LogService()
    logs = await log_service.collect_logs(
        spark_app_id=execution.spark_app_id,
        tail_lines=tail_lines,
    )

    # Update execution record with logs if not already stored
    if logs and not execution.logs:
        execution.logs = logs
        await session.commit()

    return LogResponse(logs=logs)