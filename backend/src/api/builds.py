"""Build record API endpoints."""

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from src.lib.database import get_async_session
from src.services.build_service import BuildService
from src.models.build_record import BuildRecord

router = APIRouter()


class BuildResponse(BaseModel):
    """Build response."""

    id: str
    repo_id: str
    branch: str
    commit_hash: str | None
    status: str
    image_tag: str | None
    build_log: str | None
    created_at: str
    finished_at: str | None

    class Config:
        from_attributes = True


class BuildListResponse(BaseModel):
    """Build list response."""

    items: list[BuildResponse]
    total: int


def build_to_response(build: BuildRecord) -> BuildResponse:
    return BuildResponse(
        id=build.id,
        repo_id=build.repo_id,
        branch=build.branch,
        commit_hash=build.commit_hash,
        status=build.status,
        image_tag=build.image_tag,
        build_log=build.build_log,
        created_at=build.created_at.isoformat() if build.created_at else "",
        finished_at=build.finished_at.isoformat() if build.finished_at else None,
    )


@router.get("", response_model=BuildListResponse)
async def list_builds(
    repo_id: str | None = Query(default=None),
    status: str | None = Query(default=None),
    session: AsyncSession = Depends(get_async_session),
):
    """List build records."""
    service = BuildService(session)
    builds = await service.list_builds(repo_id=repo_id, status=status)
    return BuildListResponse(
        items=[build_to_response(b) for b in builds],
        total=len(builds),
    )


@router.get("/{build_id}", response_model=BuildResponse)
async def get_build(
    build_id: str,
    session: AsyncSession = Depends(get_async_session),
):
    """Get build details."""
    service = BuildService(session)
    build = await service.get_build(build_id)

    if not build:
        raise HTTPException(status_code=404, detail="Build not found")

    return build_to_response(build)