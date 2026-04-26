"""Task service for managing Spark tasks."""

from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload, with_polymorphic

from src.models.base_task import BaseTask
from src.models.spark_task import SparkTask
from src.models.shell_task import ShellTask
from src.lib.logging import get_logger

logger = get_logger(__name__)

# Create polymorphic query base that loads all subclass data in one query
BaseTaskPoly = with_polymorphic(BaseTask, [SparkTask, ShellTask])


class TaskService:
    """Service for managing Spark tasks."""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def create_task(
        self,
        name: str,
        image: str,
        description: str | None = None,
        main_class: str | None = None,
        main_application_file: str | None = None,
        arguments: list[str] | None = None,
        spark_config: dict[str, Any] | None = None,
        driver_config: dict[str, Any] | None = None,
        executor_config: dict[str, Any] | None = None,
        retry_count: int = 0,
        retry_interval: int = 60,
        alert_channels: list[str] | None = None,
    ) -> SparkTask:
        """Create a new Spark task."""
        task = SparkTask(
            name=name,
            description=description,
            image=image,
            main_class=main_class,
            main_application_file=main_application_file,
            arguments=arguments or [],
            spark_config=spark_config or {},
            driver_config=driver_config or {},
            executor_config=executor_config or {},
            retry_count=retry_count,
            retry_interval=retry_interval,
            alert_channels=alert_channels or [],
        )
        self.session.add(task)
        await self.session.commit()
        await self.session.refresh(task)
        logger.info(f"Created task: {task.id}")
        return task

    async def get_task(self, task_id: str) -> SparkTask | None:
        """Get a task by ID."""
        result = await self.session.execute(
            select(SparkTask).where(SparkTask.id == task_id)
        )
        return result.scalar_one_or_none()

    async def get_task_by_name(self, name: str) -> SparkTask | None:
        """Get a task by name."""
        result = await self.session.execute(
            select(SparkTask).where(SparkTask.name == name)
        )
        return result.scalar_one_or_none()

    async def list_tasks(
        self,
        page: int = 1,
        page_size: int = 20,
        search: str | None = None,
    ) -> tuple[list[SparkTask], int]:
        """List tasks with pagination."""
        query = select(SparkTask)

        if search:
            query = query.where(SparkTask.name.ilike(f"%{search}%"))

        # Count total
        count_query = select(func.count()).select_from(query.subquery())
        total_result = await self.session.execute(count_query)
        total = total_result.scalar()

        # Get paginated results
        query = query.order_by(SparkTask.created_at.desc())
        query = query.offset((page - 1) * page_size).limit(page_size)

        result = await self.session.execute(query)
        tasks = list(result.scalars().all())

        return tasks, total

    async def update_task(
        self,
        task_id: str,
        **updates: Any,
    ) -> SparkTask | None:
        """Update a task."""
        task = await self.get_task(task_id)
        if not task:
            return None

        for key, value in updates.items():
            if hasattr(task, key) and value is not None:
                setattr(task, key, value)

        task.updated_at = datetime.utcnow()
        await self.session.commit()
        await self.session.refresh(task)
        logger.info(f"Updated task: {task_id}")
        return task

    async def delete_task(self, task_id: str) -> bool:
        """Delete a task."""
        task = await self.get_task(task_id)
        if not task:
            return False

        await self.session.delete(task)
        await self.session.commit()
        logger.info(f"Deleted task: {task_id}")
        return True

    async def list_all_tasks(
        self,
        page: int = 1,
        page_size: int = 20,
        search: str | None = None,
        task_type: str | None = None,
    ) -> tuple[list[BaseTask], int]:
        """List all tasks with pagination, optionally filtered by type.

        Uses with_polymorphic to eagerly load subclass data in a single query.
        """
        # Use polymorphic query to load all subclass tables
        query = select(BaseTaskPoly)

        if search:
            query = query.where(BaseTaskPoly.name.ilike(f"%{search}%"))

        if task_type:
            query = query.where(BaseTaskPoly.task_type == task_type)

        # Count total
        count_query = select(func.count()).select_from(query.subquery())
        total_result = await self.session.execute(count_query)
        total = total_result.scalar()

        # Get paginated results
        query = query.order_by(BaseTaskPoly.created_at.desc())
        query = query.offset((page - 1) * page_size).limit(page_size)

        result = await self.session.execute(query)
        tasks = list(result.scalars().all())

        return tasks, total

    async def get_task_by_id(self, task_id: str) -> BaseTask | None:
        """Get any task by ID (returns polymorphic result with eager loading)."""
        result = await self.session.execute(
            select(BaseTaskPoly).where(BaseTaskPoly.id == task_id)
        )
        return result.scalar_one_or_none()