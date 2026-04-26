import { Modal, Spin, Typography, Tag, Descriptions, Button, Empty, Space } from 'antd';
import { useEffect, useState } from 'react';
import dayjs from 'dayjs';
import type { ExecutionRecord, WorkflowExecutionDetail } from '@/types';

const { Title, Text } = Typography;

interface WorkflowGanttProps {
  execution: ExecutionRecord;
  open: boolean;
  onClose: () => void;
  onViewTaskDetail?: (execution: ExecutionRecord) => void;
}

const statusColors: Record<string, string> = {
  PENDING: '#d9d9d9',
  SUBMITTED: '#1890ff',
  RUNNING: '#1890ff',
  COMPLETED: '#52c41a',
  FAILED: '#ff4d4f',
  RETRYING: '#faad14',
  TERMINATED: '#d9d9d9',
};

const statusLabels: Record<string, string> = {
  PENDING: 'Pending',
  SUBMITTED: 'Submitted',
  RUNNING: 'Running',
  COMPLETED: 'Completed',
  FAILED: 'Failed',
  RETRYING: 'Retrying',
  TERMINATED: 'Terminated',
};

function WorkflowGantt({ execution, open, onClose, onViewTaskDetail }: WorkflowGanttProps) {
  const [loading, setLoading] = useState(false);
  const [detail, setDetail] = useState<WorkflowExecutionDetail | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (open && execution.workflow_id) {
      loadWorkflowSteps();
    }
  }, [open, execution.id]);

  const loadWorkflowSteps = async () => {
    setLoading(true);
    setError(null);
    try {
      console.log('Loading workflow steps for execution:', execution.id);
      const response = await fetch(`/api/v1/executions/${execution.id}/workflow-steps`);
      if (!response.ok) {
        const errData = await response.json();
        throw new Error(errData.detail || 'Failed to load workflow steps');
      }
      const data = await response.json();
      console.log('Workflow steps loaded:', data);
      setDetail(data);
    } catch (error) {
      console.error('Error loading workflow steps:', error);
      setError(error instanceof Error ? error.message : 'Unknown error');
      setDetail(null);
    }
    setLoading(false);
  };

  const renderGanttChart = () => {
    if (error) {
      return <Text type="danger">Error: {error}</Text>;
    }

    if (!detail) {
      return <Empty description="Loading..." />;
    }

    if (!detail.step_executions || detail.step_executions.length === 0) {
      return <Empty description="No step executions found" />;
    }

    const steps = detail.step_executions;
    console.log('Rendering Gantt for steps:', steps.length);

    // Calculate timeline range
    const allTimes = steps
      .filter(s => s.start_time)
      .map(s => ({
        start: dayjs(s.start_time!),
        end: s.end_time ? dayjs(s.end_time) : dayjs(),
      }));

    if (allTimes.length === 0) {
      return (
        <div>
          <Text type="secondary">Steps waiting to execute...</Text>
          {/* Show step list even without times */}
          <div style={{ marginTop: 16 }}>
            {steps.map((step, index) => (
              <div key={step.id} style={{ marginBottom: 8, padding: 8, background: '#f5f5f5', borderRadius: 4 }}>
                <Space>
                  <Tag color={step.task_type === 'shell' ? 'cyan' : 'blue'}>
                    {step.task_type || 'task'}
                  </Tag>
                  <Text>{step.task_name || `Step ${index + 1}`}</Text>
                  <Tag color={statusColors[step.status]}>
                    {statusLabels[step.status] || step.status}
                  </Tag>
                </Space>
              </div>
            ))}
          </div>
        </div>
      );
    }

    const minTime = allTimes.reduce((min, t) => t.start < min ? t.start : min, allTimes[0].start);
    const maxTime = allTimes.reduce((max, t) => t.end > max ? t.end : max, allTimes[0].end);
    const totalDuration = maxTime.diff(minTime, 'second');

    // If totalDuration is 0 or very small, show step list instead of bars
    if (totalDuration < 1) {
      return (
        <div>
          <Text type="secondary">Execution duration: {totalDuration}s</Text>
          <div style={{ marginTop: 16 }}>
            {steps.map((step, index) => (
              <div
                key={step.id}
                style={{
                  marginBottom: 8,
                  padding: 8,
                  background: '#f5f5f5',
                  borderRadius: 4,
                  cursor: 'pointer'
                }}
                onClick={() => onViewTaskDetail?.(step)}
              >
                <Space direction="vertical" size="small">
                  <Space>
                    <Tag color={step.task_type === 'shell' ? 'cyan' : 'blue'}>
                      {step.task_type || 'task'}
                    </Tag>
                    <Text strong>{step.task_name || `Step ${index + 1}`}</Text>
                  </Space>
                  <Space>
                    <Tag color={statusColors[step.status]}>
                      {statusLabels[step.status] || step.status}
                    </Tag>
                    {step.duration && <Text type="secondary">{step.duration}s</Text>}
                    {step.error_message && (
                      <Text type="danger" style={{ fontSize: 12 }}>
                        {step.error_message.slice(0, 50)}...
                      </Text>
                    )}
                  </Space>
                </Space>
              </div>
            ))}
          </div>
        </div>
      );
    }

    return (
      <div style={{ marginTop: 16 }}>
        {/* Timeline header */}
        <div style={{
          display: 'flex',
          justifyContent: 'space-between',
          marginBottom: 8,
          fontSize: 12,
          color: '#888'
        }}>
          <span>{minTime.format('HH:mm:ss')}</span>
          <span>Total: {totalDuration}s</span>
          <span>{maxTime.format('HH:mm:ss')}</span>
        </div>

        {/* Gantt bars container */}
        <div style={{
          position: 'relative',
          minHeight: Math.max(steps.length * 50 + 30, 100),
          border: '1px solid #eee',
          borderRadius: 4,
          background: '#fafafa'
        }}>
          {/* Time axis */}
          <div
            style={{
              position: 'absolute',
              left: 160,
              right: 10,
              top: 5,
              height: 20,
              borderBottom: '1px solid #ddd'
            }}
          >
            {[0, 25, 50, 75, 100].map(pct => (
              <div
                key={pct}
                style={{
                  position: 'absolute',
                  left: `${pct}%`,
                  top: 0,
                  width: 1,
                  height: 20,
                  background: '#ddd'
                }}
              />
            ))}
          </div>

          {/* Step bars */}
          {steps.map((step, index) => {
            const startTime = step.start_time ? dayjs(step.start_time) : null;
            const endTime = step.end_time ? dayjs(step.end_time) : startTime ? dayjs() : null;

            let leftPct = 0;
            let widthPct = 10; // Default width

            if (startTime && endTime && totalDuration > 0) {
              const stepStart = startTime.diff(minTime, 'second');
              const stepDuration = endTime.diff(startTime, 'second');
              leftPct = Math.max((stepStart / totalDuration) * 100, 0);
              widthPct = Math.max((stepDuration / totalDuration) * 100, 5);
            }

            return (
              <div
                key={step.id}
                style={{
                  position: 'absolute',
                  top: index * 50 + 30,
                  height: 40,
                  left: 10,
                  right: 10,
                  display: 'flex',
                  alignItems: 'center',
                  borderBottom: '1px solid #eee'
                }}
              >
                {/* Task name */}
                <div style={{
                  width: 150,
                  paddingRight: 8,
                  fontSize: 13,
                  whiteSpace: 'nowrap',
                  overflow: 'hidden',
                  textOverflow: 'ellipsis',
                  display: 'flex',
                  alignItems: 'center',
                  gap: 4
                }}>
                  <Tag color={step.task_type === 'shell' ? 'cyan' : 'blue'} style={{ marginRight: 4 }}>
                    {step.task_type || 'task'}
                  </Tag>
                  <span>{step.task_name || `Step ${index + 1}`}</span>
                </div>

                {/* Gantt bar */}
                <div style={{ flex: 1, position: 'relative', marginLeft: 10 }}>
                  <div
                    style={{
                      position: 'absolute',
                      left: `${leftPct}%`,
                      width: `${widthPct}%`,
                      height: 30,
                      background: statusColors[step.status] || '#d9d9d9',
                      borderRadius: 4,
                      cursor: 'pointer',
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'center',
                      fontSize: 11,
                      color: '#fff',
                      boxShadow: '0 1px 3px rgba(0,0,0,0.2)'
                    }}
                    onClick={() => onViewTaskDetail?.(step)}
                    title={`${step.task_name || 'Step'}\nStatus: ${statusLabels[step.status] || step.status}\nDuration: ${step.duration || 0}s`}
                  >
                    {step.duration ? `${step.duration}s` : statusLabels[step.status] || step.status}
                  </div>
                </div>
              </div>
            );
          })}
        </div>

        {/* Legend */}
        <div style={{ marginTop: 16, display: 'flex', gap: 8 }}>
          {Object.entries(statusColors).slice(0, 6).map(([status, color]) => (
            <div key={status} style={{ display: 'flex', alignItems: 'center', gap: 4 }}>
              <div style={{ width: 16, height: 16, background: color, borderRadius: 2 }} />
              <Text style={{ fontSize: 12 }}>{statusLabels[status] || status}</Text>
            </div>
          ))}
        </div>
      </div>
    );
  };

  return (
    <Modal
      title={`Workflow Execution: ${execution.workflow_name || 'Workflow'}`}
      open={open}
      onCancel={onClose}
      footer={[
        <Button key="close" onClick={onClose}>
          Close
        </Button>,
      ]}
      width={900}
    >
      <Spin spinning={loading}>
        {/* Workflow summary */}
        <Descriptions bordered size="small" column={4}>
          <Descriptions.Item label="Workflow">
            <Space>
              <Tag color="purple">Workflow</Tag>
              <Text>{execution.workflow_name || 'Workflow'}</Text>
            </Space>
          </Descriptions.Item>
          <Descriptions.Item label="Status">
            <Tag color={statusColors[execution.status]}>
              {statusLabels[execution.status] || execution.status}
            </Tag>
          </Descriptions.Item>
          <Descriptions.Item label="Duration">
            {execution.duration ? `${execution.duration}s` : '-'}
          </Descriptions.Item>
          <Descriptions.Item label="Steps">
            {detail?.step_executions?.length || 0}
          </Descriptions.Item>
        </Descriptions>

        {execution.error_message && (
          <div style={{ marginTop: 8, padding: 8, background: '#fff2f0', borderRadius: 4 }}>
            <Text type="danger">Error: {execution.error_message}</Text>
          </div>
        )}

        {/* Gantt chart */}
        <Title level={5} style={{ marginTop: 16, marginBottom: 8 }}>Execution Timeline</Title>
        {renderGanttChart()}
      </Spin>
    </Modal>
  );
}

export default WorkflowGantt;