"""Kubernetes client configuration."""

from kubernetes import client, config
from src.lib.config import settings
from src.lib.logging import get_logger

logger = get_logger(__name__)


def load_kube_config() -> None:
    """Load Kubernetes configuration."""
    try:
        if settings.kube_config_path:
            config.load_kube_config(config_file=settings.kube_config_path)
            logger.info(f"Loaded kubeconfig from {settings.kube_config_path}")
        else:
            config.load_incluster_config()
            logger.info("Loaded in-cluster Kubernetes configuration")
    except Exception as e:
        logger.warning(f"Failed to load Kubernetes config: {e}")


def get_custom_objects_api() -> client.CustomObjectsApi:
    """Get Kubernetes CustomObjectsApi client."""
    load_kube_config()
    return client.CustomObjectsApi()


def get_core_v1_api() -> client.CoreV1Api:
    """Get Kubernetes CoreV1Api client."""
    load_kube_config()
    return client.CoreV1Api()


def get_apps_v1_api() -> client.AppsV1Api:
    """Get Kubernetes AppsV1Api client."""
    load_kube_config()
    return client.AppsV1Api()


class KubernetesClient:
    """Kubernetes client wrapper."""

    def __init__(self):
        self._custom_api: client.CustomObjectsApi | None = None
        self._core_api: client.CoreV1Api | None = None
        self._apps_api: client.AppsV1Api | None = None
        self.namespace = settings.kube_namespace

    @property
    def custom_api(self) -> client.CustomObjectsApi:
        if self._custom_api is None:
            self._custom_api = get_custom_objects_api()
        return self._custom_api

    @property
    def core_api(self) -> client.CoreV1Api:
        if self._core_api is None:
            self._core_api = get_core_v1_api()
        return self._core_api

    @property
    def apps_api(self) -> client.AppsV1Api:
        if self._apps_api is None:
            self._apps_api = get_apps_v1_api()
        return self._apps_api