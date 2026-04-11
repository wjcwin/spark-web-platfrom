# 实现计划: Spark 任务管理应用

**分支**: `001-spark-task-management` | **日期**: 2026-04-09 | **规范**: [spec.md](./spec.md)
**输入**: 功能规范来自 `/specs/001-spark-task-management/spec.md`

## 概要

构建一个 Spark 任务管理 Web 平台，支持 Spark-on-K8s-Operator 方式提交任务，提供代码管理、任务配置、工作流编排、定时调度、历史日志查看、告警通知、WebUI 访问、AI 智能分析、失败重试等功能。采用前后端分离架构，后端使用 Python FastAPI 提供 REST API，前端使用 React 构建管理界面，通过 Kubernetes API 与 Spark-on-K8s-Operator 交互。

## 技术上下文

**语言/版本**: Python 3.11（后端）、TypeScript 5.x（前端）
**主要依赖**: FastAPI（后端 REST API）、React 18（前端 UI）、Kubernetes Python Client（K8s 交互）、OpenAI SDK（AI 分析）
**存储**: PostgreSQL（任务配置、执行记录、告警配置等）
**测试**: pytest（后端）、Vitest（前端）
**目标平台**: Linux 服务器（Docker 容器化部署）
**项目类型**: web-service（前后端分离 Web 应用）
**性能目标**: 支持 50 个并发 Spark 任务，状态更新延迟 <10秒，API 响应 <500ms
**约束**: 与 Kubernetes 集成需网络可达，OpenAI API 需外网访问
**规模/范围**: 管理 100+ Spark 任务配置，支持 10+ 任务的工作流

## 宪法检查

*门禁: Phase 0 研究前必须通过。Phase 1 设计后需重新检查。*

### 一、模块化优先 ✅

| 检查项 | 状态 | 说明 |
|--------|------|------|
| 清晰边界 | ✅ | 前后端分离，API 层清晰定义 |
| 独立可测试 | ✅ | 单元测试 + 集成测试 + 契约测试 |
| 有文档 | ✅ | API 文档（OpenAPI 规范）、使用示例 |
| 可复用 | ✅ | 核心服务模块化设计 |

### 二、API 稳定性 ✅

| 检查项 | 状态 | 说明 |
|--------|------|------|
| 语义版本控制 | ✅ | REST API 将采用 v1 版本前缀 |
| 契约文档化 | ✅ | OpenAPI 规范定义所有端点 |
| 向后兼容 | ✅ | 主版本内保持兼容 |
| 弃用通知 | ✅ | 30 天缓冲期 |

### 三、测试覆盖（强制） ✅

| 检查项 | 状态 | 说明 |
|--------|------|------|
| 单元测试 | 📋 待实现 | 业务逻辑和工具函数 |
| 集成测试 | 📋 待实现 | API 端点和 K8s 交互 |
| 契约测试 | 📋 待实现 | 外部服务集成（K8s、OpenAI） |
| 覆盖率验证 | 📋 待实现 | pytest-cov 配置 |

### 四、安全优先 ✅

| 检查项 | 状态 | 说明 |
|--------|------|------|
| 输入验证 | ✅ | FastAPI Pydantic 模型验证 |
| 输出编码 | ✅ | JSON 序列化，防止注入 |
| 审计日志 | 📋 待实现 | 安全敏感操作记录 |
| 密钥管理 | ✅ | 环境变量 + Secrets 管理 |
| 认证 | ⚠️ 跳过 | 内部工具，无认证需求（已澄清） |

### 五、性能意识 ✅

| 检查项 | 状态 | 说明 |
|--------|------|------|
| 数据库索引 | 📋 待实现 | 查询优化设计 |
| 分页支持 | ✅ | 执行记录列表分页 |
| 异步处理 | ✅ | 任务提交、AI 分析异步执行 |
| 响应时间目标 | ✅ | SC-004 定义 10秒状态更新 |

**门禁结果**: ✅ 通过，可进入 Phase 0

## 项目结构

### 文档（此功能）

```text
specs/001-spark-task-management/
├── plan.md              # 本文件
├── research.md          # Phase 0 研究输出
├── data-model.md        # Phase 1 数据模型
├── quickstart.md        # Phase 1 快速启动指南
├── contracts/           # Phase 1 API 契约
│   └── api.yaml         # OpenAPI 规范
└── tasks.md             # Phase 2 任务列表（/speckit.tasks 生成）
```

### 源代码（仓库根目录）

```text
backend/
├── src/
│   ├── models/          # 数据模型（SparkTask, Workflow, ExecutionRecord 等）
│   ├── services/        # 业务服务（TaskService, WorkflowService, SchedulerService 等）
│   ├── api/             # REST API 端点
│   │   ├── tasks.py     # 任务管理 API
│   │   ├── workflows.py # 工作流管理 API
│   │   ├── executions.py # 执行记录 API
│   │   ├── alerts.py    # 告警配置 API
│   │   └── ai.py        # AI 分析 API
│   ├── integrations/    # 外部集成
│   │   ├── k8s.py       # Kubernetes/Spark-on-K8s-Operator 交互
│   │   ├── git.py       # Git 仓库操作
│   │   ├── alerting.py  # 告警发送（邮箱、群机器人）
│   │   └── openai.py    # OpenAI AI 分析
│   └── lib/             # 工具库
│   ├── config.py        # 配置管理
│   └── logging.py       # 日志配置
└── tests/
│   ├── unit/
│   ├── integration/
│   └── contract/

frontend/
├── src/
│   ├── components/      # React 组件
│   │   ├── TaskList/    # 任务列表
│   │   ├── TaskForm/    # 任务创建/编辑表单
│   │   ├── WorkflowEditor/ # 工作流编辑器
│   │   ├── ExecutionHistory/ # 执行历史
│   │   ├── LogViewer/   # 日志查看器
│   │   ├── AlertConfig/ # 告警配置
│   │   └── AIAnalysis/  # AI 分析报告
│   ├── pages/           # 页面
│   │   ├── Tasks.tsx    # 任务管理页
│   │   ├── Workflows.tsx # 工作流管理页
│   │   ├── History.tsx  # 历史记录页
│   │   ├── Alerts.tsx   # 告警配置页
│   │   └── CodeManage.tsx # 代码管理页
│   ├── services/        # API 调用服务
│   └── hooks/           # React Hooks
└── tests/
│   ├── components/
│   └── integration/
```

**结构决策**: 采用 Web 应用结构（Option 2），前后端分离。后端 Python FastAPI 提供 REST API 服务，前端 React 构建管理界面。选择理由：
- 前后端分离便于独立开发和部署
- FastAPI 性能优秀，支持异步，适合 Kubernetes 集成场景
- React生态成熟，组件库丰富，适合复杂管理界面

## 复杂性追踪

> **仅在宪法检查有违规需要说明时填写**

| 违规项 | 为何需要 | 拒绝更简单替代方案的原因 |
|--------|----------|--------------------------|
| 无认证跳过 | 内部工具场景 | 用户已澄清为内部工具，无多用户需求 |

## Phase 0: 研究与决策

### 研究任务

以下技术决策需要研究确认：

1. **Spark-on-K8s-Operator 集成方式**: 研究 Kubernetes Python Client 与 Spark-on-K8s-Operator 的交互模式，确定提交 SparkApplication 资源的最佳实践
2. **定时调度实现**: 研究 Python 定时调度库选择（APScheduler vs Celery Beat），确定适合 Cron 表达式解析和任务触发的方式
3. **Git 仓库操作**: 研究 GitPython 库使用方式，确定分支选择、克隆、构建触发流程
4. **日志收集方案**: 研究 Spark-on-K8s 日志收集方式，确定如何获取执行日志存储到平台
5. **WebUI 代理**: 研究 Spark WebUI 和 History Server 的访问代理方案

### 研究输出

详见 [research.md](./research.md)