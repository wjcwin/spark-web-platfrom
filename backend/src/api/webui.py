"""WebUI API endpoints."""

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from src.lib.database import get_async_session
from src.services.execution_service import ExecutionService
from src.services.webui_service import WebUIService

router = APIRouter()


class WebUIResponse(BaseModel):
    """WebUI URL response."""

    webui_url: str | None
    history_url: str | None


@router.get("/executions/{execution_id}/webui", response_model=WebUIResponse)
async def get_webui(
    execution_id: str,
    session: AsyncSession = Depends(get_async_session),
):
    """Get WebUI access URL for an execution."""
    execution_service = ExecutionService(session)
    execution = await execution_service.get_execution(execution_id)

    if not execution:
        raise HTTPException(status_code=404, detail="Execution not found")

    if not execution.spark_app_id:
        raise HTTPException(status_code=400, detail="Execution not yet submitted")

    webui_service = WebUIService()
    urls = await webui_service.get_webui_url(execution.spark_app_id)

    return WebUIResponse(**urls)