"""Log service for collecting and managing execution logs."""

from src.integrations.spark_operator import SparkOperatorClient
from src.lib.logging import get_logger

logger = get_logger(__name__)


class LogService:
    """Service for managing execution logs."""

    def __init__(self, spark_client: SparkOperatorClient | None = None):
        self.spark_client = spark_client or SparkOperatorClient()

    async def collect_logs(
        self,
        spark_app_id: str,
        driver_pod_name: str | None = None,
        tail_lines: int = 10000,
    ) -> str:
        """Collect logs from Spark application.

        Args:
            spark_app_id: SparkApplication name
            driver_pod_name: Driver pod name (optional, will be derived if not provided)
            tail_lines: Number of lines to collect

        Returns:
            Collected logs as string
        """
        try:
            # If driver pod name not provided, derive it from app name
            if not driver_pod_name:
                driver_pod_name = f"{spark_app_id}-driver"

            logs = await self.spark_client.get_pod_logs(
                pod_name=driver_pod_name,
                tail_lines=tail_lines,
            )
            return logs

        except Exception as e:
            logger.error(f"Failed to collect logs for {spark_app_id}: {e}")
            return f"Error collecting logs: {str(e)}"

    async def get_log_summary(self, logs: str, max_lines: int = 100) -> str:
        """Get a summary of logs (first and last N lines)."""
        if not logs:
            return ""

        lines = logs.split("\n")
        if len(lines) <= max_lines * 2:
            return logs

        first_lines = "\n".join(lines[:max_lines])
        last_lines = "\n".join(lines[-max_lines:])
        return f"{first_lines}\n\n... (truncated) ...\n\n{last_lines}"