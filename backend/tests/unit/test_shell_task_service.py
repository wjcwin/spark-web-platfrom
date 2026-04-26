"""Unit tests for ShellTaskService."""

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from src.services.shell_task_service import ShellTaskService
from src.models.shell_task import ShellTask


@pytest.mark.asyncio
class TestShellTaskService:
    """Tests for ShellTaskService."""

    async def test_create_shell_task(self, async_session: AsyncSession):
        """Test creating a shell task."""
        service = ShellTaskService(async_session)
        task = await service.create_task(
            name="test-shell-task",
            command="echo hello",
            description="Test task",
        )

        assert task.id is not None
        assert task.name == "test-shell-task"
        assert task.command == "echo hello"
        assert task.task_type == "shell"
        assert task.timeout == 300

    async def test_get_shell_task(self, async_session: AsyncSession):
        """Test getting a shell task by ID."""
        service = ShellTaskService(async_session)
        created = await service.create_task(
            name="test-get-task",
            command="ls -la",
        )

        fetched = await service.get_task(created.id)
        assert fetched is not None
        assert fetched.id == created.id
        assert fetched.command == "ls -la"

    async def test_update_shell_task(self, async_session: AsyncSession):
        """Test updating a shell task."""
        service = ShellTaskService(async_session)
        created = await service.create_task(
            name="test-update-task",
            command="echo old",
        )

        updated = await service.update_task(
            created.id,
            command="echo new",
            timeout=600,
        )

        assert updated is not None
        assert updated.command == "echo new"
        assert updated.timeout == 600

    async def test_delete_shell_task(self, async_session: AsyncSession):
        """Test deleting a shell task."""
        service = ShellTaskService(async_session)
        created = await service.create_task(
            name="test-delete-task",
            command="rm -rf /tmp/test",
        )

        deleted = await service.delete_task(created.id)
        assert deleted is True

        fetched = await service.get_task(created.id)
        assert fetched is None