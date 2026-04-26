# Shell 任务支持实现计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 在 Spark 任务管理平台上新增 Shell 命令任务执行能力

**Architecture:** 使用 SQLAlchemy Joined Table Inheritance 实现任务模型抽象，通过类型分发执行逻辑，前端统一表单组件条件渲染不同类型字段

**Tech Stack:** Python 3.11+, SQLAlchemy (Joined Table Inheritance), asyncio subprocess, React, TypeScript, Ant Design

---

## 文件结构

### 后端创建文件
- `backend/src/models/base_task.py` - 任务抽象基类
- `backend/src/models/shell_task.py` - Shell 任务模型
- `backend/src/services/shell_executor.py` - Shell 命令执行器
- `backend/src/services/shell_task_service.py` - Shell 任务服务
- `backend/tests/unit/test_shell_executor.py` - ShellExecutor 单元测试
- `backend/tests/unit/test_shell_task_service.py` - ShellTaskService 单元测试

### 后端修改文件
- `backend/src/models/spark_task.py` - 重构为继承 BaseTask
- `backend/src/models/execution_record.py` - 新增 task_type 字段
- `backend/src/models/__init__.py` - 导出新模型
- `backend/src/services/task_service.py` - 重构为通用任务查询服务
- `backend/src/services/execution_service.py` - 支持任务类型分发
- `backend/src/api/tasks.py` - 新增 Shell 任务 API，支持类型筛选
- `backend/src/api/executions.py` - 执行 API 支持任务类型识别

### 前端修改文件
- `frontend/src/types/index.ts` - 新增 ShellTask 类型，修改 SparkTask
- `frontend/src/components/TaskForm/index.tsx` - 重构为统一表单
- `frontend/src/pages/Tasks.tsx` - 新增类型筛选和下拉菜单
- `frontend/src/services/taskService.ts` - 新增 Shell 任务 API 调用

---

## Task 1: 创建任务抽象基类

**Files:**
- Create: `backend/src/models/base_task.py`
- Modify: `backend/src/models/__init__.py`

- [ ] **Step 1: 创建 BaseTask 抽象基类模型**

```python
"""BaseTask model - abstract base class for all task types."""

from datetime import datetime
from typing import Any
from uuid import uuid4

from sqlalchemy import String, Text, Integer, DateTime, JSON
from sqlalchemy.orm import Mapped, mapped_column

from src.lib.database import Base


class BaseTask(Base):
    """Abstract base class for all task types."""

    __tablename__ = "base_tasks"
    __abstract__ = False  # Joined Table Inheritance

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    name: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    task_type: Mapped[str] = mapped_column(String(50), nullable=False)
    retry_count: Mapped[int] = mapped_column(Integer, default=0)
    retry_interval: Mapped[int] = mapped_column(Integer, default=60)
    alert_channels: Mapped[Any] = mapped_column(JSON, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Task type constants
    TYPE_SPARK = "spark"
    TYPE_SHELL = "shell"

    __mapper_args__ = {
        "polymorphic_on": "task_type",
        "polymorphic_identity": "base",
    }

    def __repr__(self) -> str:
        return f"<BaseTask(id={self.id}, name={self.name}, type={self.task_type})>"
```

- [ ] **Step 2: 更新 models/__init__.py 导出 BaseTask**

```python
"""Models package."""

from src.models.spark_task import SparkTask
from src.models.shell_task import ShellTask
from src.models.base_task import BaseTask
from src.models.execution_record import ExecutionRecord
from src.models.workflow import Workflow
from src.models.code_repository import CodeRepository
from src.models.build_record import BuildRecord
from src.models.alert_channel import AlertChannel
from src.models.schedule_plan import SchedulePlan
from src.models.ai_analysis_report import AIAnalysisReport

__all__ = [
    "BaseTask",
    "SparkTask",
    "ShellTask",
    "ExecutionRecord",
    "Workflow",
    "CodeRepository",
    "BuildRecord",
    "AlertChannel",
    "SchedulePlan",
    "AIAnalysisReport",
]
```

- [ ] **Step 3: 提交**

```bash
git add backend/src/models/base_task.py backend/src/models/__init__.py
git commit -m "feat: add BaseTask abstract model for task type inheritance"
```

---

## Task 2: 创建 ShellTask 模型

**Files:**
- Create: `backend/src/models/shell_task.py`

- [ ] **Step 1: 创建 ShellTask 模型继承 BaseTask**

```python
"""ShellTask model - shell command task type."""

from sqlalchemy import String, Text, Integer
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base_task import BaseTask


class ShellTask(BaseTask):
    """Shell command task configuration model."""

    __tablename__ = "shell_tasks"

    # Foreign key to base_tasks (implicit through inheritance)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, inherit=True)

    # Shell-specific fields
    command: Mapped[str] = mapped_column(Text, nullable=False)
    working_directory: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    timeout: Mapped[int] = mapped_column(Integer, default=300)

    __mapper_args__ = {
        "polymorphic_identity": "shell",
    }

    def __repr__(self) -> str:
        return f"<ShellTask(id={self.id}, name={self.name}, command={self.command[:50]}...)>"
```

- [ ] **Step 2: 提交**

```bash
git add backend/src/models/shell_task.py
git commit -m "feat: add ShellTask model inheriting BaseTask"
```

---

## Task 3: 重构 SparkTask 继承 BaseTask

**Files:**
- Modify: `backend/src/models/spark_task.py`

- [ ] **Step 1: 重构 SparkTask 继承 BaseTask**

```python
"""SparkTask model - Spark-on-K8s task type."""

from typing import Any

from sqlalchemy import String, JSON
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base_task import BaseTask


class SparkTask(BaseTask):
    """Spark task configuration model."""

    __tablename__ = "spark_tasks"

    # Foreign key to base_tasks (implicit through inheritance)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, inherit=True)

    # Spark-specific fields
    image: Mapped[str] = mapped_column(String(500), nullable=False)
    main_class: Mapped[str | None] = mapped_column(String(500), nullable=True)
    main_application_file: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    arguments: Mapped[Any] = mapped_column(JSON, default=list)
    spark_config: Mapped[Any] = mapped_column(JSON, default=dict)
    driver_config: Mapped[Any] = mapped_column(JSON, default=dict)
    executor_config: Mapped[Any] = mapped_column(JSON, default=dict)

    __mapper_args__ = {
        "polymorphic_identity": "spark",
    }

    def __repr__(self) -> str:
        return f"<SparkTask(id={self.id}, name={self.name})>"
```

- [ ] **Step 2: 提交**

```bash
git add backend/src/models/spark_task.py
git commit -m "refactor: SparkTask now inherits BaseTask"
```

---

## Task 4: 更新 ExecutionRecord 新增 task_type 字段

**Files:**
- Modify: `backend/src/models/execution_record.py`

- [ ] **Step 1: 在 ExecutionRecord 中新增 task_type 字段**

在 `ExecutionRecord` 类中，在 `task_id` 字段后添加：

```python
task_type: Mapped[str] = mapped_column(String(50), nullable=False, default="spark")
```

完整修改后的 `ExecutionRecord` 类头部：

```python
class ExecutionRecord(Base):
    """Execution record model."""

    __tablename__ = "execution_records"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    task_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    task_type: Mapped[str] = mapped_column(String(50), nullable=False, default="spark")
    workflow_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    workflow_step_index: Mapped[int | None] = mapped_column(Integer, nullable=True)
    spark_app_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    status: Mapped[str] = mapped_column(String(50), nullable=False)
    trigger_source: Mapped[str] = mapped_column(String(50), nullable=False)
    # ... rest of fields unchanged
```

- [ ] **Step 2: 提交**

```bash
git add backend/src/models/execution_record.py
git commit -m "feat: add task_type field to ExecutionRecord"
```

---

## Task 5: 创建 ShellExecutor 服务

**Files:**
- Create: `backend/src/services/shell_executor.py`
- Create: `backend/tests/unit/test_shell_executor.py`

- [ ] **Step 1: 编写 ShellExecutor 测试**

```python
"""Unit tests for ShellExecutor."""

import pytest
import asyncio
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
```

- [ ] **Step 2: 运行测试确认失败**

Run: `cd backend && pytest tests/unit/test_shell_executor.py -v`
Expected: FAIL - ModuleNotFoundError

- [ ] **Step 3: 实现 ShellExecutor**

```python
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
            logger.error(f"Failed to execute command: {e}")
            return {
                "success": False,
                "exit_code": -1,
                "stdout": "",
                "stderr": "",
                "timeout": False,
                "error": str(e),
            }
```

- [ ] **Step 4: 运行测试确认通过**

Run: `cd backend && pytest tests/unit/test_shell_executor.py -v`
Expected: PASS

- [ ] **Step 5: 提交**

```bash
git add backend/src/services/shell_executor.py backend/tests/unit/test_shell_executor.py
git commit -m "feat: add ShellExecutor for subprocess command execution"
```

---

## Task 6: 创建 ShellTaskService 服务

**Files:**
- Create: `backend/src/services/shell_task_service.py`
- Create: `backend/tests/unit/test_shell_task_service.py`

- [ ] **Step 1: 编写 ShellTaskService 测试**

```python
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
```

- [ ] **Step 2: 运行测试确认失败**

Run: `cd backend && pytest tests/unit/test_shell_task_service.py -v`
Expected: FAIL - ModuleNotFoundError

- [ ] **Step 3: 实现 ShellTaskService**

```python
"""Shell task service for managing shell command tasks."""

from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.shell_task import ShellTask
from src.models.base_task import BaseTask
from src.lib.logging import get_logger

logger = get_logger(__name__)


class ShellTaskService:
    """Service for managing shell command tasks."""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def create_task(
        self,
        name: str,
        command: str,
        description: str | None = None,
        working_directory: str | None = None,
        timeout: int = 300,
        retry_count: int = 0,
        retry_interval: int = 60,
        alert_channels: list[str] | None = None,
    ) -> ShellTask:
        """Create a new shell task."""
        task = ShellTask(
            name=name,
            description=description,
            task_type=BaseTask.TYPE_SHELL,
            command=command,
            working_directory=working_directory,
            timeout=timeout,
            retry_count=retry_count,
            retry_interval=retry_interval,
            alert_channels=alert_channels or [],
        )
        self.session.add(task)
        await self.session.commit()
        await self.session.refresh(task)
        logger.info(f"Created shell task: {task.id}")
        return task

    async def get_task(self, task_id: str) -> ShellTask | None:
        """Get a shell task by ID."""
        result = await self.session.execute(
            select(ShellTask).where(ShellTask.id == task_id)
        )
        return result.scalar_one_or_none()

    async def get_task_by_name(self, name: str) -> ShellTask | None:
        """Get a shell task by name."""
        result = await self.session.execute(
            select(ShellTask).where(ShellTask.name == name)
        )
        return result.scalar_one_or_none()

    async def list_tasks(
        self,
        page: int = 1,
        page_size: int = 20,
        search: str | None = None,
    ) -> tuple[list[ShellTask], int]:
        """List shell tasks with pagination."""
        query = select(ShellTask)

        if search:
            query = query.where(ShellTask.name.ilike(f"%{search}%"))

        # Count total
        count_query = select(func.count()).select_from(query.subquery())
        total_result = await self.session.execute(count_query)
        total = total_result.scalar()

        # Get paginated results
        query = query.order_by(ShellTask.created_at.desc())
        query = query.offset((page - 1) * page_size).limit(page_size)

        result = await self.session.execute(query)
        tasks = list(result.scalars().all())

        return tasks, total

    async def update_task(
        self,
        task_id: str,
        **updates: Any,
    ) -> ShellTask | None:
        """Update a shell task."""
        task = await self.get_task(task_id)
        if not task:
            return None

        for key, value in updates.items():
            if hasattr(task, key) and value is not None:
                setattr(task, key, value)

        task.updated_at = datetime.utcnow()
        await self.session.commit()
        await self.session.refresh(task)
        logger.info(f"Updated shell task: {task_id}")
        return task

    async def delete_task(self, task_id: str) -> bool:
        """Delete a shell task."""
        task = await self.get_task(task_id)
        if not task:
            return False

        await self.session.delete(task)
        await self.session.commit()
        logger.info(f"Deleted shell task: {task_id}")
        return True
```

- [ ] **Step 4: 运行测试确认通过**

Run: `cd backend && pytest tests/unit/test_shell_task_service.py -v`
Expected: PASS

- [ ] **Step 5: 提交**

```bash
git add backend/src/services/shell_task_service.py backend/tests/unit/test_shell_task_service.py
git commit -m "feat: add ShellTaskService for shell task CRUD operations"
```

---

## Task 7: 重构 TaskService 支持通用任务查询

**Files:**
- Modify: `backend/src/services/task_service.py`

- [ ] **Step 1: 重构 TaskService 添加通用任务查询方法**

在现有 `TaskService` 类中添加以下方法：

```python
async def list_all_tasks(
    self,
    page: int = 1,
    page_size: int = 20,
    search: str | None = None,
    task_type: str | None = None,
) -> tuple[list[BaseTask], int]:
    """List all tasks with pagination, optionally filtered by type."""
    query = select(BaseTask)

    if search:
        query = query.where(BaseTask.name.ilike(f"%{search}%"))

    if task_type:
        query = query.where(BaseTask.task_type == task_type)

    # Count total
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await self.session.execute(count_query)
    total = total_result.scalar()

    # Get paginated results
    query = query.order_by(BaseTask.created_at.desc())
    query = query.offset((page - 1) * page_size).limit(page_size)

    result = await self.session.execute(query)
    tasks = list(result.scalars().all())

    return tasks, total

async def get_task_by_id(self, task_id: str) -> BaseTask | None:
    """Get any task by ID (returns polymorphic result)."""
    result = await self.session.execute(
        select(BaseTask).where(BaseTask.id == task_id)
    )
    return result.scalar_one_or_none()
```

需要在文件顶部添加导入：
```python
from src.models.base_task import BaseTask
```

- [ ] **Step 2: 提交**

```bash
git add backend/src/services/task_service.py
git commit -m "refactor: TaskService now supports polymorphic task queries"
```

---

## Task 8: 重构 ExecutionService 支持任务类型分发

**Files:**
- Modify: `backend/src/services/execution_service.py`

- [ ] **Step 1: 重构 ExecutionService 支持 Shell 任务执行**

修改 `execute_task` 方法支持任务类型分发：

```python
async def execute_task(
    self,
    task: BaseTask,  # Changed from SparkTask to BaseTask
    trigger_source: str = ExecutionRecord.TRIGGER_MANUAL,
) -> ExecutionRecord:
    """Execute a task based on its type."""
    # Create execution record
    execution = ExecutionRecord(
        task_id=task.id,
        task_type=task.task_type,  # New field
        status=ExecutionRecord.STATUS_PENDING,
        trigger_source=trigger_source,
    )
    self.session.add(execution)
    await self.session.commit()
    await self.session.refresh(execution)

    try:
        # Dispatch based on task type
        if task.task_type == BaseTask.TYPE_SHELL:
            return await self._execute_shell_task(task, execution)
        elif task.task_type == BaseTask.TYPE_SPARK:
            return await self._execute_spark_task(task, execution)
        else:
            raise ValueError(f"Unknown task type: {task.task_type}")

    except Exception as e:
        execution.status = ExecutionRecord.STATUS_FAILED
        execution.error_message = str(e)
        execution.end_time = datetime.utcnow()
        await self.session.commit()
        logger.error(f"Failed to execute task: {e}")
        raise

async def _execute_spark_task(
    self,
    task: SparkTask,
    execution: ExecutionRecord,
) -> ExecutionRecord:
    """Execute a Spark task (original logic)."""
    # Build SparkApplication
    app_name, manifest = self.spark_builder.build_application(
        task_id=task.id,
        task_name=task.name,
        image=task.image,
        main_class=task.main_class,
        main_application_file=task.main_application_file,
        arguments=task.arguments,
        spark_config=task.spark_config,
        driver_config=task.driver_config,
        executor_config=task.executor_config,
    )

    # Submit to Kubernetes
    await self.spark_client.submit_spark_application(manifest)

    # Update execution record
    execution.status = ExecutionRecord.STATUS_SUBMITTED
    execution.spark_app_id = app_name
    execution.start_time = datetime.utcnow()
    await self.session.commit()

    logger.info(f"Submitted execution: {execution.id}, app: {app_name}")
    return execution

async def _execute_shell_task(
    self,
    task: ShellTask,  # type hint
    execution: ExecutionRecord,
) -> ExecutionRecord:
    """Execute a shell task synchronously."""
    from src.services.shell_executor import ShellExecutor

    execution.status = ExecutionRecord.STATUS_RUNNING
    execution.start_time = datetime.utcnow()
    await self.session.commit()

    # Execute command
    executor = ShellExecutor()
    result = await executor.execute(
        command=task.command,
        working_directory=task.working_directory,
        timeout=task.timeout,
    )

    # Update execution with results
    execution.end_time = datetime.utcnow()
    execution.duration = int(
        (execution.end_time - execution.start_time).total_seconds()
    )

    # Build logs
    log_content = f"Command: {task.command}\n"
    log_content += f"Working Directory: {task.working_directory or 'default'}\n"
    log_content += f"Exit Code: {result['exit_code']}\n\n"
    log_content += f"STDOUT:\n{result['stdout']}\n\n"
    log_content += f"STDERR:\n{result['stderr']}\n"

    if result['error']:
        log_content += f"\nError: {result['error']}\n"

    execution.logs = log_content

    if result["success"]:
        execution.status = ExecutionRecord.STATUS_COMPLETED
        logger.info(f"Shell task completed: {execution.id}")
    else:
        execution.status = ExecutionRecord.STATUS_FAILED
        execution.error_message = result.get("error", "Command failed")
        logger.warning(f"Shell task failed: {execution.id}, error: {execution.error_message}")

    await self.session.commit()
    return execution
```

需要添加导入：
```python
from src.models.base_task import BaseTask
from src.models.shell_task import ShellTask  # type hint only
```

- [ ] **Step 2: 提交**

```bash
git add backend/src/services/execution_service.py
git commit -m "refactor: ExecutionService supports polymorphic task execution"
```

---

## Task 9: 更新 API 端点支持 Shell 任务

**Files:**
- Modify: `backend/src/api/tasks.py`

- [ ] **Step 1: 添加 Shell 任务请求/响应 Schema**

在 `tasks.py` 中添加以下 Schema（在 TaskUpdate 之后）：

```python
class ShellTaskCreate(BaseModel):
    """Shell task creation request."""

    name: str = Field(..., min_length=2, max_length=100)
    description: str | None = None
    command: str = Field(..., min_length=1)
    working_directory: str | None = None
    timeout: int = Field(default=300, ge=1, le=3600)
    retry_count: int = Field(default=0, ge=0, le=10)
    retry_interval: int = Field(default=60, ge=10, le=3600)
    alert_channels: list[str] | None = None


class ShellTaskUpdate(BaseModel):
    """Shell task update request."""

    name: str | None = Field(None, min_length=2, max_length=100)
    description: str | None = None
    command: str | None = Field(None, min_length=1)
    working_directory: str | None = None
    timeout: int | None = Field(None, ge=1, le=3600)
    retry_count: int | None = Field(None, ge=0, le=10)
    retry_interval: int | None = Field(None, ge=10, le=3600)
    alert_channels: list[str] | None = None


class ShellTaskResponse(BaseModel):
    """Shell task response."""

    id: str
    name: str
    description: str | None
    task_type: str
    command: str
    working_directory: str | None
    timeout: int
    retry_count: int
    retry_interval: int
    alert_channels: list[str]
    created_at: str
    updated_at: str

    class Config:
        from_attributes = True
```

- [ ] **Step 2: 添加通用任务响应 Schema**

```python
class UnifiedTaskResponse(BaseModel):
    """Unified task response that includes task_type."""

    id: str
    name: str
    description: str | None
    task_type: str
    retry_count: int
    retry_interval: int
    alert_channels: list[str]
    created_at: str
    updated_at: str

    # Spark-specific (optional)
    image: str | None = None
    main_class: str | None = None
    main_application_file: str | None = None
    arguments: list[str] | None = None
    spark_config: dict[str, Any] | None = None
    driver_config: dict[str, Any] | None = None
    executor_config: dict[str, Any] | None = None

    # Shell-specific (optional)
    command: str | None = None
    working_directory: str | None = None
    timeout: int | None = None

    class Config:
        from_attributes = True
```

- [ ] **Step 3: 添加转换函数**

```python
def unified_task_to_response(task: BaseTask) -> UnifiedTaskResponse:
    """Convert any task model to unified response."""
    base_fields = {
        "id": task.id,
        "name": task.name,
        "description": task.description,
        "task_type": task.task_type,
        "retry_count": task.retry_count,
        "retry_interval": task.retry_interval,
        "alert_channels": task.alert_channels,
        "created_at": task.created_at.isoformat() if task.created_at else "",
        "updated_at": task.updated_at.isoformat() if task.updated_at else "",
    }

    # Add type-specific fields
    if task.task_type == "spark":
        spark_task = task  # SQLAlchemy polymorphic loading
        base_fields.update({
            "image": spark_task.image,
            "main_class": spark_task.main_class,
            "main_application_file": spark_task.main_application_file,
            "arguments": spark_task.arguments,
            "spark_config": spark_task.spark_config,
            "driver_config": spark_task.driver_config,
            "executor_config": spark_task.executor_config,
        })
    elif task.task_type == "shell":
        shell_task = task
        base_fields.update({
            "command": shell_task.command,
            "working_directory": shell_task.working_directory,
            "timeout": shell_task.timeout,
        })

    return UnifiedTaskResponse(**base_fields)


def shell_task_to_response(task: ShellTask) -> ShellTaskResponse:
    """Convert ShellTask model to response."""
    return ShellTaskResponse(
        id=task.id,
        name=task.name,
        description=task.description,
        task_type=task.task_type,
        command=task.command,
        working_directory=task.working_directory,
        timeout=task.timeout,
        retry_count=task.retry_count,
        retry_interval=task.retry_interval,
        alert_channels=task.alert_channels,
        created_at=task.created_at.isoformat() if task.created_at else "",
        updated_at=task.updated_at.isoformat() if task.updated_at else "",
    )
```

- [ ] **Step 4: 添加任务类型筛选参数到列表 API**

修改 `list_tasks` 路由：

```python
@router.get("", response_model=TaskListResponse)
async def list_tasks(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    search: str | None = Query(default=None),
    task_type: str | None = Query(default=None, description="Filter by task type: spark, shell, or all"),
    session: AsyncSession = Depends(get_async_session),
):
    """List all tasks with pagination and type filter."""
    service = TaskService(session)
    tasks, total = await service.list_all_tasks(
        page=page,
        page_size=page_size,
        search=search,
        task_type=task_type,
    )

    return TaskListResponse(
        items=[unified_task_to_response(t) for t in tasks],
        total=total,
        page=page,
        page_size=page_size,
    )
```

需要修改 `TaskListResponse` 的 items 类型：
```python
class TaskListResponse(BaseModel):
    """Task list response."""

    items: list[UnifiedTaskResponse]  # Changed from TaskResponse
    total: int
    page: int
    page_size: int
```

- [ ] **Step 5: 添加 Shell 任务 CRUD 路由**

在文件末尾添加：

```python
# Shell task specific endpoints
@router.post("/shell", response_model=ShellTaskResponse, status_code=201)
async def create_shell_task(
    request: ShellTaskCreate,
    session: AsyncSession = Depends(get_async_session),
):
    """Create a new shell task."""
    from src.services.shell_task_service import ShellTaskService
    
    service = ShellTaskService(session)

    # Check if name already exists
    existing = await service.get_task_by_name(request.name)
    if existing:
        raise HTTPException(status_code=400, detail="Task name already exists")

    task = await service.create_task(
        name=request.name,
        description=request.description,
        command=request.command,
        working_directory=request.working_directory,
        timeout=request.timeout,
        retry_count=request.retry_count,
        retry_interval=request.retry_interval,
        alert_channels=request.alert_channels,
    )

    return shell_task_to_response(task)


@router.get("/shell/{task_id}", response_model=ShellTaskResponse)
async def get_shell_task(
    task_id: str,
    session: AsyncSession = Depends(get_async_session),
):
    """Get a shell task by ID."""
    from src.services.shell_task_service import ShellTaskService
    
    service = ShellTaskService(session)
    task = await service.get_task(task_id)

    if not task:
        raise HTTPException(status_code=404, detail="Shell task not found")

    return shell_task_to_response(task)


@router.put("/shell/{task_id}", response_model=ShellTaskResponse)
async def update_shell_task(
    task_id: str,
    request: ShellTaskUpdate,
    session: AsyncSession = Depends(get_async_session),
):
    """Update a shell task."""
    from src.services.shell_task_service import ShellTaskService
    
    service = ShellTaskService(session)

    updates = request.model_dump(exclude_unset=True)
    task = await service.update_task(task_id, **updates)

    if not task:
        raise HTTPException(status_code=404, detail="Shell task not found")

    return shell_task_to_response(task)
```

- [ ] **Step 6: 添加导入**

在文件顶部添加：
```python
from src.models.base_task import BaseTask
```

- [ ] **Step 7: 提交**

```bash
git add backend/src/api/tasks.py
git commit -m "feat: add Shell task API endpoints with type filter support"
```

---

## Task 10: 更新前端类型定义

**Files:**
- Modify: `frontend/src/types/index.ts`

- [ ] **Step 1: 添加 ShellTask 类型并修改 SparkTask**

```typescript
// Update SparkTask to include task_type
export interface SparkTask {
  id: string;
  name: string;
  description?: string;
  task_type: 'spark';
  image: string;
  main_class?: string;
  main_application_file?: string;
  arguments: string[];
  spark_config: Record<string, unknown>;
  driver_config: DriverConfig;
  executor_config: ExecutorConfig;
  retry_count: number;
  retry_interval: number;
  alert_channels: string[];
  created_at: string;
  updated_at: string;
}

// Add ShellTask interface
export interface ShellTask {
  id: string;
  name: string;
  description?: string;
  task_type: 'shell';
  command: string;
  working_directory?: string;
  timeout: number;
  retry_count: number;
  retry_interval: number;
  alert_channels: string[];
  created_at: string;
  updated_at: string;
}

// Add unified Task type
export type Task = SparkTask | ShellTask;
```

- [ ] **Step 2: 更新 ExecutionRecord 添加 task_type**

```typescript
export interface ExecutionRecord {
  id: string;
  task_id?: string;
  task_type?: string;  // New field
  workflow_id?: string;
  spark_app_id?: string;
  status: ExecutionStatus;
  trigger_source: TriggerSource;
  start_time?: string;
  end_time?: string;
  duration?: number;
  error_message?: string;
  retry_count: number;
  webui_url?: string;
  created_at: string;
}
```

- [ ] **Step 3: 提交**

```bash
git add frontend/src/types/index.ts
git commit -m "feat: add ShellTask type and task_type field to frontend types"
```

---

## Task 11: 重构前端 TaskForm 组件

**Files:**
- Modify: `frontend/src/components/TaskForm/index.tsx`

- [ ] **Step 1: 重构 TaskForm 为统一组件支持类型切换**

完整替换 TaskForm 组件：

```tsx
import { Form, Input, Select, InputNumber, Button, Space, Card, Dropdown } from 'antd';
import { MinusCircleOutlined, PlusOutlined } from '@ant-design/icons';
import type { Task, SparkTask, ShellTask } from '@/types';

interface TaskFormProps {
  taskType: 'spark' | 'shell';
  initialValues?: Partial<Task>;
  onSubmit: (values: TaskFormValues) => void;
  onCancel?: () => void;
  loading?: boolean;
}

export interface TaskFormValues {
  name: string;
  description?: string;
  task_type: 'spark' | 'shell';
  // Spark fields
  image?: string;
  main_class?: string;
  main_application_file?: string;
  arguments?: string[];
  spark_config?: Record<string, string>;
  driver_config?: {
    cores?: number;
    memory?: string;
  };
  executor_config?: {
    cores?: number;
    memory?: string;
    instances?: number;
  };
  // Shell fields
  command?: string;
  working_directory?: string;
  timeout?: number;
  // Common fields
  retry_count?: number;
  retry_interval?: number;
  alert_channels?: string[];
}

function TaskForm({ taskType, initialValues, onSubmit, onCancel, loading }: TaskFormProps) {
  const [form] = Form.useForm();

  const handleSubmit = (values: TaskFormValues) => {
    values.task_type = taskType;
    onSubmit(values);
  };

  const isSpark = taskType === 'spark';
  const isShell = taskType === 'shell';

  const defaultValues = isSpark
    ? {
        retry_count: 0,
        retry_interval: 60,
        driver_config: { cores: 1, memory: '512m' },
        executor_config: { cores: 1, memory: '512m', instances: 1 },
        ...initialValues,
      }
    : {
        retry_count: 0,
        retry_interval: 60,
        timeout: 300,
        ...initialValues,
      };

  return (
    <Form
      form={form}
      layout="vertical"
      initialValues={defaultValues}
      onFinish={handleSubmit}
    >
      {/* Common Fields */}
      <Card title="Basic Information" style={{ marginBottom: 16 }}>
        <Form.Item
          name="name"
          label="Task Name"
          rules={[{ required: true, message: 'Please input task name' }]}
        >
          <Input placeholder="my-task-name" />
        </Form.Item>

        <Form.Item name="description" label="Description">
          <Input.TextArea rows={2} placeholder="Task description" />
        </Form.Item>
      </Card>

      {/* Spark-specific Fields */}
      {isSpark && (
        <>
          <Card title="Spark Configuration" style={{ marginBottom: 16 }}>
            <Form.Item
              name="image"
              label="Docker Image"
              rules={[{ required: true, message: 'Please input image' }]}
            >
              <Input placeholder="spark:3.4.0 or your-registry/your-image:tag" />
            </Form.Item>

            <Form.Item name="main_class" label="Main Class (Java/Scala)">
              <Input placeholder="org.apache.spark.examples.SparkPi" />
            </Form.Item>

            <Form.Item name="main_application_file" label="Main Application File (Python)">
              <Input placeholder="local:///app/main.py" />
            </Form.Item>
          </Card>

          <Card title="Arguments" style={{ marginBottom: 16 }}>
            <Form.List name="arguments">
              {(fields, { add, remove }) => (
                <>
                  {fields.map(({ key, name, ...restField }) => (
                    <Space key={key} style={{ display: 'flex', marginBottom: 8 }} align="baseline">
                      <Form.Item {...restField} name={name} style={{ flex: 1, marginBottom: 0 }}>
                        <Input placeholder="Argument" />
                      </Form.Item>
                      <MinusCircleOutlined onClick={() => remove(name)} />
                    </Space>
                  ))}
                  <Button type="dashed" onClick={() => add()} block icon={<PlusOutlined />}>
                    Add Argument
                  </Button>
                </>
              )}
            </Form.List>
          </Card>

          <Card title="Resource Configuration" style={{ marginBottom: 16 }}>
            <Form.Item label="Driver">
              <Space>
                <Form.Item name={['driver_config', 'cores']} noStyle>
                  <InputNumber min={1} max={64} placeholder="Cores" addonAfter="cores" />
                </Form.Item>
                <Form.Item name={['driver_config', 'memory']} noStyle>
                  <Input placeholder="Memory" style={{ width: 120 }} />
                </Form.Item>
              </Space>
            </Form.Item>

            <Form.Item label="Executor">
              <Space>
                <Form.Item name={['executor_config', 'instances']} noStyle>
                  <InputNumber min={1} max={100} placeholder="Instances" addonAfter="x" />
                </Form.Item>
                <Form.Item name={['executor_config', 'cores']} noStyle>
                  <InputNumber min={1} max={64} placeholder="Cores" addonAfter="cores" />
                </Form.Item>
                <Form.Item name={['executor_config', 'memory']} noStyle>
                  <Input placeholder="Memory" style={{ width: 120 }} />
                </Form.Item>
              </Space>
            </Form.Item>
          </Card>
        </>
      )}

      {/* Shell-specific Fields */}
      {isShell && (
        <Card title="Shell Configuration" style={{ marginBottom: 16 }}>
          <Form.Item
            name="command"
            label="Shell Command"
            rules={[{ required: true, message: 'Please input shell command' }]}
          >
            <Input.TextArea
              rows={4}
              placeholder="echo hello world"
            />
          </Form.Item>

          <Form.Item name="working_directory" label="Working Directory">
            <Input placeholder="/path/to/directory (default: backend/)" />
          </Form.Item>

          <Form.Item name="timeout" label="Timeout (seconds)">
            <InputNumber min={1} max={3600} />
          </Form.Item>
        </Card>
      )}

      {/* Common Retry Configuration */}
      <Card title="Retry Configuration" style={{ marginBottom: 16 }}>
        <Space>
          <Form.Item name="retry_count" label="Retry Count">
            <InputNumber min={0} max={10} />
          </Form.Item>
          <Form.Item name="retry_interval" label="Retry Interval (seconds)">
            <InputNumber min={10} max={3600} />
          </Form.Item>
        </Space>
      </Card>

      <Form.Item>
        <Space>
          <Button type="primary" htmlType="submit" loading={loading}>
            {initialValues ? 'Update' : 'Create'}
          </Button>
          {onCancel && (
            <Button onClick={onCancel}>Cancel</Button>
          )}
        </Space>
      </Form.Item>
    </Form>
  );
}

export default TaskForm;
```

- [ ] **Step 2: 提交**

```bash
git add frontend/src/components/TaskForm/index.tsx
git commit -m "refactor: TaskForm unified component with taskType conditional rendering"
```

---

## Task 12: 更新前端 Tasks 页面

**Files:**
- Modify: `frontend/src/pages/Tasks.tsx`

- [ ] **Step 1: 添加类型筛选和下拉创建菜单**

完整替换 Tasks 页面：

```tsx
import { useState } from 'react';
import { Button, Modal, Input, Pagination, Spin, Tabs, Dropdown, Tag } from 'antd';
import { PlusOutlined, SearchOutlined } from '@ant-design/icons';
import TaskList from '@/components/TaskList';
import TaskForm, { type TaskFormValues } from '@/components/TaskForm';
import { useTasks, useCreateTask, useUpdateTask, useDeleteTask, useExecuteTask } from '@/hooks/useTasks';
import { useCreateShellTask, useUpdateShellTask } from '@/hooks/useShellTasks';
import type { Task, SparkTask, ShellTask } from '@/types';

function Tasks() {
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(20);
  const [search, setSearch] = useState('');
  const [taskTypeFilter, setTaskTypeFilter] = useState<string | undefined>(undefined);
  const [modalOpen, setModalOpen] = useState(false);
  const [creatingTaskType, setCreatingTaskType] = useState<'spark' | 'shell'>('spark');
  const [editingTask, setEditingTask] = useState<Task | null>(null);

  const { data, isLoading } = useTasks({ 
    page, 
    page_size: pageSize, 
    search,
    task_type: taskTypeFilter,
  });
  const createSparkMutation = useCreateTask();
  const createShellMutation = useCreateShellTask();
  const updateSparkMutation = useUpdateTask();
  const updateShellMutation = useUpdateShellTask();
  const deleteMutation = useDeleteTask();
  const executeMutation = useExecuteTask();

  const handleCreateSpark = () => {
    setEditingTask(null);
    setCreatingTaskType('spark');
    setModalOpen(true);
  };

  const handleCreateShell = () => {
    setEditingTask(null);
    setCreatingTaskType('shell');
    setModalOpen(true);
  };

  const handleEdit = (task: Task) => {
    setEditingTask(task);
    setCreatingTaskType(task.task_type);
    setModalOpen(true);
  };

  const handleSubmit = (values: TaskFormValues) => {
    const isEditing = editingTask !== null;
    const taskType = values.task_type;

    if (isEditing) {
      if (taskType === 'spark') {
        updateSparkMutation.mutate(
          { taskId: editingTask.id, data: values as Partial<SparkTask> },
          { onSuccess: () => setModalOpen(false) }
        );
      } else {
        updateShellMutation.mutate(
          { taskId: editingTask.id, data: values as Partial<ShellTask> },
          { onSuccess: () => setModalOpen(false) }
        );
      }
    } else {
      if (taskType === 'spark') {
        createSparkMutation.mutate(values, { onSuccess: () => setModalOpen(false) });
      } else {
        createShellMutation.mutate(values, { onSuccess: () => setModalOpen(false) });
      }
    }
  };

  const handleDelete = (taskId: string) => {
    deleteMutation.mutate(taskId);
  };

  const handleExecute = (taskId: string) => {
    executeMutation.mutate(taskId);
  };

  const handleSearch = (value: string) => {
    setSearch(value);
    setPage(1);
  };

  const handleTypeFilterChange = (type: string | undefined) => {
    setTaskTypeFilter(type);
    setPage(1);
  };

  const createMenuItems = [
    { key: 'spark', label: 'New Spark Task', onClick: handleCreateSpark },
    { key: 'shell', label: 'New Shell Task', onClick: handleCreateShell },
  ];

  // Filter tasks by type for display
  const filteredTasks = data?.items || [];
  const sparkTasks = filteredTasks.filter(t => t.task_type === 'spark') as SparkTask[];

  return (
    <div>
      <div style={{ marginBottom: 16, display: 'flex', justifyContent: 'space-between', gap: 16 }}>
        <Space>
          <Input.Search
            placeholder="Search tasks..."
            allowClear
            enterButton={<SearchOutlined />}
            style={{ width: 300 }}
            onSearch={handleSearch}
          />
          <Tabs
            activeKey={taskTypeFilter || 'all'}
            onChange={(key) => handleTypeFilterChange(key === 'all' ? undefined : key)}
            items={[
              { key: 'all', label: 'All' },
              { key: 'spark', label: 'Spark' },
              { key: 'shell', label: 'Shell' },
            ]}
            size="small"
          />
        </Space>
        <Dropdown menu={{ items: createMenuItems }} placement="bottomRight">
          <Button type="primary" icon={<PlusOutlined />}>
            New Task
          </Button>
        </Dropdown>
      </div>

      <Spin spinning={isLoading}>
        <TaskList
          tasks={filteredTasks}
          loading={isLoading}
          onExecute={handleExecute}
          onEdit={handleEdit}
          onDelete={handleDelete}
        />
      </Spin>

      {data && data.total > pageSize && (
        <div style={{ marginTop: 16, textAlign: 'right' }}>
          <Pagination
            current={page}
            pageSize={pageSize}
            total={data.total}
            showSizeChanger
            showTotal={(total) => `Total ${total} tasks`}
            onChange={(p, ps) => {
              setPage(p);
              setPageSize(ps);
            }}
          />
        </div>
      )}

      <Modal
        title={editingTask ? `Edit ${creatingTaskType === 'spark' ? 'Spark' : 'Shell'} Task` : `Create ${creatingTaskType === 'spark' ? 'Spark' : 'Shell'} Task`}
        open={modalOpen}
        onCancel={() => setModalOpen(false)}
        footer={null}
        width={800}
        destroyOnClose
      >
        <TaskForm
          taskType={creatingTaskType}
          initialValues={editingTask || undefined}
          onSubmit={handleSubmit}
          onCancel={() => setModalOpen(false)}
          loading={createSparkMutation.isPending || createShellMutation.isPending || updateSparkMutation.isPending || updateShellMutation.isPending}
        />
      </Modal>
    </div>
  );
}

export default Tasks;
```

- [ ] **Step 2: 提交**

```bash
git add frontend/src/pages/Tasks.tsx
git commit -m "feat: add task type filter and dropdown create menu to Tasks page"
```

---

## Task 13: 更新 TaskList 组件显示类型标签

**Files:**
- Modify: `frontend/src/components/TaskList/index.tsx`

- [ ] **Step 1: 重构 TaskList 支持通用 Task 类型并添加类型标签列**

完整替换 TaskList 组件：

```tsx
import { Table, Button, Tag, Space, Popconfirm } from 'antd';
import { PlayCircleOutlined, DeleteOutlined, EditOutlined } from '@ant-design/icons';
import type { ColumnsType } from 'antd/es/table';
import type { Task, SparkTask, ShellTask } from '@/types';

interface TaskListProps {
  tasks: Task[];
  loading?: boolean;
  onExecute?: (taskId: string) => void;
  onEdit?: (task: Task) => void;
  onDelete?: (taskId: string) => void;
}

function TaskList({ tasks, loading, onExecute, onEdit, onDelete }: TaskListProps) {
  const isSparkTask = (task: Task): task is SparkTask => task.task_type === 'spark';
  const isShellTask = (task: Task): task is ShellTask => task.task_type === 'shell';

  const columns: ColumnsType<Task> = [
    {
      title: 'Type',
      dataIndex: 'task_type',
      key: 'task_type',
      width: 80,
      render: (type: string) => (
        <Tag color={type === 'spark' ? 'blue' : 'green'}>
          {type.toUpperCase()}
        </Tag>
      ),
    },
    {
      title: 'Name',
      dataIndex: 'name',
      key: 'name',
      render: (text: string) => <strong>{text}</strong>,
    },
    {
      title: 'Image / Command',
      key: 'image_or_command',
      ellipsis: true,
      render: (_: unknown, record: Task) => {
        if (isSparkTask(record)) {
          return <Tag color="default">{record.image}</Tag>;
        }
        if (isShellTask(record)) {
          return <span style={{ fontFamily: 'monospace' }}>{record.command.slice(0, 50)}{record.command.length > 50 ? '...' : ''}</span>;
        }
        return null;
      },
    },
    {
      title: 'Description',
      dataIndex: 'description',
      key: 'description',
      ellipsis: true,
    },
    {
      title: 'Resources / Timeout',
      key: 'resources_or_timeout',
      render: (_: unknown, record: Task) => {
        if (isSparkTask(record)) {
          return (
            <span>
              Driver: {record.driver_config?.cores || 1}c / {record.driver_config?.memory || '512m'}
              <br />
              Executor: {record.executor_config?.instances || 1}x {record.executor_config?.cores || 1}c / {record.executor_config?.memory || '512m'}
            </span>
          );
        }
        if (isShellTask(record)) {
          return <span>Timeout: {record.timeout}s</span>;
        }
        return null;
      },
    },
    {
      title: 'Retry',
      key: 'retry',
      render: (_: unknown, record: Task) => (
        <span>
          {record.retry_count} times / {record.retry_interval}s
        </span>
      ),
    },
    {
      title: 'Actions',
      key: 'actions',
      render: (_: unknown, record: Task) => (
        <Space>
          <Button
            type="primary"
            icon={<PlayCircleOutlined />}
            onClick={() => onExecute?.(record.id)}
            size="small"
          >
            Execute
          </Button>
          <Button
            icon={<EditOutlined />}
            onClick={() => onEdit?.(record)}
            size="small"
          >
            Edit
          </Button>
          <Popconfirm
            title="Delete task?"
            description="Are you sure you want to delete this task?"
            onConfirm={() => onDelete?.(record.id)}
            okText="Yes"
            cancelText="No"
          >
            <Button
              danger
              icon={<DeleteOutlined />}
              size="small"
            />
          </Popconfirm>
        </Space>
      ),
    },
  ];

  return (
    <Table
      columns={columns}
      dataSource={tasks}
      rowKey="id"
      loading={loading}
      pagination={false}
    />
  );
}

export default TaskList;
```

- [ ] **Step 2: 提交**

```bash
git add frontend/src/components/TaskList/index.tsx
git commit -m "feat: add task type tag column and support unified Task type in TaskList"
```

---

## Task 14: 添加前端 Shell 任务 hooks 和 service

**Files:**
- Create: `frontend/src/hooks/useShellTasks.ts`
- Modify: `frontend/src/services/taskService.ts`

- [ ] **Step 1: 更新 taskService 添加 Shell 任务 API（保持向后兼容）**

```typescript
import apiClient from './api';
import type { SparkTask, ShellTask, Task } from '@/types';

export interface TaskListParams {
  page?: number;
  page_size?: number;
  search?: string;
  task_type?: string;  // New filter param
}

export interface TaskListResponse {
  items: Task[];  // Changed from SparkTask[]
  total: number;
  page: number;
  page_size: number;
}

// Spark task interfaces (existing)
export interface TaskCreateRequest {
  name: string;
  description?: string;
  image: string;
  main_class?: string;
  main_application_file?: string;
  arguments?: string[];
  spark_config?: Record<string, unknown>;
  driver_config?: {
    cores?: number;
    memory?: string;
  };
  executor_config?: {
    cores?: number;
    memory?: string;
    instances?: number;
  };
  retry_count?: number;
  retry_interval?: number;
  alert_channels?: string[];
}

export interface TaskUpdateRequest extends Partial<TaskCreateRequest> {
  name?: string;
}

// Shell task interfaces (new)
export interface ShellTaskCreateRequest {
  name: string;
  description?: string;
  command: string;
  working_directory?: string;
  timeout?: number;
  retry_count?: number;
  retry_interval?: number;
  alert_channels?: string[];
}

export interface ShellTaskUpdateRequest extends Partial<ShellTaskCreateRequest> {
  name?: string;
}

export const taskService = {
  // Unified list (updated to support filter)
  async list(params: TaskListParams = {}): Promise<TaskListResponse> {
    const response = await apiClient.get('/tasks', { params });
    return response as TaskListResponse;
  },

  // Unified get (returns polymorphic Task)
  async get(taskId: string): Promise<Task> {
    const response = await apiClient.get(`/tasks/${taskId}`);
    return response as Task;
  },

  // Spark task methods (existing - keep backward compatible)
  async create(data: TaskCreateRequest): Promise<SparkTask> {
    const response = await apiClient.post('/tasks', data);
    return response as SparkTask;
  },

  async update(taskId: string, data: TaskUpdateRequest): Promise<SparkTask> {
    const response = await apiClient.put(`/tasks/${taskId}`, data);
    return response as SparkTask;
  },

  // Shell task methods (new)
  async createShell(data: ShellTaskCreateRequest): Promise<ShellTask> {
    const response = await apiClient.post('/tasks/shell', data);
    return response as ShellTask;
  },

  async getShell(taskId: string): Promise<ShellTask> {
    const response = await apiClient.get(`/tasks/shell/${taskId}`);
    return response as ShellTask;
  },

  async updateShell(taskId: string, data: ShellTaskUpdateRequest): Promise<ShellTask> {
    const response = await apiClient.put(`/tasks/shell/${taskId}`, data);
    return response as ShellTask;
  },

  // Common methods
  async delete(taskId: string): Promise<void> {
    await apiClient.delete(`/tasks/${taskId}`);
  },

  async execute(taskId: string): Promise<unknown> {
    const response = await apiClient.post(`/tasks/${taskId}/execute`);
    return response;
  },
};

export default taskService;
```

- [ ] **Step 2: 创建 useShellTasks hooks**

```typescript
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { message } from 'antd';
import { taskService } from '@/services/taskService';
import type { ShellTaskCreateRequest, ShellTaskUpdateRequest } from '@/services/taskService';

export function useCreateShellTask() {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: (data: ShellTaskCreateRequest) => taskService.createShell(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['tasks'] });
      message.success('Shell task created successfully');
    },
    onError: (error: Error) => {
      message.error(`Failed to create shell task: ${error.message}`);
    },
  });
}

export function useUpdateShellTask() {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: ({ taskId, data }: { taskId: string; data: ShellTaskUpdateRequest }) =>
      taskService.updateShell(taskId, data),
    onSuccess: (_, { taskId }) => {
      queryClient.invalidateQueries({ queryKey: ['tasks'] });
      queryClient.invalidateQueries({ queryKey: ['task', taskId] });
      message.success('Shell task updated successfully');
    },
    onError: (error: Error) => {
      message.error(`Failed to update shell task: ${error.message}`);
    },
  });
}
```

- [ ] **Step 3: 提交**

```bash
git add frontend/src/services/taskService.ts frontend/src/hooks/useShellTasks.ts
git commit -m "feat: add Shell task API methods and hooks to frontend"
```

---

## Task 15: 更新 useTasks hook 支持类型筛选

**Files:**
- Modify: `frontend/src/hooks/useTasks.ts`

- [ ] **Step 1: 更新 useTasks hook 支持类型筛选参数**

修改 useTasks.ts 的 import 和类型：

```typescript
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { message } from 'antd';
import taskService, { type TaskListParams, type TaskCreateRequest, type TaskUpdateRequest } from '@/services/taskService';
import type { SparkTask, Task } from '@/types';  // Updated import

export function useTasks(params: TaskListParams = {}) {
  return useQuery({
    queryKey: ['tasks', params],
    queryFn: () => taskService.list(params),
  });
}

export function useTask(taskId: string | undefined) {
  return useQuery({
    queryKey: ['task', taskId],
    queryFn: () => taskService.get(taskId!),
    enabled: !!taskId,
  });
}

// Spark task hooks (existing - unchanged)
export function useCreateTask() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (data: TaskCreateRequest) => taskService.create(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['tasks'] });
      message.success('Task created successfully');
    },
    onError: (error: Error) => {
      message.error(`Failed to create task: ${error.message}`);
    },
  });
}

export function useUpdateTask() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ taskId, data }: { taskId: string; data: TaskUpdateRequest }) =>
      taskService.update(taskId, data),
    onSuccess: (_, { taskId }) => {
      queryClient.invalidateQueries({ queryKey: ['tasks'] });
      queryClient.invalidateQueries({ queryKey: ['task', taskId] });
      message.success('Task updated successfully');
    },
    onError: (error: Error) => {
      message.error(`Failed to update task: ${error.message}`);
    },
  });
}

// Common hooks (unchanged)
export function useDeleteTask() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (taskId: string) => taskService.delete(taskId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['tasks'] });
      message.success('Task deleted successfully');
    },
    onError: (error: Error) => {
      message.error(`Failed to delete task: ${error.message}`);
    },
  });
}

export function useExecuteTask() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (taskId: string) => taskService.execute(taskId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['executions'] });
      message.success('Task execution started');
    },
    onError: (error: Error) => {
      message.error(`Failed to execute task: ${error.message}`);
    },
  });
}
```

- [ ] **Step 2: 提交**

```bash
git add frontend/src/hooks/useTasks.ts
git commit -m "feat: useTasks hook now supports task_type filter"
```

---

## Task 16: 运行集成测试验证功能

**Files:**
- Test: Backend and Frontend integration

- [ ] **Step 1: 启动后端服务测试**

Run: `cd backend && python -m uvicorn src.main:app --reload`

验证 API 端点：
- `GET /api/tasks?task_type=shell` 返回 Shell 任务列表
- `POST /api/tasks/shell` 创建 Shell 任务
- `POST /api/tasks/{id}/execute` 执行 Shell 任务并返回完整日志

- [ ] **Step 2: 启动前端测试**

Run: `cd frontend && npm run dev`

验证前端功能：
- 任务列表页面显示类型筛选 Tabs
- 新建任务下拉菜单显示 Spark/Shell 选项
- Shell 任务表单显示命令、工作目录、超时字段
- 执行 Shell 任务后在执行历史中查看日志

- [ ] **Step 3: 提交最终验证**

```bash
git status
git add -A
git commit -m "test: verify shell task feature integration"
```

---

## Task 17: 功能完成提交

**Files:**
- All modified files

- [ ] **Step 1: 确认所有更改已提交**

Run: `git status`
Expected: clean working tree

- [ ] **Step 2: 最终提交（如有遗漏）**

```bash
git add -A
git commit -m "feat: complete shell task support implementation"
```