"""AI analysis API endpoints."""

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from src.lib.database import get_async_session
from src.services.ai_analysis_service import AIAnalysisService
from src.models.ai_analysis_report import AIAnalysisReport

router = APIRouter()


class AIAnalysisResponse(BaseModel):
    """AI analysis response."""

    id: str
    execution_id: str | None
    task_id: str | None
    workflow_id: str | None
    analysis_type: str
    content: str
    tokens_used: int | None
    created_at: str

    class Config:
        from_attributes = True


def report_to_response(report: AIAnalysisReport) -> AIAnalysisResponse:
    return AIAnalysisResponse(
        id=report.id,
        execution_id=report.execution_id,
        task_id=report.task_id,
        workflow_id=report.workflow_id,
        analysis_type=report.analysis_type,
        content=report.content,
        tokens_used=report.tokens_used,
        created_at=report.created_at.isoformat() if report.created_at else "",
    )


@router.post("/analyze/execution/{execution_id}", response_model=AIAnalysisResponse, status_code=202)
async def analyze_execution(
    execution_id: str,
    session: AsyncSession = Depends(get_async_session),
):
    """Analyze a single execution."""
    service = AIAnalysisService(session)

    try:
        report = await service.analyze_execution(execution_id)
        if not report:
            raise HTTPException(status_code=400, detail="Failed to analyze execution")
        return report_to_response(report)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.post("/analyze/task/{task_id}/trend", response_model=AIAnalysisResponse, status_code=202)
async def analyze_task_trend(
    task_id: str,
    days: int = 30,
    session: AsyncSession = Depends(get_async_session),
):
    """Analyze execution trend for a task."""
    service = AIAnalysisService(session)

    try:
        report = await service.analyze_task_trend(task_id, days)
        if not report:
            raise HTTPException(status_code=400, detail="Failed to analyze task trend")
        return report_to_response(report)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/reports/{report_id}", response_model=AIAnalysisResponse)
async def get_report(
    report_id: str,
    session: AsyncSession = Depends(get_async_session),
):
    """Get an AI analysis report."""
    service = AIAnalysisService(session)
    report = await service.get_report(report_id)

    if not report:
        raise HTTPException(status_code=404, detail="Report not found")

    return report_to_response(report)