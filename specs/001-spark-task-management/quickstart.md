# 快速启动指南: Spark 任务管理应用

**日期**: 2026-04-09
**功能分支**: 001-spark-task-management

## 概述

本指南帮助开发者快速搭建 Spark 任务管理应用的开发环境，并运行一个简单的示例任务。

---

## 前置条件

### 必需环境

| 组件 | 版本要求 | 用途 |
|------|----------|------|
| Python | 3.11+ | 后端运行环境 |
| Node.js | 18+ | 前端运行环境 |
| Docker | 24+ | 容器化部署 |
| PostgreSQL | 15+ | 数据存储 |
| kubectl | 1.28+ | Kubernetes 命令行工具 |

### 外部依赖

| 组件 | 说明 |
|------|------|
| Kubernetes 集群 | 已部署 Spark-on-K8s-Operator |
| Spark History Server | 历史任务监控（可选） |
| OpenAI API Key | AI 分析功能 |

---

## 环境搭建

### 1. 克隆代码

```bash
git clone <repository-url>
cd spark-web-platform
```

### 2. 后端设置

```bash
# 创建虚拟环境
cd backend
python -m venv .venv
source .venv/bin/activate  # Linux/Mac
# 或 .venv\Scripts\activate  # Windows

# 安装依赖
pip install -r requirements.txt

# 配置环境变量
cp .env.example .env
# 编辑 .env 文件，填写以下配置：
# DATABASE_URL=postgresql://user:pass@localhost:5432/spark_platform
# KUBECONFIG=/path/to/kubeconfig  # 本地开发
# OPENAI_API_KEY=sk-xxx
```

### 3. 数据库初始化

```bash
# 运行数据库迁移
alembic upgrade head
```

### 4. 前端设置

```bash
cd ../frontend

# 安装依赖
npm install

# 配置环境变量
cp .env.example .env.local
# 编辑 .env.local：
# VITE_API_BASE_URL=http://localhost:8000/api/v1
```

---

## 启动服务

### 开发模式

**启动后端**:

```bash
cd backend
source .venv/bin/activate
uvicorn src.main:app --reload --host 0.0.0.0 --port 8000
```

**启动前端**:

```bash
cd frontend
npm run dev
```

访问 http://localhost:5173 打开 Web 界面。

### Docker Compose 模式

```bash
docker-compose up -d
```

访问 http://localhost:8080 打开 Web 界面。

---

## 快速示例

### 示例 1: 创建并执行一个简单的 Spark Pi 任务

#### 1. 创建任务

通过 API 创建任务：

```bash
curl -X POST http://localhost:8000/api/v1/tasks \
  -H "Content-Type: application/json" \
  -d '{
    "name": "spark-pi-example",
    "description": "计算 Pi 的示例任务",
    "image": "spark:3.4.0",
    "main_class": "org.apache.spark.examples.SparkPi",
    "spark_config": {
      "spark.kubernetes.namespace": "spark"
    },
    "driver_config": {
      "cores": 1,
      "memory": "512m"
    },
    "executor_config": {
      "cores": 1,
      "memory": "512m",
      "instances": 2
    }
  }'
```

返回示例：

```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "name": "spark-pi-example",
  "status": "created"
}
```

#### 2. 执行任务

```bash
curl -X POST http://localhost:8000/api/v1/tasks/550e8400-e29b-41d4-a716-446655440000/execute
```

返回执行记录 ID：

```json
{
  "id": "660e8400-e29b-41d4-a716-446655440001",
  "status": "SUBMITTED",
  "spark_app_id": "spark-pi-example-1704067200"
}
```

#### 3. 查看执行状态

```bash
curl http://localhost:8000/api/v1/executions/660e8400-e29b-41d4-a716-446655440001
```

#### 4. 查看日志

```bash
curl http://localhost:8000/api/v1/executions/660e8400-e29b-41d4-a716-446655440001/logs
```

### 示例 2: 创建工作流

#### 1. 创建两个任务

```bash
# 任务 1: 数据准备
curl -X POST http://localhost:8000/api/v1/tasks \
  -H "Content-Type: application/json" \
  -d '{
    "name": "data-preparation",
    "image": "my-spark-app:latest",
    "main_application_file": "local:///app/prepare.py"
  }'

# 任务 2: 数据处理
curl -X POST http://localhost:8000/api/v1/tasks \
  -H "Content-Type: application/json" \
  -d '{
    "name": "data-processing",
    "image": "my-spark-app:latest",
    "main_application_file": "local:///app/process.py"
  }'
```

#### 2. 创建工作流

```bash
curl -X POST http://localhost:8000/api/v1/workflows \
  -H "Content-Type: application/json" \
  -d '{
    "name": "etl-pipeline",
    "description": "ETL 数据处理管道",
    "failure_policy": "stop",
    "tasks": {
      "nodes": [
        {"id": "task-id-1", "position": {"x": 100, "y": 100}},
        {"id": "task-id-2", "position": {"x": 300, "y": 100}}
      ],
      "edges": [
        {"source": "task-id-1", "target": "task-id-2"}
      ]
    }
  }'
```

### 示例 3: 配置定时执行

```bash
# 为任务配置每天凌晨 2 点执行
curl -X POST http://localhost:8000/api/v1/schedules \
  -H "Content-Type: application/json" \
  -d '{
    "target_id": "550e8400-e29b-41d4-a716-446655440000",
    "target_type": "task",
    "cron_expression": "0 2 * * *"
  }'
```

### 示例 4: 配置告警

```bash
# 添加企业微信告警
curl -X POST http://localhost:8000/api/v1/alerts \
  -H "Content-Type: application/json" \
  -d '{
    "name": "团队告警群",
    "type": "wecom",
    "config": {
      "webhook_url": "https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=xxx"
    }
  }'

# 验证告警渠道
curl -X POST http://localhost:8000/api/v1/alerts/{alert_id}/verify
```

---

## Web 界面操作

### 任务管理页面

1. 访问 http://localhost:5173/tasks
2. 点击"新建任务"按钮
3. 填写任务配置表单
4. 点击"创建"保存
5. 在任务列表中点击"执行"

### 工作流编辑器

1. 访问 http://localhost:5173/workflows
2. 点击"新建工作流"
3. 从左侧面板拖拽任务节点到画布
4. 连接节点定义执行顺序
5. 保存并执行

### 执行历史

1. 访问 http://localhost:5173/history
2. 查看所有执行记录
3. 点击记录查看详情和日志
4. 可访问 WebUI 链接

---

## 常见问题

### Q: 任务执行失败，如何排查？

1. 检查执行记录的 `error_message` 字段
2. 查看详细日志
3. 检查 Kubernetes 中 SparkApplication 资源状态：
   ```bash
   kubectl get sparkapplication -n spark
   kubectl describe sparkapplication <app-name> -n spark
   ```
4. 检查 Driver Pod 日志：
   ```bash
   kubectl logs <driver-pod-name> -n spark
   ```

### Q: 如何更新任务配置？

任务配置更新后，新的执行将使用新配置。正在运行的任务不受影响。

### Q: 如何查看 Spark WebUI？

在执行记录详情页点击"实时 WebUI"链接。历史任务点击"History WebUI"。

### Q: AI 分析报告在哪里查看？

执行完成后，AI 分析自动触发。在执行详情页查看分析报告。

---

## 下一步

- 阅读 [API 文档](./contracts/api.yaml) 了解完整 API
- 阅读 [数据模型](./data-model.md) 了解数据结构
- 阅读 [技术研究报告](./research.md) 了解技术决策

---

## 开发命令速查

```bash
# 后端开发
cd backend
source .venv/bin/activate
uvicorn src.main:app --reload

# 前端开发
cd frontend
npm run dev

# 运行测试
cd backend
pytest

cd frontend
npm run test

# 代码格式化
cd backend
black src tests
isort src tests

cd frontend
npm run lint
npm run format

# 数据库迁移
alembic revision --autogenerate -m "description"
alembic upgrade head
```