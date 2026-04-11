import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { message } from 'antd';
import taskService, { type TaskListParams, type TaskCreateRequest, type TaskUpdateRequest } from '@/services/taskService';
import type { SparkTask } from '@/types';

export function useTasks(params: TaskListParams = {}) {
  return useQuery({
    queryKey: ['tasks', params],
    queryFn: () => taskService.list(params),
  });
}

export function useTask(taskId: string | undefined) {
  return useQuery({
    queryKey: ['task', taskId],
    queryFn: () => taskService.get(taskId!),
    enabled: !!taskId,
  });
}

export function useCreateTask() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (data: TaskCreateRequest) => taskService.create(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['tasks'] });
      message.success('Task created successfully');
    },
    onError: (error: Error) => {
      message.error(`Failed to create task: ${error.message}`);
    },
  });
}

export function useUpdateTask() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ taskId, data }: { taskId: string; data: TaskUpdateRequest }) =>
      taskService.update(taskId, data),
    onSuccess: (_, { taskId }) => {
      queryClient.invalidateQueries({ queryKey: ['tasks'] });
      queryClient.invalidateQueries({ queryKey: ['task', taskId] });
      message.success('Task updated successfully');
    },
    onError: (error: Error) => {
      message.error(`Failed to update task: ${error.message}`);
    },
  });
}

export function useDeleteTask() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (taskId: string) => taskService.delete(taskId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['tasks'] });
      message.success('Task deleted successfully');
    },
    onError: (error: Error) => {
      message.error(`Failed to delete task: ${error.message}`);
    },
  });
}

export function useExecuteTask() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (taskId: string) => taskService.execute(taskId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['executions'] });
      message.success('Task execution started');
    },
    onError: (error: Error) => {
      message.error(`Failed to execute task: ${error.message}`);
    },
  });
}