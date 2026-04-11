"""WebUI service for getting Spark WebUI URLs."""

from src.integrations.spark_operator import SparkOperatorClient
from src.lib.config import settings
from src.lib.logging import get_logger

logger = get_logger(__name__)


class WebUIService:
    """Service for managing Spark WebUI access."""

    def __init__(self, spark_client: SparkOperatorClient | None = None):
        self.spark_client = spark_client or SparkOperatorClient()

    async def get_webui_url(self, spark_app_id: str) -> dict[str, str | None]:
        """Get WebUI URL for a Spark application.

        Returns:
            Dict with 'webui_url' for running apps and 'history_url' for completed apps
        """
        result: dict[str, str | None] = {
            "webui_url": None,
            "history_url": None,
        }

        try:
            status_info = await self.spark_client.get_spark_application_status(spark_app_id)

            # Real-time WebUI
            webui_address = status_info.get("web_ui_url")
            if webui_address:
                # Proxy through our server
                result["webui_url"] = f"/spark-ui/{spark_app_id}/"

            # History Server
            if settings.history_server_url and status_info.get("state") in ("COMPLETED", "FAILED"):
                result["history_url"] = f"{settings.history_server_url}/history/{spark_app_id}"

        except Exception as e:
            logger.error(f"Failed to get WebUI URL: {e}")

        return result