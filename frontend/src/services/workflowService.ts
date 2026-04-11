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
    const response = await apiClient.get('/workflows');
    return response as Workflow[];
  },

  async get(workflowId: string): Promise<Workflow> {
    const response = await apiClient.get(`/workflows/${workflowId}`);
    return response as Workflow;
  },

  async create(data: WorkflowCreateRequest): Promise<Workflow> {
    const response = await apiClient.post('/workflows', data);
    return response as Workflow;
  },

  async update(workflowId: string, data: Partial<WorkflowCreateRequest>): Promise<Workflow> {
    const response = await apiClient.put(`/workflows/${workflowId}`, data);
    return response as Workflow;
  },

  async delete(workflowId: string): Promise<void> {
    await apiClient.delete(`/workflows/${workflowId}`);
  },

  async execute(workflowId: string): Promise<unknown> {
    const response = await apiClient.post(`/workflows/${workflowId}/execute`);
    return response;
  },
};

export default workflowService;