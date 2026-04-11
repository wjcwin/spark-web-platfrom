"""Git integration service."""

import tempfile
import shutil
from typing import List

import git
from git import Repo, Actor

from src.lib.logging import get_logger

logger = get_logger(__name__)


class GitClient:
    """Git client for repository operations."""

    def __init__(self):
        self.temp_dir = tempfile.gettempdir()

    async def clone_repository(
        self,
        url: str,
        username: str,
        password: str,
        branch: str | None = None,
    ) -> tuple[str, Repo]:
        """Clone a Git repository.

        Args:
            url: Repository URL
            username: Authentication username
            password: Authentication password
            branch: Branch to checkout (optional)

        Returns:
            Tuple of (local_path, Repo object)
        """
        # Create temp directory for clone
        repo_name = url.split("/")[-1].replace(".git", "")
        local_path = f"{self.temp_dir}/{repo_name}"

        # Remove if exists
        shutil.rmtree(local_path, ignore_errors=True)

        # Build auth URL
        if url.startswith("https://"):
            auth_url = url.replace(
                "https://",
                f"https://{username}:{password}@",
            )
        else:
            auth_url = url

        try:
            repo = Repo.clone_from(auth_url, local_path)

            if branch:
                repo.git.checkout(branch)

            logger.info(f"Cloned repository: {url} to {local_path}")
            return local_path, repo

        except git.exc.GitCommandError as e:
            logger.error(f"Failed to clone repository: {e}")
            raise

    async def get_branches(
        self,
        url: str,
        username: str,
        password: str,
    ) -> List[str]:
        """Get list of branches from repository."""
        local_path, repo = await self.clone_repository(url, username, password)

        try:
            branches = [b.name for b in repo.branches]
            # Also get remote branches
            for ref in repo.remote().refs:
                branch_name = ref.name.replace("origin/", "")
                if branch_name not in branches and branch_name != "HEAD":
                    branches.append(branch_name)
            return sorted(set(branches))
        finally:
            shutil.rmtree(local_path, ignore_errors=True)

    async def get_latest_commit(
        self,
        url: str,
        username: str,
        password: str,
        branch: str = "main",
    ) -> dict:
        """Get latest commit info for a branch."""
        local_path, repo = await self.clone_repository(url, username, password, branch)

        try:
            commit = repo.head.commit
            return {
                "hash": commit.hexsha,
                "message": commit.message,
                "author": commit.author.name,
                "date": commit.authored_datetime.isoformat(),
            }
        finally:
            shutil.rmtree(local_path, ignore_errors=True)

    def cleanup(self, local_path: str) -> None:
        """Clean up cloned repository."""
        shutil.rmtree(local_path, ignore_errors=True)