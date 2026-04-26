import apiClient from './api';
import type { Workflow } from '@/types';

export interface WorkflowCreateRequest {
  name: string;
  description?: string;
  tasks: {
    nodes: { id: string; position: { x: number; y: number } }[];
    edges: { source: string; target: string }[];
  };
  failure_policy?: 'stop' | 'continue' | 'skip';
}

export const workflowService = {
  async list(): Promise<Workflow[]> {
    return apiClient.get('/workflows') as Promise<Workflow[]>;
  },

  async get(workflowId: string): Promise<Workflow> {
    return apiClient.get(`/workflows/${workflowId}`) as Promise<Workflow>;
  },

  async create(data: WorkflowCreateRequest): Promise<Workflow> {
    return apiClient.post('/workflows', data) as Promise<Workflow>;
  },

  async update(workflowId: string, data: Partial<WorkflowCreateRequest>): Promise<Workflow> {
    return apiClient.put(`/workflows/${workflowId}`, data) as Promise<Workflow>;
  },

  async delete(workflowId: string): Promise<void> {
    await apiClient.delete(`/workflows/${workflowId}`);
  },

  async execute(workflowId: string): Promise<unknown> {
    return apiClient.post(`/workflows/${workflowId}/execute`);
  },
};

export default workflowService;