import apiClient from './api';
import type { ExecutionRecord } from '@/types';

export interface ExecutionListParams {
  page?: number;
  page_size?: number;
  task_id?: string;
  workflow_id?: string;
  status?: string;
}

export interface ExecutionListResponse {
  items: ExecutionRecord[];
  total: number;
  page: number;
  page_size: number;
}

export const executionService = {
  async list(params: ExecutionListParams = {}): Promise<ExecutionListResponse> {
    const response = await apiClient.get('/executions', { params });
    return response as ExecutionListResponse;
  },

  async get(executionId: string): Promise<ExecutionRecord> {
    const response = await apiClient.get(`/executions/${executionId}`);
    return response as ExecutionRecord;
  },

  async terminate(executionId: string): Promise<ExecutionRecord> {
    const response = await apiClient.post(`/executions/${executionId}/terminate`);
    return response as ExecutionRecord;
  },
};

export default executionService;