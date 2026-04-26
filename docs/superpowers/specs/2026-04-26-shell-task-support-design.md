# Shell 命令任务支持设计文档

**创建日期**：2026-04-26
**作者**：Claude Code
**状态**：待实现

## 1. 背景

当前 Spark 任务管理平台仅支持 Spark-on-K8s 任务类型。用户希望扩展平台能力，支持执行通用 shell 命令作为任务，用于系统维护、数据处理脚本执行等场景。

## 2. 设计目标

- 在后端服务器上直接执行 shell 命令（非 Kubernetes Pod）
- 支持任意合法的 shell 命令，无安全限制（适合内部团队使用）
- 同步执行模式，命令完成后返回完整日志输出
- 命令静态执行，无需参数化或环境变量注入
- 与现有 Spark 任务共用执行记录、日志、告警等基础设施

## 3. 数据模型设计

### 3.1 抽象基类 BaseTask

```python
class BaseTask:
    id: UUID          # 主键
    name: str         # 任务名称
    description: str | None  # 任务描述
    task_type: str    # 任务类型枚举：'spark' | 'shell'
    retry_count: int  # 重试次数
    retry_interval: int  # 重试间隔（秒）
    alert_channels: list[str]  # 告警通道列表
    created_at: datetime
    updated_at: datetime
```

### 3.2 SparkTask（继承 BaseTask）

保持现有字段：
- `image`: Spark 镜像
- `main_class`: 主类
- `main_application_file`: 主应用文件
- `arguments`: 参数列表
- `spark_config` / `driver_config` / `executor_config`: Spark 配置

### 3.3 ShellTask（继承 BaseTask）

新增字段：
- `command`: str - shell 命令字符串（必填）
- `working_directory`: str | None - 工作目录（可选，默认为后端服务运行目录，即 `backend/` 目录）
- `timeout`: int - 执行超时时间（秒，默认 300）

### 3.4 ExecutionRecord 修改

新增字段：
- `task_type`: str - 区分执行记录来源（'spark' | 'shell'）

保持原有字段：
- `task_id`: 关联任务 ID
- `status`: 执行状态
- `start_time` / `end_time`: 时间戳
- `logs`: 执行日志

## 4. 后端服务架构

### 4.1 任务服务层

**BaseTaskService（抽象基类）**
- 提供通用的任务 CRUD 操作接口
- 定义抽象方法 `execute()` 由子类实现

**SparkTaskService（继承 BaseTaskService）**
- 处理 Spark 任务特有的创建、配置验证
- 实现 `execute()`：提交 SparkApplication 到 Kubernetes

**ShellTaskService（继承 BaseTaskService）**
- 处理 Shell 任务特有的创建、配置验证
- 实现 `execute()`：调用 ShellExecutor 执行命令

### 4.2 执行服务层

**ShellExecutor**
- 使用 `asyncio.create_subprocess_shell` 执行命令
- 捕获 stdout 和 stderr 输出
- 支持超时控制（`asyncio.wait_for`）
- 处理进程异常和退出码
- 返回执行状态和完整日志

**ExecutionService（保持统一）**
- 根据 `task_type` 分发到 SparkTaskService 或 ShellTaskService
- 复用现有的重试机制（RetryService）
- 复用现有的告警机制（AlertService）

### 4.3 API 层

**统一任务 API**
- `GET /api/tasks`: 获取所有任务列表（支持 `task_type` 筛选参数）
- `GET /api/tasks/{task_id}`: 获取单个任务详情

**类型专用 API**
- `POST /api/tasks/spark`: 创建 Spark 任务
- `POST /api/tasks/shell`: 创建 Shell 任务
- `PUT /api/tasks/spark/{task_id}`: 更新 Spark 任务
- `PUT /api/tasks/shell/{task_id}`: 更新 Shell 任务
- `DELETE /api/tasks/{task_id}`: 删除任务（统一）

**执行 API（保持现有）**
- `POST /api/executions`: 执行任务（根据 task_id 自动识别类型）
- `GET /api/executions/{execution_id}/logs`: 获取执行日志

## 5. 前端界面设计

### 5.1 任务列表页面

**新增功能**
- 任务类型筛选：Tab 或下拉筛选器，选项为 `All` / `Spark` / `Shell`
- 任务列表表格新增 `类型` 列，显示任务类型标签（颜色区分）
- 新建任务按钮改为下拉菜单：`新建 Spark 任务` / `新建 Shell 任务`

### 5.2 任务表单组件

**统一 TaskForm 组件**
- 通过 `taskType` 属性区分表单类型
- 条件渲染不同字段区块

**公共字段区块（所有类型）**
- 任务名称（必填）
- 描述（可选）
- 重试次数（数字输入，默认 0）
- 重试间隔（数字输入，默认 60 秒）
- 告警通道（多选下拉）

**Spark 类型特定字段**
- 镜像（必填）
- 主类（必填）
- 主应用文件（必填）
- 参数列表
- Spark/Driver/Executor 配置（JSON 编辑器）

**Shell 类型特定字段**
- Shell 命令（必填，多行文本输入框）
- 工作目录（可选，默认为后端服务运行目录）
- 超时时间（数字输入，默认 300 秒）

### 5.3 执行历史和日志

- 执行记录表格新增任务类型列
- 日志查看器保持现有设计，兼容两种任务类型日志格式

## 6. 错误处理设计

### 6.1 Shell 任务执行错误

| 错误场景 | 处理方式 |
|---------|---------|
| 命令执行失败（非零退出码） | 记录失败状态，捕获 stderr 作为错误日志 |
| 执行超时 | 终止进程，记录超时状态，日志记录超时信息 |
| 进程异常（启动失败） | 捕获异常，记录失败状态，日志记录异常信息 |
| 工作目录不存在 | 执行前验证，不存在则提前报错 |

### 6.2 重试机制

- 复用现有 `RetryService`，Shell 任务失败时按配置自动重试
- 每次重试生成新的执行记录，关联同一任务

### 6.3 告警通知

- 复用现有告警通道机制，Shell 任务最终失败时触发告警

## 7. 测试策略

### 7.1 后端测试

**ShellTaskService 单元测试**
- 测试 CRUD 操作
- 测试命令执行成功/失败/超时场景
- 测试工作目录验证

**ShellExecutor 单元测试**
- 测试 stdout/stderr 捕获
- 测试超时终止逻辑
- 测试异常处理

**ExecutionService 集成测试**
- 测试任务类型路由
- 测试重试逻辑

### 7.2 前端测试

**TaskForm 组件测试**
- 测试 Spark 类型字段渲染
- 测试 Shell 类型字段渲染
- 测试公共字段验证规则

**任务列表页面测试**
- 测试任务类型筛选功能
- 测试新建任务下拉菜单

## 8. 实现顺序建议

1. 数据模型：创建 BaseTask 抽象基类，重构 SparkTask 继承，创建 ShellTask 模型
2. 后端服务：实现 ShellTaskService 和 ShellExecutor
3. API 层：新增 Shell 任务 CRUD API，修改统一任务列表 API
4. 前端组件：重构 TaskForm 为统一组件，新增 Shell 类型字段区块
5. 前端页面：修改任务列表页面，新增类型筛选和类型列
6. 测试：编写单元测试和组件测试

## 9. 技术栈

- **后端**：Python 3.11+, SQLAlchemy (Joined Table Inheritance 多表继承), asyncio subprocess
- **前端**：React, TypeScript, Ant Design
- **数据库**：PostgreSQL（保持现有）

**SQLAlchemy 多表继承实现说明**：
使用 SQLAlchemy 的 Joined Table Inheritance 模式：
- `base_tasks` 表存储公共字段
- `spark_tasks` 表存储 Spark 特有字段，外键关联 `base_tasks.id`
- `shell_tasks` 表存储 Shell 特有字段，外键关联 `base_tasks.id`
- 查询时 SQLAlchemy 自动 JOIN 返回完整对象