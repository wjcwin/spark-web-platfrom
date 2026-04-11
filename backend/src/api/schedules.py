"""Schedule plan API endpoints."""

from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from src.lib.database import get_async_session
from src.lib.logging import get_logger
from src.models.schedule_plan import SchedulePlan

logger = get_logger(__name__)

router = APIRouter()


class ScheduleCreate(BaseModel):
    """Schedule creation request."""

    target_id: str
    target_type: str
    cron_expression: str


class ScheduleUpdate(BaseModel):
    """Schedule update request."""

    cron_expression: str | None = None


class ScheduleResponse(BaseModel):
    """Schedule response."""

    id: str
    target_id: str
    target_type: str
    cron_expression: str
    next_run_time: str | None
    status: str
    last_run_time: str | None
    created_at: str

    class Config:
        from_attributes = True


def schedule_to_response(schedule: SchedulePlan) -> ScheduleResponse:
    """Convert schedule model to response."""
    return ScheduleResponse(
        id=schedule.id,
        target_id=schedule.target_id,
        target_type=schedule.target_type,
        cron_expression=schedule.cron_expression,
        next_run_time=schedule.next_run_time.isoformat() if schedule.next_run_time else None,
        status=schedule.status,
        last_run_time=schedule.last_run_time.isoformat() if schedule.last_run_time else None,
        created_at=schedule.created_at.isoformat() if schedule.created_at else "",
    )


@router.get("/test")
async def test_endpoint():
    """Test endpoint."""
    return {"status": "ok"}


@router.get("")
async def list_schedules(
    session: AsyncSession = Depends(get_async_session),
):
    """List all schedules."""
    from src.services.scheduler_service import SchedulerService
    try:
        logger.info("list_schedules endpoint called")
        service = SchedulerService(session)
        logger.info("SchedulerService created")
        schedules = await service.list_schedules()
        logger.info(f"Found {len(schedules)} schedules")
        return [schedule_to_response(s) for s in schedules]
    except Exception as e:
        logger.error(f"Error in list_schedules: {type(e).__name__}: {str(e)}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"{type(e).__name__}: {str(e)}")


@router.post("", response_model=ScheduleResponse, status_code=201)
async def create_schedule(
    request: ScheduleCreate,
    session: AsyncSession = Depends(get_async_session),
):
    """Create a new schedule."""
    from src.services.scheduler_service import SchedulerService
    service = SchedulerService(session)

    try:
        schedule = await service.create_schedule(
            target_id=request.target_id,
            target_type=request.target_type,
            cron_expression=request.cron_expression,
        )
        return schedule_to_response(schedule)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/{schedule_id}", response_model=ScheduleResponse)
async def get_schedule(
    schedule_id: str,
    session: AsyncSession = Depends(get_async_session),
):
    """Get schedule details."""
    from src.services.scheduler_service import SchedulerService
    service = SchedulerService(session)
    schedule = await service.get_schedule(schedule_id)

    if not schedule:
        raise HTTPException(status_code=404, detail="Schedule not found")

    return schedule_to_response(schedule)


@router.put("/{schedule_id}", response_model=ScheduleResponse)
async def update_schedule(
    schedule_id: str,
    request: ScheduleUpdate,
    session: AsyncSession = Depends(get_async_session),
):
    """Update a schedule."""
    from src.services.scheduler_service import SchedulerService
    service = SchedulerService(session)

    try:
        schedule = await service.update_schedule(
            schedule_id,
            cron_expression=request.cron_expression,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    if not schedule:
        raise HTTPException(status_code=404, detail="Schedule not found")

    return schedule_to_response(schedule)


@router.delete("/{schedule_id}", status_code=204)
async def delete_schedule(
    schedule_id: str,
    session: AsyncSession = Depends(get_async_session),
):
    """Delete a schedule."""
    from src.services.scheduler_service import SchedulerService
    service = SchedulerService(session)
    deleted = await service.delete_schedule(schedule_id)

    if not deleted:
        raise HTTPException(status_code=404, detail="Schedule not found")


@router.post("/{schedule_id}/pause", response_model=ScheduleResponse)
async def pause_schedule(
    schedule_id: str,
    session: AsyncSession = Depends(get_async_session),
):
    """Pause a schedule."""
    from src.services.scheduler_service import SchedulerService
    service = SchedulerService(session)
    schedule = await service.pause_schedule(schedule_id)

    if not schedule:
        raise HTTPException(status_code=404, detail="Schedule not found")

    return schedule_to_response(schedule)


@router.post("/{schedule_id}/resume", response_model=ScheduleResponse)
async def resume_schedule(
    schedule_id: str,
    session: AsyncSession = Depends(get_async_session),
):
    """Resume a paused schedule."""
    from src.services.scheduler_service import SchedulerService
    service = SchedulerService(session)
    schedule = await service.resume_schedule(schedule_id)

    if not schedule:
        raise HTTPException(status_code=404, detail="Schedule not found")

    return schedule_to_response(schedule)