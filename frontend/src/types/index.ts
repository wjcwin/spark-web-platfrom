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

export type Task = SparkTask | ShellTask;

export interface DriverConfig {
  cores?: number;
  memory?: string;
}

export interface ExecutorConfig {
  cores?: number;
  memory?: string;
  instances?: number;
}

export interface ExecutionRecord {
  id: string;
  task_id?: string;
  task_name?: string;
  task_type?: string;
  workflow_id?: string;
  workflow_name?: string;
  workflow_step_index?: number;
  spark_app_id?: string;
  status: ExecutionStatus;
  trigger_source: TriggerSource;
  start_time?: string;
  end_time?: string;
  duration?: number;
  error_message?: string;
  retry_count: number;
  webui_url?: string;
  logs?: string;
  created_at: string;
}

export type ExecutionStatus =
  | 'PENDING'
  | 'SUBMITTED'
  | 'RUNNING'
  | 'COMPLETED'
  | 'FAILED'
  | 'RETRYING'
  | 'TERMINATED';

export type TriggerSource = 'manual' | 'scheduled' | 'retry';

export interface WorkflowExecutionDetail {
  workflow_execution: ExecutionRecord;
  step_executions: ExecutionRecord[];
}

export interface StepLog {
  step_index: number;
  task_id: string;
  task_name: string | null;
  task_type: string;
  status: string;
  duration: number | null;
  logs: string;
  error_message: string | null;
}

export interface WorkflowLogsResponse {
  workflow_name: string | null;
  workflow_status: string;
  workflow_duration: number | null;
  total_steps: number;
  steps: StepLog[];
}

export interface LogResponse {
  logs: string;
}

export interface Workflow {
  id: string;
  name: string;
  description?: string;
  tasks: WorkflowTasks;
  failure_policy: 'stop' | 'continue' | 'skip';
  created_at: string;
  updated_at: string;
}

export interface WorkflowTasks {
  nodes: WorkflowNode[];
  edges: WorkflowEdge[];
}

export interface WorkflowNode {
  id: string;
  position: { x: number; y: number };
}

export interface WorkflowEdge {
  source: string;
  target: string;
}

export interface SchedulePlan {
  id: string;
  target_id: string;
  target_type: 'task' | 'workflow';
  cron_expression: string;
  next_run_time?: string;
  status: 'active' | 'paused';
  last_run_time?: string;
  created_at: string;
}

export interface AlertChannel {
  id: string;
  name: string;
  type: 'email' | 'wecom' | 'dingtalk' | 'feishu';
  config: Record<string, unknown>;
  verified: boolean;
  created_at: string;
}

export interface BuildRecord {
  id: string;
  repo_id: string;
  branch: string;
  commit_hash?: string;
  status: 'pending' | 'running' | 'success' | 'failed';
  image_tag?: string;
  build_log?: string;
  created_at: string;
  finished_at?: string;
}

export interface CodeRepository {
  id: string;
  name: string;
  url: string;
  branches: string[];
  last_sync_at?: string;
  created_at: string;
}

export interface AIAnalysisReport {
  id: string;
  execution_id?: string;
  task_id?: string;
  workflow_id?: string;
  analysis_type: 'single' | 'trend';
  content: string;
  tokens_used?: number;
  created_at: string;
}