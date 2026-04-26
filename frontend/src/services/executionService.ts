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
    return apiClient.get('/executions', { params }) as Promise<ExecutionListResponse>;
  },

  async get(executionId: string): Promise<ExecutionRecord> {
    return apiClient.get(`/executions/${executionId}`) as Promise<ExecutionRecord>;
  },

  async terminate(executionId: string): Promise<ExecutionRecord> {
    return apiClient.post(`/executions/${executionId}/terminate`) as Promise<ExecutionRecord>;
  },
};

export default executionService;