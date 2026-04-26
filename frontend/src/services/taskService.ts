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