"""SparkApplication builder service."""

import re
from datetime import datetime
from typing import Any

from src.integrations.spark_operator import SparkOperatorClient
from src.lib.logging import get_logger

logger = get_logger(__name__)


class SparkApplicationBuilder:
    """Service for building SparkApplication CRDs."""

    def __init__(self, spark_client: SparkOperatorClient | None = None):
        self._spark_client = spark_client  # Lazy initialization

    def _get_spark_client(self) -> SparkOperatorClient:
        """Get Spark client (lazy)."""
        if self._spark_client is None:
            self._spark_client = SparkOperatorClient()
        return self._spark_client

    def generate_app_name(self, task_name: str) -> str:
        """Generate unique SparkApplication name."""
        # Sanitize task name for K8s resource name
        sanitized = re.sub(r"[^a-z0-9-]", "-", task_name.lower())
        sanitized = re.sub(r"-+", "-", sanitized).strip("-")

        # Add timestamp for uniqueness
        timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
        return f"{sanitized}-{timestamp}"

    def build_application(
        self,
        task_id: str,
        task_name: str,
        image: str,
        main_class: str | None = None,
        main_application_file: str | None = None,
        arguments: list[str] | None = None,
        spark_config: dict[str, Any] | None = None,
        driver_config: dict[str, Any] | None = None,
        executor_config: dict[str, Any] | None = None,
    ) -> tuple[str, dict[str, Any]]:
        """Build SparkApplication manifest.

        Returns:
            Tuple of (app_name, manifest)
        """
        app_name = self.generate_app_name(task_name)

        spark_client = self._get_spark_client()
        manifest = spark_client.build_spark_application(
            name=app_name,
            image=image,
            main_class=main_class,
            main_application_file=main_application_file,
            arguments=arguments,
            spark_config=spark_config,
            driver_config=driver_config,
            executor_config=executor_config,
        )

        # Add labels for tracking
        manifest["metadata"]["labels"] = {
            "spark-platform/task-id": task_id,
            "spark-platform/managed-by": "spark-web-platform",
        }

        return app_name, manifest