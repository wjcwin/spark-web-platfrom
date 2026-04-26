# Spark Task Management Platform

一个用于管理 Spark-on-K8s 任务的全功能 Web 平台，提供代码管理、任务配置、工作流编排、定时调度、历史日志查看、告警通知、WebUI 访问、AI 智能分析、失败重试等功能。

## 项目概述

本平台采用前后端分离架构：
- **后端**: Python FastAPI REST API，通过 Kubernetes API 与 Spark-on-K8s-Operator 交互
- **前端**: React 18 管理界面，使用 Ant Design 组件库

### 核心功能

| 功能模块 | 说明 |
|---------|------|
| Spark 任务管理 | 创建、配置、执行 Spark 任务，提交到 Kubernetes 集群 |
| 工作流编排 | 组合多个任务，定义执行依赖关系，可视化编辑 |
| 定时调度 | Cron 表达式配置，自动触发任务/工作流执行 |
| 执行历史与日志 | 查看执行记录、状态、详细日志内容 |
| 代码管理 | Git 仓库连接、分支选择、触发代码打包构建 |
| 告警通知 | 邮箱、企业微信、钉钉、飞书群机器人告警配置 |
| Spark WebUI | 实时 WebUI 和 History WebUI 访问代理 |
| 失败重试与终止 | 自动重试策略配置，手动终止正在执行的任务 |
| AI 智能分析 | OpenAI 集成，自动分析执行日志和历史趋势 |

## 技术栈

### 后端
- Python 3.11+
- FastAPI (REST API)
- SQLAlchemy 2.0 (ORM) 
- PostgreSQL 15 (数据库)
- Kubernetes Python Client (K8s 交互)
- APScheduler (定时调度)
- OpenAI SDK (AI 分析)

### 前端
- React 18
- TypeScript 5.x
- Vite 5 (构建工具)
- Ant Design 5 (UI 组件库)
- ReactFlow (工作流可视化编辑)
- TanStack Query (数据请求)
- Zustand (状态管理)

## 项目结构

```
spark-web-platform/
├── backend/                    # 后端代码
│   ├── src/
│   │   ├── api/               # REST API 端点
│   │   ├── services/          # 业务逻辑服务
│   │   ├── models/            # 数据模型定义
│   │   ├── integrations/      # 外部系统集成 (K8s, Git, OpenAI)
│   │   └── lib/               # 工具库 (配置, 日志, 数据库)
│   │   └── main.py            # 应用入口
│   ├── tests/                 # 测试代码
│   └── pyproject.toml         # 项目配置
├── frontend/                   # 前端代码
│   ├── src/
│   │   ├── components/        # React 组件
│   │   ├── pages/             # 页面
│   │   ├── services/          # API 调用服务
│   │   ├── hooks/             # React Hooks
│   │   └── App.tsx            # 应用入口
│   ├── tests/                 # 测试代码
│   └── package.json           # 项目配置
├── specs/                      # 功能规范文档
│   └── 001-spark-task-management/
│       ├── spec.md            # 功能规范
│       ├── plan.md            # 实现计划
│       ├── quickstart.md      # 快速启动指南
│       └── contracts/         # API 契约
├── docker-compose.yml          # Docker 部署配置
└── README.md                   # 本文件
```

## 快速开始

### 前置条件

| 组件 | 版本要求 | 用途 |
|------|----------|------|
| Python | 3.11+ | 后端运行环境 |
| Node.js | 18+ | 前端运行环境 |
| Docker | 24+ | 容器化部署 (可选) |
| PostgreSQL | 15+ | 数据存储 |
| kubectl | 1.28+ | Kubernetes 命令行工具 |

**外部依赖**:
- Kubernetes 集群 (已部署 Spark-on-K8s-Operator)
- Spark History Server (可选)
- OpenAI API Key (AI 分析功能)

### 本地开发环境

#### 1. 后端设置

```bash
cd backend

# 创建虚拟环境
python -m venv .venv
source .venv/bin/activate  # Linux/Mac
# 或 .venv\Scripts\activate  # Windows

# 安装依赖
pip install -e ".[dev]"

# 配置环境变量
export DATABASE_URL="postgresql://user:pass@localhost:5432/spark_platform"
export KUBE_NAMESPACE="spark"
export OPENAI_API_KEY="sk-xxx"

# 数据库迁移
alembic upgrade head

# 启动服务
uvicorn src.main:app --reload --host 0.0.0.0 --port 8000
```

#### 2. 前端设置

```bash
cd frontend

# 安装依赖
npm install

# 配置环境变量
echo "VITE_API_BASE_URL=http://localhost:8000/api/v1" > .env.local

# 启动开发服务器
npm run dev
```

访问 http://localhost:5173 打开 Web 界面。

### Docker Compose 部署

```bash
# 启动所有服务
docker-compose up -d

# 访问
# - 前端: http://localhost:80
# - 后端 API: http://localhost:8000
# - API 文档: http://localhost:8000/docs
```

## 开发命令

### 后端

```bash
# 运行开发服务器
uvicorn src.main:app --reload

# 运行测试
pytest

# 测试覆盖率
pytest --cov=src --cov-report=html

# 代码格式化
ruff check src tests
black src tests
isort src tests

# 类型检查
mypy src

# 数据库迁移
alembic revision --autogenerate -m "description"
alembic upgrade head
```

### 前端

```bash
# 运行开发服务器
npm run dev

# 构建生产版本
npm run build

# 运行测试
npm run test

# 测试覆盖率
npm run test:coverage

# 代码检查
npm run lint

# 格式化
npm run format
```

## API 文档

启动后端服务后访问:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

详细的 API 契约定义见 `specs/001-spark-task-management/contracts/api.yaml`

## 使用示例

### 创建并执行 Spark 任务

```bash
# 创建任务
curl -X POST http://localhost:8000/api/v1/tasks \
  -H "Content-Type: application/json" \
  -d '{
    "name": "spark-pi-example",
    "image": "spark:3.4.0",
    "main_class": "org.apache.spark.examples.SparkPi",
    "driver_config": {"cores": 1, "memory": "512m"},
    "executor_config": {"cores": 1, "memory": "512m", "instances": 2}
  }'

# 执行任务
curl -X POST http://localhost:8000/api/v1/tasks/{task_id}/execute

# 查看执行状态
curl http://localhost:8000/api/v1/executions/{execution_id}

# 查看日志
curl http://localhost:8000/api/v1/executions/{execution_id}/logs
```

更多示例见 [quickstart.md](specs/001-spark-task-management/quickstart.md)

## 配置说明

### 后端环境变量

| 变量 | 说明 | 默认值 |
|------|------|--------|
| DATABASE_URL | PostgreSQL 连接字符串 | - |
| KUBE_NAMESPACE | Kubernetes 命名空间 | spark |
| OPENAI_API_KEY | OpenAI API 密钥 | - |
| LOG_LEVEL | 日志级别 | INFO |

### 前端环境变量

| 变量 | 说明 | 默认值 |
|------|------|--------|
| VITE_API_BASE_URL | 后端 API 地址 | http://localhost:8000/api/v1 |

## 文档

- [功能规范](specs/001-spark-task-management/spec.md) - 详细功能需求和用户故事
- [实现计划](specs/001-spark-task-management/plan.md) - 技术架构和开发计划
- [快速启动指南](specs/001-spark-task-management/quickstart.md) - 详细操作示例
- [数据模型](specs/001-spark-task-management/data-model.md) - 数据库结构设计
- [技术研究](specs/001-spark-task-management/research.md) - 技术决策分析

## License

MIT