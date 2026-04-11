"""Health check API endpoints."""

from fastapi import APIRouter

router = APIRouter()


@router.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "version": "0.1.0"}


@router.get("/ready")
async def readiness_check():
    """Readiness check endpoint."""
    # TODO: Check database, Kubernetes connection, etc.
    return {"status": "ready"}