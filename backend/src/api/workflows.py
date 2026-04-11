"""Workflow management API endpoints."""

from typing import Any
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from src.lib.database import get_async_session
from src.services.workflow_service import WorkflowService
from src.services.workflow_engine import WorkflowEngine
from src.models.workflow import Workflow

router = APIRouter()


class WorkflowCreate(BaseModel):
    """Workflow creation request."""

    name: str
    description: str | None = None
    tasks: dict[str, Any]
    failure_policy: str = "stop"


class WorkflowUpdate(BaseModel):
    """Workflow update request."""

    name: str | None = None
    description: str | None = None
    tasks: dict[str, Any] | None = None
    failure_policy: str | None = None


class WorkflowResponse(BaseModel):
    """Workflow response."""

    id: str
    name: str
    description: str | None
    tasks: dict[str, Any]
    failure_policy: str
    created_at: str
    updated_at: str

    class Config:
        from_attributes = True


class ExecutionResponse(BaseModel):
    """Execution response."""

    id: str
    workflow_id: str | None
    status: str
    trigger_source: str
    start_time: str | None
    end_time: str | None
    error_message: str | None
    created_at: str


def workflow_to_response(workflow: Workflow) -> WorkflowResponse:
    return WorkflowResponse(
        id=workflow.id,
        name=workflow.name,
        description=workflow.description,
        tasks=workflow.tasks,
        failure_policy=workflow.failure_policy,
        created_at=workflow.created_at.isoformat() if workflow.created_at else "",
        updated_at=workflow.updated_at.isoformat() if workflow.updated_at else "",
    )


@router.get("", response_model=list[WorkflowResponse])
async def list_workflows(
    session: AsyncSession = Depends(get_async_session),
):
    """List all workflows."""
    service = WorkflowService(session)
    workflows = await service.list_workflows()
    return [workflow_to_response(w) for w in workflows]


@router.post("", response_model=WorkflowResponse, status_code=201)
async def create_workflow(
    request: WorkflowCreate,
    session: AsyncSession = Depends(get_async_session),
):
    """Create a new workflow."""
    service = WorkflowService(session)

    # Validate tasks
    is_valid, error = service.validate_workflow_tasks(request.tasks)
    if not is_valid:
        raise HTTPException(status_code=400, detail=error)

    workflow = await service.create_workflow(
        name=request.name,
        description=request.description,
        tasks=request.tasks,
        failure_policy=request.failure_policy,
    )
    return workflow_to_response(workflow)


@router.get("/{workflow_id}", response_model=WorkflowResponse)
async def get_workflow(
    workflow_id: str,
    session: AsyncSession = Depends(get_async_session),
):
    """Get workflow details."""
    service = WorkflowService(session)
    workflow = await service.get_workflow(workflow_id)

    if not workflow:
        raise HTTPException(status_code=404, detail="Workflow not found")

    return workflow_to_response(workflow)


@router.put("/{workflow_id}", response_model=WorkflowResponse)
async def update_workflow(
    workflow_id: str,
    request: WorkflowUpdate,
    session: AsyncSession = Depends(get_async_session),
):
    """Update a workflow."""
    service = WorkflowService(session)

    updates = request.model_dump(exclude_unset=True)

    # Validate tasks if provided
    if "tasks" in updates:
        is_valid, error = service.validate_workflow_tasks(updates["tasks"])
        if not is_valid:
            raise HTTPException(status_code=400, detail=error)

    workflow = await service.update_workflow(workflow_id, **updates)

    if not workflow:
        raise HTTPException(status_code=404, detail="Workflow not found")

    return workflow_to_response(workflow)


@router.delete("/{workflow_id}", status_code=204)
async def delete_workflow(
    workflow_id: str,
    session: AsyncSession = Depends(get_async_session),
):
    """Delete a workflow."""
    service = WorkflowService(session)
    deleted = await service.delete_workflow(workflow_id)

    if not deleted:
        raise HTTPException(status_code=404, detail="Workflow not found")


@router.post("/{workflow_id}/execute", response_model=ExecutionResponse, status_code=202)
async def execute_workflow(
    workflow_id: str,
    session: AsyncSession = Depends(get_async_session),
):
    """Execute a workflow."""
    workflow_service = WorkflowService(session)
    workflow = await workflow_service.get_workflow(workflow_id)

    if not workflow:
        raise HTTPException(status_code=404, detail="Workflow not found")

    engine = WorkflowEngine(session)
    execution = await engine.execute_workflow(workflow)

    return ExecutionResponse(
        id=execution.id,
        workflow_id=execution.workflow_id,
        status=execution.status,
        trigger_source=execution.trigger_source,
        start_time=execution.start_time.isoformat() if execution.start_time else None,
        end_time=execution.end_time.isoformat() if execution.end_time else None,
        error_message=execution.error_message,
        created_at=execution.created_at.isoformat() if execution.created_at else "",
    )