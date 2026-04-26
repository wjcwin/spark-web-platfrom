"""Shell command executor - Windows compatible using subprocess."""

import asyncio
import os
import subprocess
import traceback
from typing import Any

from src.lib.logging import get_logger

logger = get_logger(__name__)


class ShellExecutor:
    """Executor for shell commands - Windows compatible."""

    def _run_command_sync(
        self,
        command: str,
        work_dir: str,
        timeout: int,
    ) -> dict[str, Any]:
        """Run command synchronously (called via asyncio.to_thread)."""
        try:
            result = subprocess.run(
                command,
                shell=True,
                capture_output=True,
                cwd=work_dir,
                timeout=timeout,
                text=True,
            )

            return {
                "success": result.returncode == 0,
                "exit_code": result.returncode,
                "stdout": result.stdout,
                "stderr": result.stderr,
                "timeout": False,
                "error": result.stderr if result.returncode != 0 else None,
            }

        except subprocess.TimeoutExpired:
            return {
                "success": False,
                "exit_code": -1,
                "stdout": "",
                "stderr": "",
                "timeout": True,
                "error": f"Command timed out after {timeout} seconds",
            }
        except Exception as e:
            error_msg = str(e) if str(e) else f"{type(e).__name__}"
            return {
                "success": False,
                "exit_code": -1,
                "stdout": "",
                "stderr": "",
                "timeout": False,
                "error": error_msg,
            }

    async def execute(
        self,
        command: str,
        working_directory: str | None = None,
        timeout: int = 300,
    ) -> dict[str, Any]:
        """Execute a shell command and return results.

        Args:
            command: Shell command to execute
            working_directory: Directory to run command in (default: current directory)
            timeout: Maximum execution time in seconds

        Returns:
            dict with keys: success, exit_code, stdout, stderr, timeout, error
        """
        # Default working directory
        work_dir = working_directory or os.getcwd()

        # Validate working directory exists
        if not os.path.isdir(work_dir):
            return {
                "success": False,
                "exit_code": -1,
                "stdout": "",
                "stderr": "",
                "timeout": False,
                "error": f"Working directory does not exist: {work_dir}",
            }

        logger.info(f"Executing command: {command} in {work_dir}")

        # Run subprocess in thread pool (Windows compatible)
        result = await asyncio.to_thread(
            self._run_command_sync,
            command,
            work_dir,
            timeout,
        )

        if result["success"]:
            logger.info(
                f"Command completed: exit_code={result['exit_code']}, "
                f"stdout_len={len(result['stdout'])}, stderr_len={len(result['stderr'])}"
            )
        else:
            logger.warning(
                f"Command failed: exit_code={result['exit_code']}, "
                f"error={result['error']}"
            )

        return result