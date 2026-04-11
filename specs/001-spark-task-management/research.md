# 技术研究报告: Spark 任务管理应用

**日期**: 2026-04-09
**功能分支**: 001-spark-task-management

## 研究概要

本文档记录 Spark 任务管理应用关键技术决策的研究结果，涵盖 Spark-on-K8s-Operator 集成、定时调度、Git 操作、日志收集和 WebUI 代理等核心模块。

---

## 1. Spark-on-K8s-Operator 集成

### 决策

使用 Kubernetes Python Client 通过自定义资源（CRD）方式提交和管理 SparkApplication 资源。

### 理由

- Spark-on-K8s-Operator 是官方推荐的 Kubernetes 原生 Spark 运行方式
- 通过 CRD 提交 SparkApplication 资源，支持声明式配置
- Python Client 可直接操作 K8s API，无需额外 CLI 依赖
- 支持状态监控、日志获取、资源清理等完整生命周期管理

### 技术方案

```python
# 使用 kubernetes 客户端提交 SparkApplication
from kubernetes import client, config

# 加载 K8s 配置（集群内使用 service account，本地使用 kubeconfig）
config.load_kube_config()  # 或 config.load_incluster_config()

# 定义 SparkApplication CRD
spark_app = {
    "apiVersion": "sparkoperator.k8s.io/v1beta2",
    "kind": "SparkApplication",
    "metadata": {"name": "task-name", "namespace": "spark"},
    "spec": {
        "type": "Python",
        "mode": "cluster",
        "image": "spark:3.4.0",
        "mainApplicationFile": "local:///app/main.py",
        "sparkVersion": "3.4.0",
        "driver": {"cores": 1, "memory": "512m"},
        "executor": {"cores": 1, "memory": "512m", "instances": 2}
    }
}

# 创建自定义资源
custom_api = client.CustomObjectsApi()
custom_api.create_namespaced_custom_object(
    group="sparkoperator.k8s.io",
    version="v1beta2",
    namespace="spark",
    plural="sparkapplications",
    body=spark_app
)
```

### 状态监控

- 通过 `get_namespaced_custom_object_status` 获取 SparkApplication 状态
- 状态字段: `applicationState.state` (SUBMITTED, RUNNING, COMPLETED, FAILED)
- WebUI 地址: `driver.uiAddress` 或通过 Service 访问

### 备选方案

| 方案 | 优点 | 缺点 | 为何拒绝 |
|------|------|------|----------|
| spark-submit CLI | 官方标准方式 | 需要 CLI 环境，不适合 Web 服务 | 非云原生，难以程序化管理 |
| Spark REST API | 直接提交 | 需要 Spark Standalone 或 Mesos | 与 K8s Operator 不兼容 |
| Airflow SparkSubmitOperator | 集成成熟 | 引入 Airflow 依赖 | 过重，与工作流功能重复 |

---

## 2. 定时调度实现

### 决策

使用 APScheduler 库实现定时调度，配合 Cron 表达式解析。

### 理由

- APScheduler 是 Python 最成熟的调度库
- 原生支持 Cron 表达式
- 轻量级，易于集成到 FastAPI 应用
- 支持持久化存储（PostgreSQL）
- 支持动态添加/删除/暂停任务

### 技术方案

```python
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.jobstores.sqlalchemy import SQLAlchemyJobStore
from apscheduler.executors.pool import ThreadPoolExecutor

# 配置调度器
jobstores = {
    'default': SQLAlchemyJobStore(url='postgresql://user:pass@host/db')
}
executors = {
    'default': ThreadPoolExecutor(20)
}
scheduler = AsyncIOScheduler(jobstores=jobstores, executors=executors)

# 添加 Cron 任务
scheduler.add_job(
    func=trigger_spark_task,
    trigger='cron',
    id='task-123',
    args=['task-123'],
    **parse_cron_expression('0 2 * * *')  # 每天凌晨2点
)

# 启动调度器
scheduler.start()
```

### Cron 表达式解析

使用 `croniter` 库验证和解析 Cron 表达式，计算下次执行时间：

```python
from croniter import croniter
from datetime import datetime

# 验证表达式
cron = croniter('0 2 * * *', datetime.now())
next_run = cron.get_next(datetime)  # 下次执行时间
```

### 备选方案

| 方案 | 优点 | 缺点 | 为何拒绝 |
|------|------|------|----------|
| Celery Beat | 功能强大，分布式 | 需要 Redis/RabbitMQ，过重 | 单体应用不需要分布式调度 |
| 系统定时任务(cron) | 简单可靠 | 不易动态管理，无持久化 | 不适合 Web 应用动态配置 |
| 自实现调度循环 | 无依赖 | 功能不完整，可靠性差 | 重复造轮子 |

---

## 3. Git 仓库操作

### 决策

使用 GitPython 库进行 Git 仓库克隆、分支选择和代码操作。

### 理由

- GitPython 是 Python 最成熟的 Git 操作库
- 支持克隆、分支切换、提交历史查看
- 支持用户名密码认证
- 易于集成，API 简洁

### 技术方案

```python
import git
from git import Repo

# 克隆仓库（用户名密码认证）
repo = Repo.clone_from(
    url='https://github.com/user/repo.git',
    to_path='/tmp/repo',
    auth=git.Repo.auth.UsernamePasswordAuth('username', 'password')
)

# 切换分支
repo.git.checkout('feature-branch')

# 获取分支列表
branches = [b.name for b in repo.branches]

# 获取最新提交
latest_commit = repo.head.commit
```

### 构建触发

克隆代码后，通过调用外部构建系统（如 Kaniko、Buildah）或 CI/CD 系统触发镜像构建：

```python
# 示例：调用 Kaniko 构建
import subprocess

def build_image(repo_path: str, image_name: str, dockerfile: str = 'Dockerfile'):
    result = subprocess.run([
        '/kaniko/executor',
        '--dockerfile', dockerfile,
        '--context', repo_path,
        '--destination', image_name
    ], capture_output=True)
    return result.returncode == 0
```

### 备选方案

| 方案 | 优点 | 缺点 | 为何拒绝 |
|------|------|------|----------|
| Git CLI + subprocess | 直接可靠 | 需要系统安装 Git | GitPython 封装更好 |
| PyGit2 | 性能更好 | libgit2 依赖复杂 | 安装配置困难 |
| GitHub/GitLab API | 无需本地 Git | 仅支持特定平台 | 需要支持多种 Git 托管 |

---

## 4. 日志收集方案

### 决策

使用 Kubernetes API 获取 Spark Driver Pod 日志，存储到数据库或对象存储。

### 理由

- Spark-on-K8s 的日志输出到 Pod stdout/stderr
- 通过 K8s API 可直接读取 Pod 日志
- 存储到数据库便于历史查询和 AI 分析
- 可选集成日志聚合系统（ELK/Loki）用于生产环境

### 技术方案

```python
from kubernetes import client

def get_pod_logs(pod_name: str, namespace: str = 'spark'):
    v1 = client.CoreV1Api()
    try:
        logs = v1.read_namespaced_pod_log(
            name=pod_name,
            namespace=namespace,
            tail_lines=10000  # 获取最后 10000 行
        )
        return logs
    except client.exceptions.ApiException as e:
        return None

# 存储 logs 到数据库
def save_execution_logs(execution_id: str, logs: str):
    # 存储到 PostgreSQL 的 execution_logs 表
    # 或存储到对象存储（MinIO/S3）并将路径保存到数据库
    pass
```

### 日志保留策略

- 执行完成后立即收集日志
- 存储到数据库：TEXT 类型字段或 JSONB
- 可选：大日志文件存储到对象存储
- 保留周期：30 天（假设中定义）

### 备选方案

| 方案 | 优点 | 缺点 | 为何拒绝 |
|------|------|------|----------|
| Fluentd/Fluent Bit 收集 | 自动化收集 | 需要额外部署组件 | 增加运维复杂度 |
| Spark History Server API | 官方方式 | 仅支持已完成任务 | 无法获取运行中日志 |
| 文件系统挂载 | 直接读取 | 需要共享存储 | K8s 环境不适用 |

---

## 5. WebUI 代理方案

### 决策

使用反向代理（Nginx 或 Traefik）代理 Spark WebUI，前端通过代理地址访问。

### 理由

- Spark Driver 启动后动态分配 Service 和 WebUI 端口
- 通过反向代理统一入口，解决跨域和网络隔离问题
- 支持实时 WebUI（运行中任务）和 History Server（历史任务）

### 技术方案

#### 实时 WebUI

```yaml
# SparkApplication 配置中启用 WebUI
spec:
  sparkUI:
    servicePort: 4040
    serviceType: ClusterIP  # 或 NodePort/LoadBalancer
```

- WebUI 地址: `driver.uiAddress` 或 `http://<driver-service>:4040`
- 代理配置: Nginx 动态代理到对应 Service

#### History Server

- 配置 Spark History Server 作为独立服务
- 设置 `spark.eventLog.enabled=true` 和 `spark.eventLog.dir`
- 历史任务访问: `http://history-server:18080/history/<app-id>`

### 代理配置示例

```nginx
# Nginx 动态代理配置
location ~ ^/spark-ui/(?<task_id>[^/]+)/(.*)$ {
    # 解析 task_id 获取对应 Service 地址
    set $backend $task_id-driver.spark.svc.cluster.local:4040;
    proxy_pass http://$backend/$2;
    proxy_http_version 1.1;
    proxy_set_header Upgrade $http_upgrade;
    proxy_set_header Connection "upgrade";
}
```

### 备选方案

| 方案 | 优点 | 缺点 | 为何拒绝 |
|------|------|------|----------|
| NodePort 暴露 | 简单直接 | 端口冲突风险，不安全 | 生产环境不推荐 |
| Ingress 动态路由 | 云原生方案 | 需要 Ingress Controller | 可作为替代方案 |
| kubectl port-forward | 无需额外配置 | 仅适合开发环境 | 生产不可用 |

---

## 6. 告警发送方案

### 决策

使用 HTTP 请求发送群机器人告警，使用 SMTP 发送邮件告警。

### 理由

- 群机器人（企业微信/钉钉/飞书）统一使用 Webhook HTTP 方式
- Python 标准库 `smtplib` 发送邮件
- 异步发送避免阻塞主流程

### 技术方案

```python
import httpx
import smtplib
from email.mime.text import MIMEText

# 企业微信机器人
async def send_wecom_alert(webhook_url: str, message: str):
    async with httpx.AsyncClient() as client:
        await client.post(webhook_url, json={
            "msgtype": "text",
            "text": {"content": message}
        })

# 钉钉机器人
async def send_dingtalk_alert(webhook_url: str, message: str):
    async with httpx.AsyncClient() as client:
        await client.post(webhook_url, json={
            "msgtype": "text",
            "text": {"content": message}
        })

# 飞书机器人
async def send_feishu_alert(webhook_url: str, message: str):
    async with httpx.AsyncClient() as client:
        await client.post(webhook_url, json={
            "msg_type": "text",
            "content": {"text": message}
        })

# 邮件告警
def send_email_alert(smtp_server: str, to_addr: str, subject: str, body: str):
    msg = MIMEText(body)
    msg['Subject'] = subject
    msg['To'] = to_addr

    with smtplib.SMTP(smtp_server) as server:
        server.send_message(msg)
```

---

## 7. AI 分析方案

### 决策

使用 OpenAI API 进行日志分析和趋势分析。

### 理由

- OpenAI GPT-4 模型具备强大的日志分析和诊断能力
- API 简单易用，Python SDK 完善
- 已澄清决策：固定使用 OpenAI API

### 技术方案

```python
from openai import OpenAI

client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY"))

async def analyze_spark_logs(logs: str) -> str:
    response = client.chat.completions.create(
        model="gpt-4",
        messages=[
            {"role": "system", "content": "你是 Spark 任务分析专家，请分析以下日志并提供诊断建议。"},
            {"role": "user", "content": logs}
        ]
    )
    return response.choices[0].message.content

async def analyze_execution_trend(executions: list) -> str:
    # 构建历史执行数据摘要
    summary = "\n".join([
        f"执行{e.id}: 状态={e.status}, 耗时={e.duration}s, 错误={e.error}"
        for e in executions
    ])

    response = client.chat.completions.create(
        model="gpt-4",
        messages=[
            {"role": "system", "content": "你是 Spark 任务趋势分析专家，请分析历史执行趋势并提供优化建议。"},
            {"role": "user", "content": summary}
        ]
    )
    return response.choices[0].message.content
```

---

## 技术栈总结

| 模块 | 技术选型 | 版本 |
|------|----------|------|
| 后端框架 | FastAPI | 0.100+ |
| 前端框架 | React + TypeScript | 18.x |
| 数据库 | PostgreSQL | 15+ |
| K8s 客户端 | kubernetes | 28+ |
| Git 操作 | GitPython | 3.1+ |
| 定时调度 | APScheduler | 3.10+ |
| Cron 解析 | croniter | 1.3+ |
| HTTP 客户端 | httpx | 0.24+ |
| AI 分析 | openai | 1.0+ |
| 测试框架 | pytest / Vitest | - |
| 部署 | Docker + Kubernetes | - |