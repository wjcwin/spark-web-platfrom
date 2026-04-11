"""AI analysis service for analyzing execution logs."""

from datetime import datetime, timedelta
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.ai_analysis_report import AIAnalysisReport
from src.models.execution_record import ExecutionRecord
from src.models.spark_task import SparkTask
from src.integrations.openai_client import OpenAIClient
from src.lib.logging import get_logger

logger = get_logger(__name__)


class AIAnalysisService:
    """Service for AI-powered analysis of Spark executions."""

    def __init__(
        self,
        session: AsyncSession,
        openai_client: OpenAIClient | None = None,
    ):
        self.session = session
        self.openai_client = openai_client or OpenAIClient()

    async def analyze_execution(self, execution_id: str) -> AIAnalysisReport | None:
        """Analyze a single execution."""
        execution = await self.session.get(ExecutionRecord, execution_id)
        if not execution:
            raise ValueError(f"Execution not found: {execution_id}")

        # Get logs
        logs = execution.logs or ""
        if not logs:
            logger.warning(f"No logs available for execution {execution_id}")
            return None

        # Build prompt
        prompt = f"""Analyze the following Spark task execution logs and provide:

1. **Execution Diagnosis**: What happened during execution
2. **Potential Issues**: Any problems or warnings detected
3. **Recommendations**: Suggestions for improvement

Execution Details:
- Status: {execution.status}
- Duration: {execution.duration}s
- Error: {execution.error_message or 'None'}

Logs:
```
{logs[:8000]}  # Truncate to avoid token limits
```
"""

        # Call OpenAI
        content = await self.openai_client.analyze_logs(prompt)
        if not content:
            return None

        # Save report
        report = AIAnalysisReport(
            execution_id=execution_id,
            analysis_type=AIAnalysisReport.TYPE_SINGLE,
            content=content,
        )
        self.session.add(report)
        await self.session.commit()
        await self.session.refresh(report)

        logger.info(f"Created AI analysis report for execution {execution_id}")
        return report

    async def analyze_task_trend(
        self,
        task_id: str,
        days: int = 30,
    ) -> AIAnalysisReport | None:
        """Analyze execution trend for a task."""
        task = await self.session.get(SparkTask, task_id)
        if not task:
            raise ValueError(f"Task not found: {task_id}")

        # Get recent executions
        since = datetime.utcnow() - timedelta(days=days)
        result = await self.session.execute(
            select(ExecutionRecord)
            .where(ExecutionRecord.task_id == task_id)
            .where(ExecutionRecord.created_at >= since)
            .order_by(ExecutionRecord.created_at.desc())
            .limit(50)
        )
        executions = list(result.scalars().all())

        if not executions:
            logger.warning(f"No executions found for task {task_id}")
            return None

        # Build summary
        total = len(executions)
        completed = sum(1 for e in executions if e.status == ExecutionRecord.STATUS_COMPLETED)
        failed = sum(1 for e in executions if e.status == ExecutionRecord.STATUS_FAILED)
        avg_duration = sum(e.duration or 0 for e in executions) / total if total > 0 else 0

        summary = f"""Task: {task.name}
Analysis Period: Last {days} days

Summary Statistics:
- Total Executions: {total}
- Successful: {completed} ({completed/total*100:.1f}%)
- Failed: {failed} ({failed/total*100:.1f}%)
- Average Duration: {avg_duration:.1f}s

Recent Failures:
"""

        for e in executions[:5]:
            if e.status == ExecutionRecord.STATUS_FAILED:
                summary += f"- {e.created_at}: {e.error_message or 'Unknown error'}\n"

        # Call OpenAI
        content = await self.openai_client.analyze_trend(summary)
        if not content:
            return None

        # Save report
        report = AIAnalysisReport(
            task_id=task_id,
            analysis_type=AIAnalysisReport.TYPE_TREND,
            content=content,
        )
        self.session.add(report)
        await self.session.commit()
        await self.session.refresh(report)

        logger.info(f"Created AI trend analysis for task {task_id}")
        return report

    async def get_report(self, report_id: str) -> AIAnalysisReport | None:
        """Get an AI analysis report."""
        return await self.session.get(AIAnalysisReport, report_id)