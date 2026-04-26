"""Spark-on-K8s-Operator integration service."""

from datetime import datetime
from typing import Any

from kubernetes import client
from kubernetes.client.exceptions import ApiException

from src.integrations.k8s import KubernetesClient
from src.lib.config import settings
from src.lib.logging import get_logger

logger = get_logger(__name__)


class SparkOperatorClient:
    """Client for Spark-on-K8s-Operator with lazy initialization."""

    SPARK_APP_GROUP = "sparkoperator.k8s.io"
    SPARK_APP_VERSION = "v1beta2"
    SPARK_APP_PLURAL = "sparkapplications"

    def __init__(self, k8s_client: KubernetesClient | None = None):
        self._k8s_client = k8s_client  # Lazy initialization
        self.namespace = settings.kube_namespace

    def _get_k8s_client(self) -> KubernetesClient:
        """Get or create Kubernetes client (lazy)."""
        if self._k8s_client is None:
            self._k8s_client = KubernetesClient()
        return self._k8s_client

    def is_available(self) -> bool:
        """Check if Kubernetes and Spark Operator are available."""
        try:
            client = self._get_k8s_client()
            return client.is_available()
        except Exception:
            return False

    def build_spark_application(
        self,
        name: str,
        image: str,
        main_class: str | None = None,
        main_application_file: str | None = None,
        arguments: list[str] | None = None,
        spark_config: dict[str, Any] | None = None,
        driver_config: dict[str, Any] | None = None,
        executor_config: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Build SparkApplication CRD manifest."""
        app: dict[str, Any] = {
            "apiVersion": f"{self.SPARK_APP_GROUP}/{self.SPARK_APP_VERSION}",
            "kind": "SparkApplication",
            "metadata": {
                "name": name,
                "namespace": self.namespace,
            },
            "spec": {
                "type": "Python" if main_application_file else "Scala",
                "mode": "cluster",
                "image": image,
                "sparkVersion": "3.4.0",
                "driver": {
                    "cores": (driver_config or {}).get("cores", 1),
                    "memory": (driver_config or {}).get("memory", "512m"),
                    "serviceAccount": "spark-operator-spark",
                },
                "executor": {
                    "cores": (executor_config or {}).get("cores", 1),
                    "memory": (executor_config or {}).get("memory", "512m"),
                    "instances": (executor_config or {}).get("instances", 1),
                },
            },
        }

        if main_class:
            app["spec"]["mainClass"] = main_class

        if main_application_file:
            app["spec"]["mainApplicationFile"] = main_application_file

        if arguments:
            app["spec"]["arguments"] = arguments

        if spark_config:
            app["spec"]["sparkConf"] = spark_config

        return app

    async def submit_spark_application(self, app_manifest: dict[str, Any]) -> str:
        """Submit SparkApplication to Kubernetes."""
        k8s_client = self._get_k8s_client()
        if not k8s_client.is_available():
            raise RuntimeError("Kubernetes is not available. Cannot submit Spark application.")

        try:
            result = k8s_client.custom_api.create_namespaced_custom_object(
                group=self.SPARK_APP_GROUP,
                version=self.SPARK_APP_VERSION,
                namespace=self.namespace,
                plural=self.SPARK_APP_PLURAL,
                body=app_manifest,
            )
            app_name = result["metadata"]["name"]
            logger.info(f"Submitted SparkApplication: {app_name}")
            return app_name
        except ApiException as e:
            logger.error(f"Failed to submit SparkApplication: {e}")
            raise

    async def get_spark_application_status(self, app_name: str) -> dict[str, Any]:
        """Get SparkApplication status."""
        k8s_client = self._get_k8s_client()
        if not k8s_client.is_available():
            return {"state": "UNAVAILABLE", "error_message": "Kubernetes is not available"}

        try:
            result = k8s_client.custom_api.get_namespaced_custom_object(
                group=self.SPARK_APP_GROUP,
                version=self.SPARK_APP_VERSION,
                namespace=self.namespace,
                plural=self.SPARK_APP_PLURAL,
                name=app_name,
            )

            status = result.get("status", {})
            app_state = status.get("applicationState", {})
            driver_info = status.get("driverInfo", {})

            return {
                "state": app_state.get("state", "UNKNOWN"),
                "error_message": app_state.get("errorMessage"),
                "web_ui_url": driver_info.get("webUIAddress"),
                "driver_pod_name": driver_info.get("podName"),
            }
        except ApiException as e:
            if e.status == 404:
                return {"state": "NOT_FOUND", "error_message": "Application not found"}
            logger.error(f"Failed to get SparkApplication status: {e}")
            raise

    async def delete_spark_application(self, app_name: str) -> bool:
        """Delete SparkApplication."""
        k8s_client = self._get_k8s_client()
        if not k8s_client.is_available():
            logger.warning("Kubernetes is not available. Cannot delete Spark application.")
            return False

        try:
            k8s_client.custom_api.delete_namespaced_custom_object(
                group=self.SPARK_APP_GROUP,
                version=self.SPARK_APP_VERSION,
                namespace=self.namespace,
                plural=self.SPARK_APP_PLURAL,
                name=app_name,
            )
            logger.info(f"Deleted SparkApplication: {app_name}")
            return True
        except ApiException as e:
            if e.status == 404:
                return False
            logger.error(f"Failed to delete SparkApplication: {e}")
            raise

    async def get_pod_logs(self, pod_name: str, namespace: str | None = None, tail_lines: int = 1000) -> str:
        """Get logs from a Spark pod."""
        k8s_client = self._get_k8s_client()
        if not k8s_client.is_available():
            return "Kubernetes is not available. Cannot fetch logs."

        try:
            logs = k8s_client.core_api.read_namespaced_pod_log(
                name=pod_name,
                namespace=namespace or self.namespace,
                tail_lines=tail_lines,
            )
            return logs
        except ApiException as e:
            logger.error(f"Failed to get pod logs: {e}")
            return ""