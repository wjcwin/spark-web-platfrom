"""Shell task service for managing shell command tasks."""

from datetime import datetime
from typing import Any

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.shell_task import ShellTask
from src.models.base_task import BaseTask
from src.lib.logging import get_logger

logger = get_logger(__name__)


class ShellTaskService:
    """Service for managing shell command tasks."""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def create_task(
        self,
        name: str,
        command: str,
        description: str | None = None,
        working_directory: str | None = None,
        timeout: int = 300,
        retry_count: int = 0,
        retry_interval: int = 60,
        alert_channels: list[str] | None = None,
    ) -> ShellTask:
        """Create a new shell task."""
        task = ShellTask(
            name=name,
            description=description,
            task_type=BaseTask.TYPE_SHELL,
            command=command,
            working_directory=working_directory,
            timeout=timeout,
            retry_count=retry_count,
            retry_interval=retry_interval,
            alert_channels=alert_channels or [],
        )
        self.session.add(task)
        await self.session.commit()
        await self.session.refresh(task)
        logger.info(f"Created shell task: {task.id}")
        return task

    async def get_task(self, task_id: str) -> ShellTask | None:
        """Get a shell task by ID."""
        result = await self.session.execute(
            select(ShellTask).where(ShellTask.id == task_id)
        )
        return result.scalar_one_or_none()

    async def get_task_by_name(self, name: str) -> ShellTask | None:
        """Get a shell task by name."""
        result = await self.session.execute(
            select(ShellTask).where(ShellTask.name == name)
        )
        return result.scalar_one_or_none()

    async def list_tasks(
        self,
        page: int = 1,
        page_size: int = 20,
        search: str | None = None,
    ) -> tuple[list[ShellTask], int]:
        """List shell tasks with pagination."""
        query = select(ShellTask)

        if search:
            query = query.where(ShellTask.name.ilike(f"%{search}%"))

        # Count total
        count_query = select(func.count()).select_from(query.subquery())
        total_result = await self.session.execute(count_query)
        total = total_result.scalar()

        # Get paginated results
        query = query.order_by(ShellTask.created_at.desc())
        query = query.offset((page - 1) * page_size).limit(page_size)

        result = await self.session.execute(query)
        tasks = list(result.scalars().all())

        return tasks, total

    async def update_task(
        self,
        task_id: str,
        **updates: Any,
    ) -> ShellTask | None:
        """Update a shell task."""
        task = await self.get_task(task_id)
        if not task:
            return None

        for key, value in updates.items():
            if hasattr(task, key) and value is not None:
                setattr(task, key, value)

        task.updated_at = datetime.utcnow()
        await self.session.commit()
        await self.session.refresh(task)
        logger.info(f"Updated shell task: {task_id}")
        return task

    async def delete_task(self, task_id: str) -> bool:
        """Delete a shell task."""
        task = await self.get_task(task_id)
        if not task:
            return False

        await self.session.delete(task)
        await self.session.commit()
        logger.info(f"Deleted shell task: {task_id}")
        return True