# 任务列表: Spark 任务管理应用

**输入**: 设计文档来自 `/specs/001-spark-task-management/`
**前置条件**: plan.md（必需）、spec.md（必需）、research.md、data-model.md、contracts/

**测试**: 宪法要求强制测试覆盖，各用户故事包含单元测试和集成测试任务。

**组织方式**: 任务按用户故事分组，以支持每个故事的独立实现和测试。

## 格式: `[ID] [P?] [Story] 描述`

- **[P]**: 可并行运行（不同文件，无依赖）
- **[Story]**: 此任务所属的用户故事（如 US1, US2, US3）
- 描述中包含具体文件路径

## 路径约定

- **Web 应用**: `backend/src/`, `frontend/src/`
- 后端路径: `backend/src/models/`, `backend/src/services/`, `backend/src/api/`
- 前端路径: `frontend/src/components/`, `frontend/src/pages/`, `frontend/src/services/`

---

## Phase 1: 项目初始化

**目的**: 项目基础设施搭建

- [X] T001 创建后端项目结构，初始化 Python 项目（backend/pyproject.toml）
- [X] T002 [P] 创建前端项目结构，初始化 React + TypeScript 项目（frontend/package.json）
- [X] T003 [P] 配置后端代码检查和格式化工具（backend/pyproject.toml, backend/.ruff.toml）
- [X] T004 [P] 配置前端代码检查和格式化工具（frontend/eslint.config.js, frontend/prettier.config.js）
- [X] T005 创建 Docker 配置文件（Dockerfile.backend, Dockerfile.frontend, docker-compose.yml）

**检查点**: 项目骨架就绪，可运行空应用

---

## Phase 2: 基础设施（阻塞性前置）

**目的**: 所有用户故事依赖的核心基础设施

**⚠️ 关键**: 此阶段完成前，任何用户故事工作都不能开始

- [X] T006 配置数据库连接和会话管理（backend/src/lib/database.py）
- [X] T007 [P] 配置日志系统（backend/src/lib/logging.py）
- [X] T008 [P] 配置应用设置和环境变量管理（backend/src/lib/config.py）
- [X] T009 创建数据库迁移框架配置（backend/alembic.ini, backend/alembic/env.py）
- [X] T010 创建所有数据表的初始迁移文件（backend/alembic/versions/001_initial_tables.py）
- [X] T011 [P] 配置 Kubernetes 客户端连接（backend/src/integrations/k8s.py）
- [X] T012 [P] 配置 OpenAI 客户端（backend/src/integrations/openai_client.py）
- [X] T013 创建前端 API 服务基础架构（frontend/src/services/api.ts）
- [X] T014 [P] 创建前端路由配置（frontend/src/App.tsx）
- [X] T015 [P] 创建前端布局组件（frontend/src/components/Layout/）
- [X] T015a [P] 配置 pytest 和测试工具（backend/pyproject.toml, backend/tests/conftest.py）
- [X] T015b [P] 配置 Vitest 前端测试框架

**检查点**: 基础设施就绪，用户故事实现可以并行开始

---

## Phase 3: 用户故事 1 - Spark 任务创建与执行 (优先级: P1) 🎯 MVP

**目标**: 数据工程师可以创建、配置和执行 Spark 任务

**独立测试**: 创建一个简单任务，手动执行，验证任务成功运行

### US1 测试

- [X] T015c [P] [US1] 创建 SparkTask 模型单元测试（backend/tests/unit/test_spark_task_model.py）
- [X] T015d [P] [US1] 创建任务服务单元测试（backend/tests/unit/test_task_service.py）
- [X] T015e [US1] 创建任务 API 集成测试

### US1 后端实现

- [X] T016 [P] [US1] 创建 SparkTask 数据模型（backend/src/models/spark_task.py）
- [X] T017 [P] [US1] 创建 ExecutionRecord 数据模型（backend/src/models/execution_record.py）
- [X] T018 [US1] 创建 SparkApplication CRD 构建服务（backend/src/services/spark_application_builder.py）
- [X] T019 [US1] 创建 Spark 任务服务（backend/src/services/task_service.py）
- [X] T020 [US1] 创建执行服务（backend/src/services/execution_service.py）
- [X] T021 [US1] 创建 Spark-on-K8s 集成服务（backend/src/integrations/spark_operator.py）
- [X] T022 [US1] 创建任务管理 API 端点（backend/src/api/tasks.py）
- [X] T023 [US1] 创建执行 API 端点（backend/src/api/executions.py）

### US1 前端实现

- [X] T024 [P] [US1] 创建任务列表组件（frontend/src/components/TaskList/）
- [X] T025 [P] [US1] 创建任务表单组件（frontend/src/components/TaskForm/）
- [X] T026 [US1] 创建任务管理页面（frontend/src/pages/Tasks.tsx）
- [X] T027 [US1] 创建任务服务 API 调用（frontend/src/services/taskService.ts）

**检查点**: 用户故事 1 完全可用，可独立测试创建和执行 Spark 任务

---

## Phase 4: 用户故事 2 - 执行历史与日志查看 (优先级: P1)

**目标**: 用户可查看执行历史记录和详细日志

**独立测试**: 执行任务后，查看历史记录和日志

### US2 测试

- [X] T034a [P] [US2] 创建执行服务单元测试（backend/tests/unit/test_execution_service.py）
- [X] T034b [US2] 创建日志 API 集成测试

### US2 后端实现

- [X] T028 [US2] 扩展执行记录查询服务（backend/src/services/execution_service.py）
- [X] T029 [US2] 创建日志收集服务（backend/src/services/log_service.py）
- [X] T030 [US2] 创建日志 API 端点（backend/src/api/logs.py）

### US2 前端实现

- [X] T031 [P] [US2] 创建执行历史列表组件（frontend/src/components/ExecutionHistory/）
- [X] T032 [P] [US2] 创建日志查看器组件（frontend/src/components/LogViewer/）
- [X] T033 [US2] 创建历史记录页面（frontend/src/pages/History.tsx）
- [X] T034 [US2] 创建执行服务 API 调用（frontend/src/services/executionService.ts）

**检查点**: 用户故事 1 和 2 都可独立运行

---

## Phase 5: 用户故事 3 - 代码管理与打包 (优先级: P2)

**目标**: 用户可连接代码仓库并触发构建

**独立测试**: 配置仓库，选择分支，触发构建

### US3 测试

- [X] T046a [P] [US3] 创建仓库服务单元测试（backend/tests/unit/test_repository_service.py）
- [X] T046b [US3] 创建 Git 集成测试（backend/tests/integration/test_git_integration.py）

### US3 后端实现

- [X] T035 [P] [US3] 创建 CodeRepository 数据模型（backend/src/models/code_repository.py）
- [X] T036 [P] [US3] 创建 BuildRecord 数据模型（backend/src/models/build_record.py）
- [X] T037 [US3] 创建 Git 集成服务（backend/src/integrations/git.py）
- [X] T038 [US3] 创建代码仓库服务（backend/src/services/repository_service.py）
- [X] T039 [US3] 创建构建服务（backend/src/services/build_service.py）
- [X] T040 [US3] 创建代码仓库 API 端点（backend/src/api/repositories.py）
- [X] T041 [US3] 创建构建 API 端点（backend/src/api/builds.py）

### US3 前端实现

- [X] T042 [P] [US3] 创建仓库列表组件（frontend/src/components/RepositoryList/）
- [X] T043 [P] [US3] 创建仓库表单组件（frontend/src/components/RepositoryForm/）
- [X] T044 [P] [US3] 创建构建记录组件（frontend/src/components/BuildRecord/）
- [X] T045 [US3] 创建代码管理页面（frontend/src/pages/CodeManage.tsx）
- [X] T046 [US3] 创建仓库服务 API 调用（frontend/src/services/repositoryService.ts）

**检查点**: 用户故事 1、2、3 都可独立运行

---

## Phase 6: 用户故事 4 - 工作流管理 (优先级: P2)

**目标**: 用户可创建工作流，定义任务依赖关系

**独立测试**: 创建包含多个任务的工作流，执行并验证顺序

### US4 测试

- [X] T055a [P] [US4] 创建工作流服务单元测试（backend/tests/unit/test_workflow_service.py）
- [X] T055b [US4] 创建工作流引擎集成测试（backend/tests/integration/test_workflow_engine.py）

### US4 后端实现

- [X] T047 [P] [US4] 创建 Workflow 数据模型（backend/src/models/workflow.py）
- [X] T048 [US4] 创建工作流服务（backend/src/services/workflow_service.py）
- [X] T049 [US4] 创建工作流执行引擎（backend/src/services/workflow_engine.py）
- [X] T050 [US4] 创建工作流 API 端点（backend/src/api/workflows.py）

### US4 前端实现

- [X] T051 [P] [US4] 创建工作流节点组件（frontend/src/components/WorkflowEditor/Node.tsx）
- [X] T052 [P] [US4] 创建工作流边组件（frontend/src/components/WorkflowEditor/Edge.tsx）
- [X] T053 [US4] 创建工作流编辑器组件（frontend/src/components/WorkflowEditor/）
- [X] T054 [US4] 创建工作流管理页面（frontend/src/pages/Workflows.tsx）
- [X] T055 [US4] 创建工作流服务 API 调用（frontend/src/services/workflowService.ts）

**检查点**: 用户故事 1-4 都可独立运行

---

## Phase 7: 用户故事 5 - 定时执行与调度 (优先级: P3)

**目标**: 用户可配置定时执行计划

**独立测试**: 配置定时计划，验证自动触发

### US5 测试

- [X] T063a [P] [US5] 创建调度器服务单元测试（backend/tests/unit/test_scheduler_service.py）
- [X] T063b [US5] 创建 Cron 表达式解析测试（backend/tests/unit/test_cron_parser.py）

### US5 后端实现

- [X] T056 [P] [US5] 创建 SchedulePlan 数据模型（backend/src/models/schedule_plan.py）
- [X] T057 [US5] 创建调度器服务（backend/src/services/scheduler_service.py）
- [X] T058 [US5] 配置 APScheduler（backend/src/lib/scheduler.py）
- [ ] T059 [US5] 创建定时计划 API 端点（backend/src/api/schedules.py）

### US5 前端实现

- [X] T060 [P] [US5] 创建 Cron 表达式编辑器组件（frontend/src/components/CronEditor/）
- [X] T061 [P] [US5] 创建定时计划列表组件（frontend/src/components/ScheduleList/）
- [X] T062 [US5] 创建定时计划页面（frontend/src/pages/Schedules.tsx）
- [X] T063 [US5] 创建调度服务 API 调用（frontend/src/services/scheduleService.ts）

**检查点**: 用户故事 1-5 都可独立运行

---

## Phase 8: 用户故事 6 - 告警通知配置 (优先级: P3)

**目标**: 用户可配置告警渠道，任务失败时发送通知

**独立测试**: 配置告警渠道，触发失败任务，验证通知

### US6 测试

- [X] T072a [P] [US6] 创建告警服务单元测试（backend/tests/unit/test_alert_service.py）
- [X] T072b [US6] 创建告警发送集成测试（backend/tests/integration/test_alerting.py）

### US6 后端实现

- [X] T064 [P] [US6] 创建 AlertChannel 数据模型（backend/src/models/alert_channel.py）
- [X] T065 [US6] 创建告警发送服务（backend/src/integrations/alerting.py）
- [X] T066 [US6] 创建告警服务（backend/src/services/alert_service.py）
- [X] T067 [US6] 创建告警 API 端点（backend/src/api/alerts.py）
- [X] T068 [US6] 集成告警到执行服务（backend/src/services/execution_service.py）

### US6 前端实现

- [X] T069 [P] [US6] 创建告警渠道列表组件（frontend/src/components/AlertList/）
- [X] T070 [P] [US6] 创建告警配置表单组件（frontend/src/components/AlertForm/）
- [X] T071 [US6] 创建告警配置页面（frontend/src/pages/Alerts.tsx）
- [X] T072 [US6] 创建告警服务 API 调用（frontend/src/services/alertService.ts）

**检查点**: 用户故事 1-6 都可独立运行

---

## Phase 9: 用户故事 7 - Spark WebUI 访问 (优先级: P3)

**目标**: 用户可访问 Spark 实时 WebUI 和 History WebUI

**独立测试**: 执行任务时访问实时 WebUI，完成后访问 History

### US7 测试

- [X] T075a [US7] 创建 WebUI 服务单元测试（backend/tests/unit/test_webui_service.py）

### US7 后端实现

- [X] T073 [US7] 创建 WebUI URL 获取服务（backend/src/services/webui_service.py）
- [X] T074 [US7] 创建 WebUI API 端点（backend/src/api/webui.py）

### US7 前端实现

- [X] T075 [US7] 在执行详情页添加 WebUI 链接（frontend/src/pages/History.tsx）

**检查点**: 用户故事 1-7 都可独立运行

---

## Phase 10: 用户故事 8 - 失败重试与手动终止 (优先级: P3)

**目标**: 用户可配置重试策略，手动终止任务

**独立测试**: 配置重试，触发失败任务验证重试；手动终止运行中任务

### US8 测试

- [X] T081a [P] [US8] 创建重试服务单元测试（backend/tests/unit/test_retry_service.py）
- [X] T081b [US8] 创建终止服务单元测试（backend/tests/unit/test_termination_service.py）

### US8 后端实现

- [X] T076 [US8] 在任务模型添加重试配置字段（backend/src/models/spark_task.py）
- [X] T077 [US8] 创建重试服务（backend/src/services/retry_service.py）
- [X] T078 [US8] 创建任务终止服务（backend/src/services/termination_service.py）
- [X] T079 [US8] 添加终止 API 端点（backend/src/api/executions.py）

### US8 前端实现

- [X] T080 [P] [US8] 在任务表单添加重试配置（frontend/src/components/TaskForm/）
- [X] T081 [US8] 在执行详情页添加终止按钮（frontend/src/components/ExecutionDetail/）

**检查点**: 用户故事 1-8 都可独立运行

---

## Phase 11: 用户故事 9 - AI 智能分析 (优先级: P4)

**目标**: 任务完成后自动触发 AI 分析，用户可查看分析报告

**独立测试**: 执行任务后查看 AI 分析报告

### US9 测试

- [X] T088a [P] [US9] 创建 AI 分析服务单元测试（backend/tests/unit/test_ai_analysis_service.py）
- [X] T088b [US9] 创建 OpenAI 集成测试（backend/tests/integration/test_openai_integration.py）

### US9 后端实现

- [X] T082 [P] [US9] 创建 AIAnalysisReport 数据模型（backend/src/models/ai_analysis_report.py）
- [X] T083 [US9] 创建 AI 分析服务（backend/src/services/ai_analysis_service.py）
- [X] T084 [US9] 创建 AI 分析 API 端点（backend/src/api/ai.py）
- [X] T085 [US9] 集成 AI 分析到执行完成流程（backend/src/services/execution_service.py）

### US9 前端实现

- [X] T086 [P] [US9] 创建 AI 分析报告组件（frontend/src/components/AIAnalysis/）
- [X] T087 [US9] 在执行详情页显示 AI 分析（frontend/src/pages/History.tsx）
- [X] T088 [US9] 创建 AI 服务 API 调用（frontend/src/services/aiService.ts）

**检查点**: 所有用户故事都可独立运行

---

## Phase 12: 完善与跨模块关注点

**目的**: 影响多个用户故事的改进

- [X] T089 [P] 添加数据库索引（backend/alembic/versions/002_add_indexes.py）
- [X] T090 [P] 配置日志保留清理任务（backend/src/services/cleanup_service.py）
- [X] T091 [P] 添加 API 文档（backend/src/api/docs.py）
- [X] T092 [P] 优化前端构建配置（frontend/vite.config.ts）
- [X] T093 添加健康检查端点（backend/src/api/health.py）
- [X] T094 [P] 创建 README 文档（README.md）
- [X] T095 [P] 创建性能测试脚本（backend/tests/performance/test_load.py）
- [X] T096 [P] 添加健康检查和就绪探针配置（k8s/deployment.yaml）

---

## 依赖与执行顺序

### 阶段依赖

- **初始化（Phase 1）**: 无依赖，可立即开始
- **基础设施（Phase 2）**: 依赖初始化完成 - 阻塞所有用户故事
- **用户故事（Phase 3-11）**: 都依赖基础设施阶段完成
  - 用户故事可并行进行（如有足够人力）
  - 或按优先级顺序进行（P1 → P2 → P3 → P4）
- **完善（Phase 12）**: 依赖所有期望的用户故事完成

### 用户故事依赖

- **US1 (P1)**: 基础设施完成后可开始，无其他故事依赖
- **US2 (P1)**: 基础设施完成后可开始，依赖 US1 的任务模型
- **US3 (P2)**: 基础设施完成后可开始，无其他故事依赖
- **US4 (P2)**: 基础设施完成后可开始，依赖 US1 的任务模型
- **US5 (P3)**: 基础设施完成后可开始，依赖 US1/US4（任务/工作流）
- **US6 (P3)**: 基础设施完成后可开始，依赖 US2（执行记录）
- **US7 (P3)**: 基础设施完成后可开始，依赖 US1（任务执行）
- **US8 (P3)**: 基础设施完成后可开始，依赖 US1/US4
- **US9 (P4)**: 基础设施完成后可开始，依赖 US2（执行记录和日志）

### 每个用户故事内部

- 后端模型可在前端组件之前并行开发
- 服务依赖模型完成
- API 端点依赖服务完成
- 前端组件可在后端 API 完成后开发

### 并行机会

- 所有标记 [P] 的任务可在同一阶段内并行
- 基础设施阶段完成后，不同用户故事可由不同团队成员并行开发
- 同一用户故事内，标记 [P] 的任务可并行

---

## 并行示例: 用户故事 1

```bash
# US1 后端模型可并行:
T016 [P] [US1] 创建 SparkTask 数据模型
T017 [P] [US1] 创建 ExecutionRecord 数据模型

# US1 前端组件可并行（后端完成后）:
T024 [P] [US1] 创建任务列表组件
T025 [P] [US1] 创建任务表单组件
```

---

## 实现策略

### MVP 优先（仅用户故事 1）

1. 完成 Phase 1: 初始化
2. 完成 Phase 2: 基础设施（关键 - 阻塞所有故事）
3. 完成 Phase 3: 用户故事 1
4. **停止并验证**: 独立测试用户故事 1
5. 如准备就绪可部署/演示

### 增量交付

1. 完成初始化 + 基础设施 → 基础就绪
2. 添加用户故事 1 → 独立测试 → 部署/演示（MVP!）
3. 添加用户故事 2 → 独立测试 → 部署/演示
4. 添加用户故事 3-4 (P2) → 独立测试 → 部署/演示
5. 添加用户故事 5-8 (P3) → 独立测试 → 部署/演示
6. 添加用户故事 9 (P4) → 独立测试 → 部署/演示
7. 每个故事在不破坏之前故事的情况下增加价值

### 并行团队策略

多名开发者情况下:

1. 团队共同完成初始化 + 基础设施
2. 基础设施完成后:
   - 开发者 A: 用户故事 1
   - 开发者 B: 用户故事 3（代码管理，独立）
   - 开发者 C: 用户故事 4（工作流，独立）
3. 故事独立完成并集成

---

## 备注

- [P] 任务 = 不同文件，无依赖
- [Story] 标签将任务映射到特定用户故事以保持可追溯性
- 每个用户故事应可独立完成和测试
- 在每个检查点独立验证故事
- 每个任务或逻辑组后提交
- 在任何检查点停止以独立验证故事
- 避免: 模糊任务、同文件冲突、破坏独立性的跨故事依赖