"""Repository service for managing code repositories."""

from datetime import datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.code_repository import CodeRepository
from src.integrations.git import GitClient
from src.lib.logging import get_logger

logger = get_logger(__name__)


class RepositoryService:
    """Service for managing code repositories."""

    def __init__(self, session: AsyncSession, git_client: GitClient | None = None):
        self.session = session
        self.git_client = git_client or GitClient()

    async def create_repository(
        self,
        name: str,
        url: str,
        username: str,
        password: str,
    ) -> CodeRepository:
        """Create a new code repository."""
        # Validate connection and get branches
        branches = await self.git_client.get_branches(url, username, password)

        repo = CodeRepository(
            name=name,
            url=url,
            username=username,
            password=password,  # TODO: Encrypt in production
            branches=branches,
            last_sync_at=datetime.utcnow(),
        )
        self.session.add(repo)
        await self.session.commit()
        await self.session.refresh(repo)
        logger.info(f"Created repository: {repo.id}")
        return repo

    async def get_repository(self, repo_id: str) -> CodeRepository | None:
        """Get a repository by ID."""
        result = await self.session.execute(
            select(CodeRepository).where(CodeRepository.id == repo_id)
        )
        return result.scalar_one_or_none()

    async def list_repositories(self) -> list[CodeRepository]:
        """List all repositories."""
        result = await self.session.execute(
            select(CodeRepository).order_by(CodeRepository.created_at.desc())
        )
        return list(result.scalars().all())

    async def sync_branches(self, repo_id: str) -> CodeRepository | None:
        """Sync branches from remote repository."""
        repo = await self.get_repository(repo_id)
        if not repo:
            return None

        branches = await self.git_client.get_branches(
            repo.url, repo.username, repo.password
        )
        repo.branches = branches
        repo.last_sync_at = datetime.utcnow()
        await self.session.commit()
        await self.session.refresh(repo)
        return repo

    async def delete_repository(self, repo_id: str) -> bool:
        """Delete a repository."""
        repo = await self.get_repository(repo_id)
        if not repo:
            return False

        await self.session.delete(repo)
        await self.session.commit()
        logger.info(f"Deleted repository: {repo_id}")
        return True