import { useMutation, useQueryClient } from '@tanstack/react-query';
import { message } from 'antd';
import { taskService } from '@/services/taskService';
import type { ShellTaskCreateRequest, ShellTaskUpdateRequest } from '@/services/taskService';

export function useCreateShellTask() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (data: ShellTaskCreateRequest) => taskService.createShell(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['tasks'] });
      message.success('Shell task created successfully');
    },
    onError: (error: Error) => {
      message.error(`Failed to create shell task: ${error.message}`);
    },
  });
}

export function useUpdateShellTask() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ taskId, data }: { taskId: string; data: ShellTaskUpdateRequest }) =>
      taskService.updateShell(taskId, data),
    onSuccess: (_, { taskId }) => {
      queryClient.invalidateQueries({ queryKey: ['tasks'] });
      queryClient.invalidateQueries({ queryKey: ['task', taskId] });
      message.success('Shell task updated successfully');
    },
    onError: (error: Error) => {
      message.error(`Failed to update shell task: ${error.message}`);
    },
  });
}