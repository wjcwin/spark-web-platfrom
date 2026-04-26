"""Task management API endpoints."""

from typing import Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from src.lib.database import get_async_session
from src.services.task_service import TaskService
from src.services.execution_service import ExecutionService
from src.services.shell_task_service import ShellTaskService
from src.models.spark_task import SparkTask
from src.models.shell_task import ShellTask
from src.models.base_task import BaseTask

router = APIRouter()


# Request/Response schemas
class TaskCreate(BaseModel):
    """Task creation request."""

    name: str = Field(..., min_length=2, max_length=100)
    description: str | None = None
    image: str
    main_class: str | None = None
    main_application_file: str | None = None
    arguments: list[str] | None = None
    spark_config: dict[str, Any] | None = None
    driver_config: dict[str, Any] | None = None
    executor_config: dict[str, Any] | None = None
    retry_count: int = Field(default=0, ge=0, le=10)
    retry_interval: int = Field(default=60, ge=10, le=3600)
    alert_channels: list[str] | None = None


class TaskUpdate(BaseModel):
    """Task update request."""

    name: str | None = Field(None, min_length=2, max_length=100)
    description: str | None = None
    image: str | None = None
    main_class: str | None = None
    main_application_file: str | None = None
    arguments: list[str] | None = None
    spark_config: dict[str, Any] | None = None
    driver_config: dict[str, Any] | None = None
    executor_config: dict[str, Any] | None = None
    retry_count: int | None = Field(None, ge=0, le=10)
    retry_interval: int | None = Field(None, ge=10, le=3600)
    alert_channels: list[str] | None = None


class ShellTaskCreate(BaseModel):
    """Shell task creation request."""
    name: str = Field(..., min_length=2, max_length=100)
    description: str | None = None
    command: str = Field(..., min_length=1)
    working_directory: str | None = None
    timeout: int = Field(default=300, ge=1, le=3600)
    retry_count: int = Field(default=0, ge=0, le=10)
    retry_interval: int = Field(default=60, ge=10, le=3600)
    alert_channels: list[str] | None = None


class ShellTaskUpdate(BaseModel):
    """Shell task update request."""
    name: str | None = Field(None, min_length=2, max_length=100)
    description: str | None = None
    command: str | None = Field(None, min_length=1)
    working_directory: str | None = None
    timeout: int | None = Field(None, ge=1, le=3600)
    retry_count: int | None = Field(None, ge=0, le=10)
    retry_interval: int | None = Field(None, ge=10, le=3600)
    alert_channels: list[str] | None = None


class ShellTaskResponse(BaseModel):
    """Shell task response."""
    id: str
    name: str
    description: str | None
    task_type: str
    command: str
    working_directory: str | None
    timeout: int
    retry_count: int
    retry_interval: int
    alert_channels: list[str]
    created_at: str
    updated_at: str

    class Config:
        from_attributes = True


class TaskResponse(BaseModel):
    """Task response."""

    id: str
    name: str
    description: str | None
    image: str
    main_class: str | None
    main_application_file: str | None
    arguments: list[str]
    spark_config: dict[str, Any]
    driver_config: dict[str, Any]
    executor_config: dict[str, Any]
    retry_count: int
    retry_interval: int
    alert_channels: list[str]
    created_at: str
    updated_at: str

    class Config:
        from_attributes = True


class UnifiedTaskResponse(BaseModel):
    """Unified task response that includes task_type."""
    id: str
    name: str
    description: str | None
    task_type: str
    retry_count: int
    retry_interval: int
    alert_channels: list[str]
    created_at: str
    updated_at: str

    # Spark-specific (optional)
    image: str | None = None
    main_class: str | None = None
    main_application_file: str | None = None
    arguments: list[str] | None = None
    spark_config: dict[str, Any] | None = None
    driver_config: dict[str, Any] | None = None
    executor_config: dict[str, Any] | None = None

    # Shell-specific (optional)
    command: str | None = None
    working_directory: str | None = None
    timeout: int | None = None

    class Config:
        from_attributes = True


class TaskListResponse(BaseModel):
    """Task list response."""
    items: list[UnifiedTaskResponse]
    total: int
    page: int
    page_size: int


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


def unified_task_to_response(task: BaseTask) -> UnifiedTaskResponse:
    """Convert any task model to unified response."""
    base_fields = {
        "id": task.id,
        "name": task.name,
        "description": task.description,
        "task_type": task.task_type,
        "retry_count": task.retry_count,
        "retry_interval": task.retry_interval,
        "alert_channels": task.alert_channels,
        "created_at": task.created_at.isoformat() if task.created_at else "",
        "updated_at": task.updated_at.isoformat() if task.updated_at else "",
    }

    # Add type-specific fields
    if task.task_type == "spark":
        spark_task = task
        base_fields.update({
            "image": spark_task.image,
            "main_class": spark_task.main_class,
            "main_application_file": spark_task.main_application_file,
            "arguments": spark_task.arguments,
            "spark_config": spark_task.spark_config,
            "driver_config": spark_task.driver_config,
            "executor_config": spark_task.executor_config,
        })
    elif task.task_type == "shell":
        shell_task = task
        base_fields.update({
            "command": shell_task.command,
            "working_directory": shell_task.working_directory,
            "timeout": shell_task.timeout,
        })

    return UnifiedTaskResponse(**base_fields)


def shell_task_to_response(task: ShellTask) -> ShellTaskResponse:
    """Convert ShellTask model to response."""
    return ShellTaskResponse(
        id=task.id,
        name=task.name,
        description=task.description,
        task_type=task.task_type,
        command=task.command,
        working_directory=task.working_directory,
        timeout=task.timeout,
        retry_count=task.retry_count,
        retry_interval=task.retry_interval,
        alert_channels=task.alert_channels,
        created_at=task.created_at.isoformat() if task.created_at else "",
        updated_at=task.updated_at.isoformat() if task.updated_at else "",
    )


def task_to_response(task: SparkTask) -> TaskResponse:
    """Convert SparkTask model to response."""
    return TaskResponse(
        id=task.id,
        name=task.name,
        description=task.description,
        image=task.image,
        main_class=task.main_class,
        main_application_file=task.main_application_file,
        arguments=task.arguments,
        spark_config=task.spark_config,
        driver_config=task.driver_config,
        executor_config=task.executor_config,
        retry_count=task.retry_count,
        retry_interval=task.retry_interval,
        alert_channels=task.alert_channels,
        created_at=task.created_at.isoformat() if task.created_at else "",
        updated_at=task.updated_at.isoformat() if task.updated_at else "",
    )


@router.get("", response_model=TaskListResponse)
async def list_tasks(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    search: str | None = Query(default=None),
    task_type: Literal["spark", "shell"] | None = Query(default=None, description="Filter by task type"),
    session: AsyncSession = Depends(get_async_session),
):
    """List all tasks with pagination and type filter."""
    service = TaskService(session)
    tasks, total = await service.list_all_tasks(
        page=page,
        page_size=page_size,
        search=search,
        task_type=task_type,
    )

    return TaskListResponse(
        items=[unified_task_to_response(t) for t in tasks],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.post("", response_model=TaskResponse, status_code=201)
async def create_task(
    request: TaskCreate,
    session: AsyncSession = Depends(get_async_session),
):
    """Create a new task."""
    service = TaskService(session)

    # Check if name already exists
    existing = await service.get_task_by_name(request.name)
    if existing:
        raise HTTPException(status_code=400, detail="Task name already exists")

    task = await service.create_task(
        name=request.name,
        description=request.description,
        image=request.image,
        main_class=request.main_class,
        main_application_file=request.main_application_file,
        arguments=request.arguments,
        spark_config=request.spark_config,
        driver_config=request.driver_config,
        executor_config=request.executor_config,
        retry_count=request.retry_count,
        retry_interval=request.retry_interval,
        alert_channels=request.alert_channels,
    )

    return task_to_response(task)


@router.get("/{task_id}", response_model=UnifiedTaskResponse)
async def get_task(
    task_id: str,
    session: AsyncSession = Depends(get_async_session),
):
    """Get a task by ID (polymorphic)."""
    service = TaskService(session)
    task = await service.get_task_by_id(task_id)

    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    return unified_task_to_response(task)


@router.put("/{task_id}", response_model=TaskResponse)
async def update_task(
    task_id: str,
    request: TaskUpdate,
    session: AsyncSession = Depends(get_async_session),
):
    """Update a task."""
    service = TaskService(session)

    updates = request.model_dump(exclude_unset=True)
    task = await service.update_task(task_id, **updates)

    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    return task_to_response(task)


@router.delete("/{task_id}", status_code=204)
async def delete_task(
    task_id: str,
    session: AsyncSession = Depends(get_async_session),
):
    """Delete a task."""
    service = TaskService(session)
    deleted = await service.delete_task(task_id)

    if not deleted:
        raise HTTPException(status_code=404, detail="Task not found")


@router.post("/{task_id}/execute", response_model=ExecutionResponse, status_code=202)
async def execute_task(
    task_id: str,
    session: AsyncSession = Depends(get_async_session),
):
    """Execute a task."""
    task_service = TaskService(session)
    task = await task_service.get_task_by_id(task_id)

    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    execution_service = ExecutionService(session)
    execution = await execution_service.execute_task(task)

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


# Shell task endpoints
@router.post("/shell", response_model=ShellTaskResponse, status_code=201)
async def create_shell_task(
    request: ShellTaskCreate,
    session: AsyncSession = Depends(get_async_session),
):
    """Create a new shell task."""
    service = ShellTaskService(session)

    existing = await service.get_task_by_name(request.name)
    if existing:
        raise HTTPException(status_code=400, detail="Task name already exists")

    task = await service.create_task(
        name=request.name,
        description=request.description,
        command=request.command,
        working_directory=request.working_directory,
        timeout=request.timeout,
        retry_count=request.retry_count,
        retry_interval=request.retry_interval,
        alert_channels=request.alert_channels,
    )

    return shell_task_to_response(task)


@router.get("/shell/{task_id}", response_model=ShellTaskResponse)
async def get_shell_task(
    task_id: str,
    session: AsyncSession = Depends(get_async_session),
):
    """Get a shell task by ID."""
    service = ShellTaskService(session)
    task = await service.get_task(task_id)

    if not task:
        raise HTTPException(status_code=404, detail="Shell task not found")

    return shell_task_to_response(task)


@router.put("/shell/{task_id}", response_model=ShellTaskResponse)
async def update_shell_task(
    task_id: str,
    request: ShellTaskUpdate,
    session: AsyncSession = Depends(get_async_session),
):
    """Update a shell task."""
    service = ShellTaskService(session)

    updates = request.model_dump(exclude_unset=True)
    task = await service.update_task(task_id, **updates)

    if not task:
        raise HTTPException(status_code=404, detail="Shell task not found")

    return shell_task_to_response(task)


@router.delete("/shell/{task_id}", status_code=204)
async def delete_shell_task(
    task_id: str,
    session: AsyncSession = Depends(get_async_session),
):
    """Delete a shell task."""
    service = ShellTaskService(session)
    deleted = await service.delete_task(task_id)

    if not deleted:
        raise HTTPException(status_code=404, detail="Shell task not found")