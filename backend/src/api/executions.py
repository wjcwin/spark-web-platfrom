"""Execution record API endpoints."""

from typing import Any
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.lib.database import get_async_session
from src.services.execution_service import ExecutionService
from src.models.execution_record import ExecutionRecord
from src.models.base_task import BaseTask
from src.models.workflow import Workflow

router = APIRouter()


class ExecutionResponse(BaseModel):
    """Execution response."""

    id: str
    task_id: str | None
    task_name: str | None = None
    task_type: str | None = None
    workflow_id: str | None
    workflow_name: str | None = None
    workflow_step_index: int | None = None
    spark_app_id: str | None
    status: str
    trigger_source: str
    start_time: str | None
    end_time: str | None
    duration: int | None
    error_message: str | None
    retry_count: int
    webui_url: str | None
    created_at: str

    class Config:
        from_attributes = True


class ExecutionListResponse(BaseModel):
    """Execution list response."""

    items: list[ExecutionResponse]
    total: int
    page: int
    page_size: int


class WorkflowExecutionDetail(BaseModel):
    """Workflow execution detail with step executions."""

    workflow_execution: ExecutionResponse
    step_executions: list[ExecutionResponse]


async def _get_task_name(session: AsyncSession, task_id: str) -> str | None:
    """Get task name by ID."""
    if not task_id:
        return None
    result = await session.execute(
        select(BaseTask.name).where(BaseTask.id == task_id)
    )
    return result.scalar_one_or_none()


async def _get_workflow_name(session: AsyncSession, workflow_id: str) -> str | None:
    """Get workflow name by ID."""
    if not workflow_id:
        return None
    result = await session.execute(
        select(Workflow.name).where(Workflow.id == workflow_id)
    )
    return result.scalar_one_or_none()


async def execution_to_response(execution: ExecutionRecord, session: AsyncSession) -> ExecutionResponse:
    """Convert ExecutionRecord model to response with names."""
    task_name = await _get_task_name(session, execution.task_id) if execution.task_id else None
    workflow_name = await _get_workflow_name(session, execution.workflow_id) if execution.workflow_id else None

    return ExecutionResponse(
        id=execution.id,
        task_id=execution.task_id,
        task_name=task_name,
        task_type=execution.task_type,
        workflow_id=execution.workflow_id,
        workflow_name=workflow_name,
        workflow_step_index=execution.workflow_step_index,
        spark_app_id=execution.spark_app_id,
        status=execution.status,
        trigger_source=execution.trigger_source,
        start_time=execution.start_time.isoformat() if execution.start_time else None,
        end_time=execution.end_time.isoformat() if execution.end_time else None,
        duration=execution.duration,
        error_message=execution.error_message,
        retry_count=execution.retry_count,
        webui_url=execution.webui_url,
        created_at=execution.created_at.isoformat() if execution.created_at else "",
    )


@router.get("", response_model=ExecutionListResponse)
async def list_executions(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    task_id: str | None = Query(default=None),
    workflow_id: str | None = Query(default=None),
    status: str | None = Query(default=None),
    session: AsyncSession = Depends(get_async_session),
):
    """List all executions with pagination."""
    service = ExecutionService(session)
    executions, total = await service.list_executions(
        page=page,
        page_size=page_size,
        task_id=task_id,
        workflow_id=workflow_id,
        status=status,
    )

    items = []
    for e in executions:
        items.append(await execution_to_response(e, session))

    return ExecutionListResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/{execution_id}", response_model=ExecutionResponse)
async def get_execution(
    execution_id: str,
    session: AsyncSession = Depends(get_async_session),
):
    """Get an execution by ID."""
    service = ExecutionService(session)
    execution = await service.get_execution(execution_id)

    if not execution:
        raise HTTPException(status_code=404, detail="Execution not found")

    # Sync status from Kubernetes
    execution = await service.sync_execution_status(execution)

    return await execution_to_response(execution, session)


@router.get("/{execution_id}/workflow-steps", response_model=WorkflowExecutionDetail)
async def get_workflow_execution_steps(
    execution_id: str,
    session: AsyncSession = Depends(get_async_session),
):
    """Get workflow execution with all step executions for Gantt chart."""
    from src.lib.logging import get_logger
    logger = get_logger(__name__)

    service = ExecutionService(session)
    main_execution = await service.get_execution(execution_id)

    if not main_execution:
        raise HTTPException(status_code=404, detail="Execution not found")

    logger.info(f"Main execution: id={main_execution.id}, workflow_id={main_execution.workflow_id}, task_id={main_execution.task_id}")

    if not main_execution.workflow_id:
        raise HTTPException(status_code=400, detail="This execution is not a workflow execution")

    # Get all step executions for this workflow
    # Step executions have: workflow_id, task_id, and workflow_step_index
    # Main workflow execution has: workflow_id but no task_id
    from sqlalchemy import select

    # Debug: check all executions with this workflow_id
    debug_result = await session.execute(
        select(ExecutionRecord).where(ExecutionRecord.workflow_id == main_execution.workflow_id)
    )
    all_workflow_executions = list(debug_result.scalars().all())
    logger.info(f"All executions with workflow_id={main_execution.workflow_id}: {len(all_workflow_executions)}")
    for e in all_workflow_executions:
        logger.info(f"  - id={e.id}, task_id={e.task_id}, workflow_step_index={e.workflow_step_index}, status={e.status}")

    # Get only step executions (have task_id)
    result = await session.execute(
        select(ExecutionRecord)
        .where(ExecutionRecord.workflow_id == main_execution.workflow_id)
        .where(ExecutionRecord.task_id.isnot(None))  # Only step executions (have task_id)
        .order_by(ExecutionRecord.workflow_step_index)
    )
    step_executions = list(result.scalars().all())
    logger.info(f"Step executions found: {len(step_executions)}")

    return WorkflowExecutionDetail(
        workflow_execution=await execution_to_response(main_execution, session),
        step_executions=[await execution_to_response(e, session) for e in step_executions],
    )


@router.post("/{execution_id}/terminate", response_model=ExecutionResponse)
async def terminate_execution(
    execution_id: str,
    session: AsyncSession = Depends(get_async_session),
):
    """Terminate a running execution."""
    service = ExecutionService(session)
    execution = await service.get_execution(execution_id)

    if not execution:
        raise HTTPException(status_code=404, detail="Execution not found")

    if execution.is_terminal():
        raise HTTPException(status_code=400, detail="Execution already terminated")

    execution = await service.terminate_execution(execution)
    return await execution_to_response(execution, session)