"""Execution record API endpoints."""

from typing import Any
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from src.lib.database import get_async_session
from src.services.execution_service import ExecutionService
from src.models.execution_record import ExecutionRecord

router = APIRouter()


class ExecutionResponse(BaseModel):
    """Execution response."""

    id: str
    task_id: str | None
    workflow_id: str | None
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


def execution_to_response(execution: ExecutionRecord) -> ExecutionResponse:
    """Convert ExecutionRecord model to response."""
    return ExecutionResponse(
        id=execution.id,
        task_id=execution.task_id,
        workflow_id=execution.workflow_id,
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

    return ExecutionListResponse(
        items=[execution_to_response(e) for e in executions],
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

    return execution_to_response(execution)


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
    return execution_to_response(execution)