"""Code repository API endpoints."""

from typing import Any
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from src.lib.database import get_async_session
from src.services.repository_service import RepositoryService
from src.models.code_repository import CodeRepository

router = APIRouter()


class RepositoryCreate(BaseModel):
    """Repository creation request."""

    name: str
    url: str
    username: str
    password: str


class RepositoryResponse(BaseModel):
    """Repository response."""

    id: str
    name: str
    url: str
    branches: list[str]
    last_sync_at: str | None
    created_at: str

    class Config:
        from_attributes = True


class BranchListResponse(BaseModel):
    """Branch list response."""

    branches: list[str]


def repo_to_response(repo: CodeRepository) -> RepositoryResponse:
    return RepositoryResponse(
        id=repo.id,
        name=repo.name,
        url=repo.url,
        branches=repo.branches,
        last_sync_at=repo.last_sync_at.isoformat() if repo.last_sync_at else None,
        created_at=repo.created_at.isoformat() if repo.created_at else "",
    )


@router.get("", response_model=list[RepositoryResponse])
async def list_repositories(
    session: AsyncSession = Depends(get_async_session),
):
    """List all repositories."""
    service = RepositoryService(session)
    repos = await service.list_repositories()
    return [repo_to_response(r) for r in repos]


@router.post("", response_model=RepositoryResponse, status_code=201)
async def create_repository(
    request: RepositoryCreate,
    session: AsyncSession = Depends(get_async_session),
):
    """Add a new code repository."""
    service = RepositoryService(session)

    try:
        repo = await service.create_repository(
            name=request.name,
            url=request.url,
            username=request.username,
            password=request.password,
        )
        return repo_to_response(repo)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/{repo_id}", response_model=RepositoryResponse)
async def get_repository(
    repo_id: str,
    session: AsyncSession = Depends(get_async_session),
):
    """Get repository details."""
    service = RepositoryService(session)
    repo = await service.get_repository(repo_id)

    if not repo:
        raise HTTPException(status_code=404, detail="Repository not found")

    return repo_to_response(repo)


@router.delete("/{repo_id}", status_code=204)
async def delete_repository(
    repo_id: str,
    session: AsyncSession = Depends(get_async_session),
):
    """Delete a repository."""
    service = RepositoryService(session)
    deleted = await service.delete_repository(repo_id)

    if not deleted:
        raise HTTPException(status_code=404, detail="Repository not found")


@router.get("/{repo_id}/branches", response_model=BranchListResponse)
async def get_branches(
    repo_id: str,
    session: AsyncSession = Depends(get_async_session),
):
    """Get repository branches."""
    service = RepositoryService(session)
    repo = await service.sync_branches(repo_id)

    if not repo:
        raise HTTPException(status_code=404, detail="Repository not found")

    return BranchListResponse(branches=repo.branches)


@router.post("/{repo_id}/build", status_code=202)
async def trigger_build(
    repo_id: str,
    request: dict,
    session: AsyncSession = Depends(get_async_session),
):
    """Trigger a build for the repository."""
    from src.services.build_service import BuildService

    branch = request.get("branch")
    if not branch:
        raise HTTPException(status_code=400, detail="Branch is required")

    build_service = BuildService(session)
    build = await build_service.trigger_build(repo_id, branch)

    return {"build_id": build.id, "status": build.status}