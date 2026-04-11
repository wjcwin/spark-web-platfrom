import { useState, useEffect } from 'react';
import { Typography, Spin, Empty } from 'antd';
import ScheduleList from '@/components/ScheduleList';
import { useTasks } from '@/hooks/useTasks';
import workflowService from '@/services/workflowService';
import type { SchedulePlan, SparkTask, Workflow } from '@/types';

const { Title } = Typography;

function Schedules() {
  const [schedules, setSchedules] = useState<SchedulePlan[]>([]);
  const [workflows, setWorkflows] = useState<Workflow[]>([]);
  const [loading, setLoading] = useState(true);

  const { data: tasksData } = useTasks({ page_size: 100 });
  const tasks = tasksData?.items || [];

  useEffect(() => {
    loadData();
  }, []);

  const loadData = async () => {
    setLoading(true);
    try {
      const [scheduleData, workflowData] = await Promise.all([
        fetch('/api/v1/schedules').then((r) => r.json()),
        workflowService.list(),
      ]);
      setSchedules(scheduleData);
      setWorkflows(workflowData);
    } catch (error) {
      console.error('Failed to load data:', error);
    } finally {
      setLoading(false);
    }
  };

  const handlePause = async (scheduleId: string) => {
    await fetch(`/api/v1/schedules/${scheduleId}/pause`, { method: 'POST' });
    loadData();
  };

  const handleResume = async (scheduleId: string) => {
    await fetch(`/api/v1/schedules/${scheduleId}/resume`, { method: 'POST' });
    loadData();
  };

  const handleDelete = async (scheduleId: string) => {
    await fetch(`/api/v1/schedules/${scheduleId}`, { method: 'DELETE' });
    loadData();
  };

  const handleCreate = async (data: { target_id: string; target_type: string; cron_expression: string }) => {
    await fetch('/api/v1/schedules', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    });
    loadData();
  };

  return (
    <div>
      <Title level={3}>Schedules</Title>

      <Spin spinning={loading}>
        {schedules.length === 0 ? (
          <Empty description="No schedules configured" />
        ) : (
          <ScheduleList
            schedules={schedules}
            tasks={tasks}
            workflows={workflows}
            loading={loading}
            onPause={handlePause}
            onResume={handleResume}
            onDelete={handleDelete}
            onCreate={handleCreate}
          />
        )}
      </Spin>
    </div>
  );
}

export default Schedules;