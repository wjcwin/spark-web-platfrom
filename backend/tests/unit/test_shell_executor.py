"""Unit tests for ShellExecutor."""

import pytest
import asyncio
from unittest.mock import AsyncMock, patch, MagicMock
from src.services.shell_executor import ShellExecutor


@pytest.mark.asyncio
class TestShellExecutor:
    """Tests for ShellExecutor."""

    async def test_execute_simple_command_success(self):
        """Test executing a simple command that succeeds."""
        executor = ShellExecutor()
        result = await executor.execute("echo hello")

        assert result["success"] is True
        assert result["exit_code"] == 0
        assert "hello" in result["stdout"]

    async def test_execute_command_with_failure(self):
        """Test executing a command that fails."""
        executor = ShellExecutor()
        result = await executor.execute("exit 1")

        assert result["success"] is False
        assert result["exit_code"] == 1

    async def test_execute_command_timeout(self):
        """Test command execution timeout."""
        executor = ShellExecutor()
        result = await executor.execute("sleep 10", timeout=1)

        assert result["success"] is False
        assert result["timeout"] is True

    async def test_execute_command_captures_stderr(self):
        """Test capturing stderr output."""
        executor = ShellExecutor()
        result = await executor.execute("echo error >&2")

        assert result["success"] is True
        assert "error" in result["stderr"]

    async def test_exception_kills_running_process(self):
        """Test that process is killed on unexpected exception."""
        executor = ShellExecutor()

        # Create a mock process that simulates a running process
        mock_process = MagicMock()
        mock_process.returncode = None  # Process is still running
        mock_process.kill = MagicMock()  # kill() is sync
        mock_process.wait = AsyncMock()

        with patch.object(
            asyncio,
            "create_subprocess_shell",
            AsyncMock(return_value=mock_process),
        ):
            # Make communicate raise an exception
            mock_process.communicate = AsyncMock(
                side_effect=RuntimeError("Unexpected error")
            )

            result = await executor.execute("some command")

        # Verify process was killed
        mock_process.kill.assert_called_once()
        mock_process.wait.assert_called_once()

        # Verify error result
        assert result["success"] is False
        assert result["exit_code"] == -1
        assert "Unexpected error" in result["error"]

    async def test_exception_before_process_creation(self):
        """Test exception handling when process creation fails."""
        executor = ShellExecutor()

        with patch.object(
            asyncio,
            "create_subprocess_shell",
            AsyncMock(side_effect=OSError("Failed to create process")),
        ):
            result = await executor.execute("some command")

        # Verify error result (no process to kill)
        assert result["success"] is False
        assert result["exit_code"] == -1
        assert "Failed to create process" in result["error"]