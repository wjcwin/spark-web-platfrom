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
    return apiClient.get('/tasks', { params }) as Promise<TaskListResponse>;
  },

  // Unified get (returns polymorphic Task)
  async get(taskId: string): Promise<Task> {
    return apiClient.get(`/tasks/${taskId}`) as Promise<Task>;
  },

  // Spark task methods (existing - keep backward compatible)
  async create(data: TaskCreateRequest): Promise<SparkTask> {
    return apiClient.post('/tasks', data) as Promise<SparkTask>;
  },

  async update(taskId: string, data: TaskUpdateRequest): Promise<SparkTask> {
    return apiClient.put(`/tasks/${taskId}`, data) as Promise<SparkTask>;
  },

  // Shell task methods (new)
  async createShell(data: ShellTaskCreateRequest): Promise<ShellTask> {
    return apiClient.post('/tasks/shell', data) as Promise<ShellTask>;
  },

  async getShell(taskId: string): Promise<ShellTask> {
    return apiClient.get(`/tasks/shell/${taskId}`) as Promise<ShellTask>;
  },

  async updateShell(taskId: string, data: ShellTaskUpdateRequest): Promise<ShellTask> {
    return apiClient.put(`/tasks/shell/${taskId}`, data) as Promise<ShellTask>;
  },

  // Common methods
  async delete(taskId: string): Promise<void> {
    await apiClient.delete(`/tasks/${taskId}`);
  },

  async execute(taskId: string): Promise<unknown> {
    return apiClient.post(`/tasks/${taskId}/execute`);
  },
};

export default taskService;