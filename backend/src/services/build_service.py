"""Build service for triggering code builds."""

import subprocess
from datetime import datetime
from typing import Any
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.build_record import BuildRecord
from src.models.code_repository import CodeRepository
from src.integrations.git import GitClient
from src.lib.logging import get_logger

logger = get_logger(__name__)


class BuildService:
    """Service for managing code builds."""

    def __init__(
        self,
        session: AsyncSession,
        git_client: GitClient | None = None,
        registry_url: str | None = None,
    ):
        self.session = session
        self.git_client = git_client or GitClient()
        self.registry_url = registry_url or "docker.io"

    async def trigger_build(
        self,
        repo_id: str,
        branch: str,
        dockerfile: str = "Dockerfile",
        image_name: str | None = None,
    ) -> BuildRecord:
        """Trigger a build for a repository branch.

        Args:
            repo_id: Repository ID
            branch: Branch to build
            dockerfile: Path to Dockerfile
            image_name: Target image name (optional)

        Returns:
            BuildRecord instance
        """
        # Get repository
        result = await self.session.execute(
            select(CodeRepository).where(CodeRepository.id == repo_id)
        )
        repo = result.scalar_one_or_none()
        if not repo:
            raise ValueError(f"Repository not found: {repo_id}")

        # Create build record
        build = BuildRecord(
            repo_id=repo_id,
            branch=branch,
            status=BuildRecord.STATUS_PENDING,
        )
        self.session.add(build)
        await self.session.commit()
        await self.session.refresh(build)

        # Start async build
        # In production, this would be a background task
        # For now, we'll just create the record and return

        logger.info(f"Created build record: {build.id}")
        return build

    async def execute_build(
        self,
        build_id: str,
        dockerfile: str = "Dockerfile",
    ) -> BuildRecord:
        """Execute the actual build process.

        This would typically be called by a background worker.
        """
        result = await self.session.execute(
            select(BuildRecord).where(BuildRecord.id == build_id)
        )
        build = result.scalar_one_or_none()
        if not build:
            raise ValueError(f"Build not found: {build_id}")

        # Get repository
        result = await self.session.execute(
            select(CodeRepository).where(CodeRepository.id == build.repo_id)
        )
        repo = result.scalar_one_or_none()
        if not repo:
            raise ValueError(f"Repository not found: {build.repo_id}")

        try:
            build.status = BuildRecord.STATUS_RUNNING
            await self.session.commit()

            # Clone repository
            local_path, git_repo = await self.git_client.clone_repository(
                repo.url, repo.username, repo.password, build.branch
            )

            # Get commit hash
            build.commit_hash = git_repo.head.commit.hexsha

            # Generate image tag
            repo_name = repo.url.split("/")[-1].replace(".git", "")
            timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
            build.image_tag = f"{self.registry_url}/{repo_name}:{build.commit_hash[:8]}-{timestamp}"

            # Build image (using docker or kaniko)
            # This is a placeholder - actual implementation depends on build system
            build_log = f"Building image: {build.image_tag}\n"
            build_log += f"Branch: {build.branch}\n"
            build_log += f"Commit: {build.commit_hash}\n"

            # Simulate build completion
            build.status = BuildRecord.STATUS_SUCCESS
            build.build_log = build_log
            build.finished_at = datetime.utcnow()

            # Cleanup
            self.git_client.cleanup(local_path)

        except Exception as e:
            build.status = BuildRecord.STATUS_FAILED
            build.build_log = str(e)
            build.finished_at = datetime.utcnow()
            logger.error(f"Build failed: {e}")

        await self.session.commit()
        await self.session.refresh(build)
        return build

    async def get_build(self, build_id: str) -> BuildRecord | None:
        """Get a build by ID."""
        result = await self.session.execute(
            select(BuildRecord).where(BuildRecord.id == build_id)
        )
        return result.scalar_one_or_none()

    async def list_builds(
        self,
        repo_id: str | None = None,
        status: str | None = None,
    ) -> list[BuildRecord]:
        """List builds."""
        query = select(BuildRecord)

        if repo_id:
            query = query.where(BuildRecord.repo_id == repo_id)
        if status:
            query = query.where(BuildRecord.status == status)

        query = query.order_by(BuildRecord.created_at.desc())
        result = await self.session.execute(query)
        return list(result.scalars().all())