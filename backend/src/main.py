"""Spark Task Management Platform - Main Application."""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.lib.config import settings
from src.lib.logging import setup_logging, get_logger
from src.lib.database import init_db
from src.api import tasks, executions, workflows, repositories, builds, schedules, alerts, ai, health, logs, webui

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    setup_logging()
    logger.info("Starting Spark Task Management Platform...")

    # Initialize database
    try:
        await init_db()
        logger.info("Database initialized successfully")
    except Exception as e:
        logger.warning(f"Database initialization failed: {e}")

    yield

    # Cleanup resources
    logger.info("Shutting down Spark Task Management Platform...")


app = FastAPI(
    title="Spark Task Management API",
    description="Spark-on-K8s Task Management Platform REST API",
    version="0.1.0",
    lifespan=lifespan,
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API routers
app.include_router(health.router, prefix="/api/v1", tags=["Health"])
app.include_router(tasks.router, prefix="/api/v1/tasks", tags=["Tasks"])
app.include_router(executions.router, prefix="/api/v1/executions", tags=["Executions"])
app.include_router(workflows.router, prefix="/api/v1/workflows", tags=["Workflows"])
app.include_router(repositories.router, prefix="/api/v1/repositories", tags=["Repositories"])
app.include_router(builds.router, prefix="/api/v1/builds", tags=["Builds"])
app.include_router(schedules.router, prefix="/api/v1/schedules", tags=["Schedules"])
app.include_router(alerts.router, prefix="/api/v1/alerts", tags=["Alerts"])
app.include_router(ai.router, prefix="/api/v1/ai", tags=["AI"])
app.include_router(logs.router, prefix="/api/v1", tags=["Logs"])
app.include_router(webui.router, prefix="/api/v1", tags=["WebUI"])


@app.get("/")
async def root():
    """Root endpoint."""
    return {"message": "Spark Task Management API", "version": "0.1.0"}