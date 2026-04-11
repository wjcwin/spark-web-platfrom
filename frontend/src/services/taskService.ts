import apiClient from './api';
import type { SparkTask } from '@/types';

export interface TaskListParams {
  page?: number;
  page_size?: number;
  search?: string;
}

export interface TaskListResponse {
  items: SparkTask[];
  total: number;
  page: number;
  page_size: number;
}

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

export const taskService = {
  async list(params: TaskListParams = {}): Promise<TaskListResponse> {
    const response = await apiClient.get('/tasks', { params });
    return response as TaskListResponse;
  },

  async get(taskId: string): Promise<SparkTask> {
    const response = await apiClient.get(`/tasks/${taskId}`);
    return response as SparkTask;
  },

  async create(data: TaskCreateRequest): Promise<SparkTask> {
    const response = await apiClient.post('/tasks', data);
    return response as SparkTask;
  },

  async update(taskId: string, data: TaskUpdateRequest): Promise<SparkTask> {
    const response = await apiClient.put(`/tasks/${taskId}`, data);
    return response as SparkTask;
  },

  async delete(taskId: string): Promise<void> {
    await apiClient.delete(`/tasks/${taskId}`);
  },

  async execute(taskId: string): Promise<unknown> {
    const response = await apiClient.post(`/tasks/${taskId}/execute`);
    return response;
  },
};

export default taskService;