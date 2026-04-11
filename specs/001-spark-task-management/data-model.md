# 数据模型: Spark 任务管理应用

**日期**: 2026-04-09
**功能分支**: 001-spark-task-management

## 实体关系图

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│   SparkTask     │     │    Workflow     │     │  ExecutionRecord │
├─────────────────┤     ├─────────────────┤     ├─────────────────┤
│ id              │────►│ id              │────►│ id              │
│ name            │     │ name            │     │ task_id (FK)    │
│ description     │     │ description     │     │ workflow_id(FK) │
│ image           │     │ failure_policy  │     │ status          │
│ spark_config    │     │ tasks (M:N)     │     │ start_time      │
│ resource_config │     └─────────────────┘     │ end_time        │
│ retry_policy    │                              │ logs            │
│ created_at      │                              │ retry_count     │
│ updated_at      │                              │ trigger_source  │
└─────────────────┘                              └─────────────────┘
        │
        │                                      ┌─────────────────┐
        ▼                                      │  AIAnalysisReport│
┌─────────────────┐                            ├─────────────────┤
│  CodeRepository │                            │ id              │
├─────────────────┤                            │ execution_id(FK)│
│ id              │                            │ analysis_type   │
│ name            │                            │ content         │
│ url             │                            │ created_at      │
│ username        │                            └─────────────────┘
│ password(enc)   │
│ branches        │     ┌─────────────────┐
│ created_at      │     │  AlertChannel   │
└─────────────────┘     ├─────────────────┤
        │               │ id              │
        │               │ name            │
        ▼               │ type            │
┌─────────────────┐     │ config (JSON)   │
│  BuildRecord    │     │ verified        │
├─────────────────┤     │ created_at      │
│ id              │     └─────────────────┘
│ repo_id (FK)    │
│ branch          │     ┌─────────────────┐
│ status          │     │  SchedulePlan   │
│ image_tag       │     ├─────────────────┤
│ created_at      │     │ id              │
└─────────────────┘     │ target_id (FK)  │
                        │ target_type     │
                        │ cron_expression │
                        │ next_run_time   │
                        │ status          │
                        │ created_at      │
                        └─────────────────┘
```

---

## 实体定义

### 1. SparkTask（Spark 任务）

代表一个可执行的 Spark 作业配置。

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | UUID | PRIMARY KEY | 任务唯一标识 |
| name | VARCHAR(255) | NOT NULL, UNIQUE | 任务名称 |
| description | TEXT | NULLABLE | 任务描述 |
| image | VARCHAR(500) | NOT NULL | 执行镜像地址 |
| main_class | VARCHAR(500) | NULLABLE | 主类（Java/Scala） |
| main_application_file | VARCHAR(1000) | NULLABLE | 主文件路径（Python） |
| arguments | JSONB | DEFAULT [] | 程序参数 |
| spark_config | JSONB | DEFAULT {} | Spark 配置参数 |
| driver_config | JSONB | DEFAULT {} | Driver 配置（cores, memory） |
| executor_config | JSONB | DEFAULT {} | Executor 配置（cores, memory, instances） |
| retry_count | INTEGER | DEFAULT 0 | 重试次数上限 |
| retry_interval | INTEGER | DEFAULT 60 | 重试间隔（秒） |
| alert_channels | JSONB | DEFAULT [] | 关联告警渠道 ID 列表 |
| created_at | TIMESTAMP | NOT NULL | 创建时间 |
| updated_at | TIMESTAMP | NOT NULL | 更新时间 |

**状态转换**: N/A（任务配置本身无状态）

**验证规则**:
- name: 2-100 字符，仅允许字母、数字、下划线、连字符
- image: 有效的 Docker 镜像地址格式
- retry_count: 0-10
- retry_interval: 10-3600（秒）

---

### 2. Workflow（工作流）

代表多个 Spark 任务的有组织组合。

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | UUID | PRIMARY KEY | 工作流唯一标识 |
| name | VARCHAR(255) | NOT NULL, UNIQUE | 工作流名称 |
| description | TEXT | NULLABLE | 工作流描述 |
| tasks | JSONB | NOT NULL | 任务列表及依赖关系 |
| failure_policy | VARCHAR(50) | DEFAULT 'stop' | 失败策略: stop/continue/skip |
| created_at | TIMESTAMP | NOT NULL | 创建时间 |
| updated_at | TIMESTAMP | NOT NULL | 更新时间 |

**tasks 字段结构**:

```json
{
  "nodes": [
    {"id": "task-uuid-1", "position": {"x": 100, "y": 100}},
    {"id": "task-uuid-2", "position": {"x": 300, "y": 100}}
  ],
  "edges": [
    {"source": "task-uuid-1", "target": "task-uuid-2"}
  ]
}
```

**验证规则**:
- name: 2-100 字符
- failure_policy: 枚举值 stop/continue/skip
- tasks.nodes: 非空数组，至少 1 个任务
- tasks.edges: 不能有循环依赖

---

### 3. ExecutionRecord（执行记录）

代表一次任务或工作流的执行实例。

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | UUID | PRIMARY KEY | 执行记录唯一标识 |
| task_id | UUID | FK → SparkTask, NULLABLE | 关联任务（单独执行时） |
| workflow_id | UUID | FK → Workflow, NULLABLE | 关联工作流（工作流执行时） |
| workflow_step_index | INTEGER | NULLABLE | 工作流中的步骤索引 |
| spark_app_id | VARCHAR(255) | NULLABLE | Spark 应用 ID（K8s 资源名） |
| status | VARCHAR(50) | NOT NULL | 执行状态 |
| trigger_source | VARCHAR(50) | NOT NULL | 触发来源: manual/scheduled/retry |
| start_time | TIMESTAMP | NULLABLE | 开始时间 |
| end_time | TIMESTAMP | NULLABLE | 结束时间 |
| duration | INTEGER | NULLABLE | 执行时长（秒） |
| logs | TEXT | NULLABLE | 执行日志 |
| error_message | TEXT | NULLABLE | 错误信息 |
| retry_count | INTEGER | DEFAULT 0 | 当前重试次数 |
| webui_url | VARCHAR(500) | NULLABLE | WebUI 访问地址 |
| created_at | TIMESTAMP | NOT NULL | 记录创建时间 |

**状态转换**:

```
PENDING → SUBMITTED → RUNNING → COMPLETED
                    ↘ FAILED → RETRYING → SUBMITTED
                              ↘ TERMINATED
```

| 状态 | 说明 |
|------|------|
| PENDING | 待提交 |
| SUBMITTED | 已提交到 K8s |
| RUNNING | 运行中 |
| COMPLETED | 成功完成 |
| FAILED | 执行失败 |
| RETRYING | 重试中 |
| TERMINATED | 已终止 |

---

### 4. CodeRepository（代码仓库）

代表外部代码仓库的连接配置。

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | UUID | PRIMARY KEY | 仓库唯一标识 |
| name | VARCHAR(255) | NOT NULL, UNIQUE | 仓库名称 |
| url | VARCHAR(1000) | NOT NULL | 仓库地址 |
| username | VARCHAR(255) | NOT NULL | 认证用户名 |
| password | VARCHAR(255) | NOT NULL | 认证密码（加密存储） |
| branches | JSONB | DEFAULT [] | 可用分支列表（缓存） |
| last_sync_at | TIMESTAMP | NULLABLE | 最后同步时间 |
| created_at | TIMESTAMP | NOT NULL | 创建时间 |
| updated_at | TIMESTAMP | NOT NULL | 更新时间 |

**验证规则**:
- url: 有效的 Git 仓库 URL（https/http）
- password: 加密存储，使用 AES-256 或使用 K8s Secrets

---

### 5. BuildRecord（构建记录）

代表一次代码打包构建的记录。

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | UUID | PRIMARY KEY | 构建记录唯一标识 |
| repo_id | UUID | FK → CodeRepository | 关联仓库 |
| branch | VARCHAR(255) | NOT NULL | 构建分支 |
| commit_hash | VARCHAR(40) | NULLABLE | 提交哈希 |
| status | VARCHAR(50) | NOT NULL | 构建状态: pending/running/success/failed |
| image_tag | VARCHAR(500) | NULLABLE | 生成的镜像标签 |
| build_log | TEXT | NULLABLE | 构建日志 |
| created_at | TIMESTAMP | NOT NULL | 创建时间 |
| finished_at | TIMESTAMP | NULLABLE | 完成时间 |

---

### 6. AlertChannel（告警渠道）

代表告警通知的发送目标。

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | UUID | PRIMARY KEY | 渠道唯一标识 |
| name | VARCHAR(255) | NOT NULL | 渠道名称 |
| type | VARCHAR(50) | NOT NULL | 渠道类型: email/wecom/dingtalk/feishu |
| config | JSONB | NOT NULL | 渠道配置 |
| verified | BOOLEAN | DEFAULT FALSE | 是否已验证 |
| created_at | TIMESTAMP | NOT NULL | 创建时间 |
| updated_at | TIMESTAMP | NOT NULL | 更新时间 |

**config 字段结构（按类型）**:

```json
// email
{"smtp_server": "smtp.example.com", "to_address": "user@example.com"}

// wecom
{"webhook_url": "https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=xxx"}

// dingtalk
{"webhook_url": "https://oapi.dingtalk.com/robot/send?access_token=xxx"}

// feishu
{"webhook_url": "https://open.feishu.cn/open-apis/bot/v2/hook/xxx"}
```

---

### 7. SchedulePlan（定时计划）

代表任务或工作流的定时执行配置。

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | UUID | PRIMARY KEY | 计划唯一标识 |
| target_id | UUID | NOT NULL | 关联目标 ID（任务或工作流） |
| target_type | VARCHAR(50) | NOT NULL | 目标类型: task/workflow |
| cron_expression | VARCHAR(100) | NOT NULL | Cron 表达式 |
| next_run_time | TIMESTAMP | NULLABLE | 下次执行时间 |
| status | VARCHAR(50) | DEFAULT 'active' | 状态: active/paused |
| last_run_time | TIMESTAMP | NULLABLE | 上次执行时间 |
| created_at | TIMESTAMP | NOT NULL | 创建时间 |
| updated_at | TIMESTAMP | NOT NULL | 更新时间 |

**验证规则**:
- cron_expression: 有效的 5 字段 Cron 表达式

---

### 8. AIAnalysisReport（AI 分析报告）

代表 AI 分析的输出结果。

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | UUID | PRIMARY KEY | 报告唯一标识 |
| execution_id | UUID | FK → ExecutionRecord, NULLABLE | 关联执行记录（单次分析） |
| task_id | UUID | FK → SparkTask, NULLABLE | 关联任务（趋势分析） |
| workflow_id | UUID | FK → Workflow, NULLABLE | 关联工作流（趋势分析） |
| analysis_type | VARCHAR(50) | NOT NULL | 分析类型: single/trend |
| content | TEXT | NOT NULL | 分析内容（Markdown） |
| tokens_used | INTEGER | NULLABLE | 消耗的 token 数 |
| created_at | TIMESTAMP | NOT NULL | 创建时间 |

---

## 索引设计

```sql
-- 执行记录查询优化
CREATE INDEX idx_execution_task_id ON execution_records(task_id);
CREATE INDEX idx_execution_workflow_id ON execution_records(workflow_id);
CREATE INDEX idx_execution_status ON execution_records(status);
CREATE INDEX idx_execution_created_at ON execution_records(created_at DESC);

-- 定时计划查询优化
CREATE INDEX idx_schedule_next_run ON schedule_plans(next_run_time) WHERE status = 'active';

-- AI 分析报告查询优化
CREATE INDEX idx_analysis_execution ON ai_analysis_reports(execution_id);
CREATE INDEX idx_analysis_task ON ai_analysis_reports(task_id);

-- 全文搜索（任务名称、描述）
CREATE INDEX idx_task_name_search ON spark_tasks USING gin(to_tsvector('simple', name || ' ' || coalesce(description, '')));
```

---

## 数据保留策略

| 数据类型 | 保留周期 | 归档策略 |
|----------|----------|----------|
| 执行日志 | 30 天 | 归档到对象存储后删除 |
| 执行记录 | 90 天 | 保留摘要，删除详细日志 |
| AI 分析报告 | 90 天 | 归档到对象存储 |
| 任务配置 | 永久 | 软删除 |
| 构建记录 | 30 天 | 删除构建日志，保留元数据 |