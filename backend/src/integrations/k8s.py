"""Kubernetes client configuration."""

from kubernetes import client, config
from src.lib.config import settings
from src.lib.logging import get_logger

logger = get_logger(__name__)

_kube_config_loaded = False
_kube_config_error = None


def _load_kube_config_once() -> None:
    """Load Kubernetes configuration once (lazy initialization)."""
    global _kube_config_loaded, _kube_config_error

    if _kube_config_loaded:
        return

    try:
        if settings.kube_config_path:
            config.load_kube_config(config_file=settings.kube_config_path)
            logger.info(f"Loaded kubeconfig from {settings.kube_config_path}")
        else:
            # Try in-cluster config first, then fall back to local kubeconfig
            try:
                config.load_incluster_config()
                logger.info("Loaded in-cluster Kubernetes configuration")
            except config.ConfigException:
                config.load_kube_config()
                logger.info("Loaded local kubeconfig configuration")

        _kube_config_loaded = True
        _kube_config_error = None
    except Exception as e:
        _kube_config_error = e
        logger.warning(f"Failed to load Kubernetes config: {e}")


def is_kube_config_available() -> bool:
    """Check if Kubernetes config is available."""
    _load_kube_config_once()
    return _kube_config_error is None


def get_custom_objects_api() -> client.CustomObjectsApi | None:
    """Get Kubernetes CustomObjectsApi client (lazy)."""
    _load_kube_config_once()
    if _kube_config_error:
        return None
    return client.CustomObjectsApi()


def get_core_v1_api() -> client.CoreV1Api | None:
    """Get Kubernetes CoreV1Api client (lazy)."""
    _load_kube_config_once()
    if _kube_config_error:
        return None
    return client.CoreV1Api()


def get_apps_v1_api() -> client.AppsV1Api | None:
    """Get Kubernetes AppsV1Api client (lazy)."""
    _load_kube_config_once()
    if _kube_config_error:
        return None
    return client.AppsV1Api()


class KubernetesClient:
    """Kubernetes client wrapper with lazy initialization."""

    def __init__(self):
        self._custom_api: client.CustomObjectsApi | None = None
        self._core_api: client.CoreV1Api | None = None
        self._apps_api: client.AppsV1Api | None = None
        self.namespace = settings.kube_namespace
        self._available: bool | None = None

    def is_available(self) -> bool:
        """Check if Kubernetes is available."""
        if self._available is None:
            self._available = is_kube_config_available()
        return self._available

    @property
    def custom_api(self) -> client.CustomObjectsApi:
        """Get CustomObjectsApi (lazy, raises if unavailable)."""
        if self._custom_api is None:
            self._custom_api = get_custom_objects_api()
            if self._custom_api is None:
                raise RuntimeError("Kubernetes is not available. Please configure kubeconfig or run in-cluster.")
        return self._custom_api

    @property
    def core_api(self) -> client.CoreV1Api:
        """Get CoreV1Api (lazy, raises if unavailable)."""
        if self._core_api is None:
            self._core_api = get_core_v1_api()
            if self._core_api is None:
                raise RuntimeError("Kubernetes is not available. Please configure kubeconfig or run in-cluster.")
        return self._core_api

    @property
    def apps_api(self) -> client.AppsV1Api:
        """Get AppsV1Api (lazy, raises if unavailable)."""
        if self._apps_api is None:
            self._apps_api = get_apps_v1_api()
            if self._apps_api is None:
                raise RuntimeError("Kubernetes is not available. Please configure kubeconfig or run in-cluster.")
        return self._apps_api