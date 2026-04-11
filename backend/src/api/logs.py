"""Log API endpoints."""

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from src.lib.database import get_async_session
from src.services.execution_service import ExecutionService
from src.services.log_service import LogService

router = APIRouter()


class LogResponse(BaseModel):
    """Log response."""

    logs: str


@router.get("/executions/{execution_id}/logs", response_model=LogResponse)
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

    if not execution.spark_app_id:
        raise HTTPException(status_code=400, detail="Execution not yet submitted")

    # Get logs from Kubernetes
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