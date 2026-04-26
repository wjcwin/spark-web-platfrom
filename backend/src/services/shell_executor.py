"""Shell command executor using asyncio subprocess."""

import asyncio
import os
from typing import Any

from src.lib.logging import get_logger

logger = get_logger(__name__)


class ShellExecutor:
    """Executor for shell commands using asyncio subprocess."""

    async def execute(
        self,
        command: str,
        working_directory: str | None = None,
        timeout: int = 300,
    ) -> dict[str, Any]:
        """Execute a shell command and return results.

        Args:
            command: Shell command to execute
            working_directory: Directory to run command in (default: backend/)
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

        process = None
        try:
            # Create subprocess
            process = await asyncio.create_subprocess_shell(
                command,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                cwd=work_dir,
            )

            # Wait with timeout
            try:
                stdout_bytes, stderr_bytes = await asyncio.wait_for(
                    process.communicate(),
                    timeout=timeout,
                )
            except asyncio.TimeoutError:
                # Kill process on timeout
                process.kill()
                await process.wait()
                logger.warning(f"Command timed out after {timeout}s: {command}")
                return {
                    "success": False,
                    "exit_code": -1,
                    "stdout": "",
                    "stderr": "",
                    "timeout": True,
                    "error": f"Command timed out after {timeout} seconds",
                }

            # Decode output
            stdout = stdout_bytes.decode("utf-8", errors="replace")
            stderr = stderr_bytes.decode("utf-8", errors="replace")
            exit_code = process.returncode or 0

            success = exit_code == 0

            logger.info(
                f"Command completed: exit_code={exit_code}, "
                f"stdout_len={len(stdout)}, stderr_len={len(stderr)}"
            )

            return {
                "success": success,
                "exit_code": exit_code,
                "stdout": stdout,
                "stderr": stderr,
                "timeout": False,
                "error": stderr if not success else None,
            }

        except Exception as e:
            # Ensure process is killed on exception to prevent zombie processes
            if process is not None and process.returncode is None:
                process.kill()
                await process.wait()
            logger.error(f"Failed to execute command: {e}")
            return {
                "success": False,
                "exit_code": -1,
                "stdout": "",
                "stderr": "",
                "timeout": False,
                "error": str(e),
            }