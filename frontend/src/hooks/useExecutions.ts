import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { message } from 'antd';
import executionService, { type ExecutionListParams } from '@/services/executionService';
import type { ExecutionRecord } from '@/types';

export function useExecutions(params: ExecutionListParams = {}) {
  return useQuery({
    queryKey: ['executions', params],
    queryFn: () => executionService.list(params),
  });
}

export function useExecution(executionId: string | undefined) {
  return useQuery({
    queryKey: ['execution', executionId],
    queryFn: () => executionService.get(executionId!),
    enabled: !!executionId,
  });
}

export function useTerminateExecution() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (executionId: string) => executionService.terminate(executionId),
    onSuccess: (_, executionId) => {
      queryClient.invalidateQueries({ queryKey: ['executions'] });
      queryClient.invalidateQueries({ queryKey: ['execution', executionId] });
      message.success('Execution terminated');
    },
    onError: (error: Error) => {
      message.error(`Failed to terminate: ${error.message}`);
    },
  });
}