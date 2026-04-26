"""Health check API endpoints."""

from fastapi import APIRouter

from src.integrations.k8s import is_kube_config_available
from src.lib.config import settings

router = APIRouter()


@router.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "version": "0.1.0"}


@router.get("/ready")
async def readiness_check():
    """Readiness check endpoint."""
    k8s_available = is_kube_config_available()

    return {
        "status": "ready",
        "checks": {
            "kubernetes": k8s_available,
            "kubernetes_required": False,  # Can run without K8s (Spark features limited)
        },
        "mode": "local" if not k8s_available else "cluster",
        "features": {
            "spark_tasks": k8s_available,
            "shell_tasks": True,  # Shell tasks work without K8s
        },
    }