"""Scheduler service for managing scheduled tasks."""

from datetime import datetime
from typing import Any
from uuid import UUID

from croniter import croniter
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.schedule_plan import SchedulePlan
from src.models.spark_task import SparkTask
from src.models.workflow import Workflow
from src.lib.scheduler import get_scheduler
from src.lib.logging import get_logger

logger = get_logger(__name__)


class SchedulerService:
    """Service for managing scheduled executions."""

    def __init__(self, session: AsyncSession):
        self.session = session
        self.scheduler = get_scheduler()

    def validate_cron_expression(self, cron_expr: str) -> tuple[bool, str]:
        """Validate a cron expression.

        Returns:
            Tuple of (is_valid, error_message)
        """
        try:
            croniter(cron_expr)
            return True, ""
        except ValueError as e:
            return False, str(e)

    def calculate_next_run_time(self, cron_expr: str) -> datetime:
        """Calculate next run time from cron expression."""
        cron = croniter(cron_expr, datetime.utcnow())
        return cron.get_next(datetime)

    async def create_schedule(
        self,
        target_id: str,
        target_type: str,
        cron_expression: str,
    ) -> SchedulePlan:
        """Create a new schedule."""
        # Validate cron expression
        is_valid, error = self.validate_cron_expression(cron_expression)
        if not is_valid:
            raise ValueError(f"Invalid cron expression: {error}")

        # Validate target exists
        if target_type == SchedulePlan.TARGET_TASK:
            task = await self.session.get(SparkTask, target_id)
            if not task:
                raise ValueError(f"Task not found: {target_id}")
        elif target_type == SchedulePlan.TARGET_WORKFLOW:
            workflow = await self.session.get(Workflow, target_id)
            if not workflow:
                raise ValueError(f"Workflow not found: {target_id}")
        else:
            raise ValueError(f"Invalid target type: {target_type}")

        schedule = SchedulePlan(
            target_id=target_id,
            target_type=target_type,
            cron_expression=cron_expression,
            next_run_time=self.calculate_next_run_time(cron_expression),
            status=SchedulePlan.STATUS_ACTIVE,
        )
        self.session.add(schedule)
        await self.session.commit()
        await self.session.refresh(schedule)

        # Add to APScheduler
        self._add_scheduler_job(schedule)

        logger.info(f"Created schedule: {schedule.id}")
        return schedule

    async def get_schedule(self, schedule_id: str) -> SchedulePlan | None:
        """Get a schedule by ID."""
        result = await self.session.execute(
            select(SchedulePlan).where(SchedulePlan.id == schedule_id)
        )
        return result.scalar_one_or_none()

    async def list_schedules(self) -> list[SchedulePlan]:
        """List all schedules."""
        result = await self.session.execute(
            select(SchedulePlan).order_by(SchedulePlan.created_at.desc())
        )
        return list(result.scalars().all())

    async def update_schedule(
        self,
        schedule_id: str,
        cron_expression: str | None = None,
    ) -> SchedulePlan | None:
        """Update a schedule."""
        schedule = await self.get_schedule(schedule_id)
        if not schedule:
            return None

        if cron_expression:
            is_valid, error = self.validate_cron_expression(cron_expression)
            if not is_valid:
                raise ValueError(f"Invalid cron expression: {error}")

            schedule.cron_expression = cron_expression
            schedule.next_run_time = self.calculate_next_run_time(cron_expression)

            # Update APScheduler job
            self._remove_scheduler_job(schedule)
            self._add_scheduler_job(schedule)

        schedule.updated_at = datetime.utcnow()
        await self.session.commit()
        await self.session.refresh(schedule)
        return schedule

    async def pause_schedule(self, schedule_id: str) -> SchedulePlan | None:
        """Pause a schedule."""
        schedule = await self.get_schedule(schedule_id)
        if not schedule:
            return None

        schedule.status = SchedulePlan.STATUS_PAUSED
        self._remove_scheduler_job(schedule)
        await self.session.commit()
        await self.session.refresh(schedule)
        return schedule

    async def resume_schedule(self, schedule_id: str) -> SchedulePlan | None:
        """Resume a paused schedule."""
        schedule = await self.get_schedule(schedule_id)
        if not schedule:
            return None

        schedule.status = SchedulePlan.STATUS_ACTIVE
        schedule.next_run_time = self.calculate_next_run_time(schedule.cron_expression)
        self._add_scheduler_job(schedule)
        await self.session.commit()
        await self.session.refresh(schedule)
        return schedule

    async def delete_schedule(self, schedule_id: str) -> bool:
        """Delete a schedule."""
        schedule = await self.get_schedule(schedule_id)
        if not schedule:
            return False

        self._remove_scheduler_job(schedule)
        await self.session.delete(schedule)
        await self.session.commit()
        return True

    def _add_scheduler_job(self, schedule: SchedulePlan) -> None:
        """Add job to APScheduler."""
        try:
            if not self.scheduler.running:
                return
        except AttributeError:
            # Scheduler might not have running property if not started
            return

        # Parse cron expression
        cron_parts = schedule.cron_expression.split()
        if len(cron_parts) != 5:
            logger.error(f"Invalid cron expression: {schedule.cron_expression}")
            return

        minute, hour, day, month, day_of_week = cron_parts

        self.scheduler.add_job(
            func=self._execute_scheduled_task,
            trigger="cron",
            id=schedule.id,
            args=[schedule.target_id, schedule.target_type],
            minute=minute,
            hour=hour,
            day=day,
            month=month,
            day_of_week=day_of_week,
            replace_existing=True,
        )

    def _remove_scheduler_job(self, schedule: SchedulePlan) -> None:
        """Remove job from APScheduler."""
        try:
            if not self.scheduler.running:
                return
        except AttributeError:
            # Scheduler might not have running property if not started
            return

        try:
            self.scheduler.remove_job(schedule.id)
        except Exception:
            pass

    async def _execute_scheduled_task(self, target_id: str, target_type: str) -> None:
        """Execute a scheduled task or workflow."""
        logger.info(f"Executing scheduled {target_type}: {target_id}")

        # This would be implemented to trigger the actual execution
        # For now, it's a placeholder
        pass