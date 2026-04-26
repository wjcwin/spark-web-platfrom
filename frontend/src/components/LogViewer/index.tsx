import { useEffect, useState } from 'react';
import { Modal, Typography, Spin, Empty, Alert, Descriptions, Tag, Tabs, Collapse } from 'antd';
import { FileTextOutlined, CheckCircleOutlined, CloseCircleOutlined, ClockCircleOutlined } from '@ant-design/icons';
import dayjs from 'dayjs';
import type { ExecutionRecord, StepLog, WorkflowLogsResponse } from '@/types';

const { Text } = Typography;

interface LogViewerProps {
  execution: ExecutionRecord | null;
  open: boolean;
  onClose: () => void;
  onLoadLogs: (executionId: string) => Promise<string | WorkflowLogsResponse>;
}

const statusColors: Record<string, string> = {
  PENDING: 'default',
  SUBMITTED: 'processing',
  RUNNING: 'processing',
  COMPLETED: 'success',
  FAILED: 'error',
  RETRYING: 'warning',
  TERMINATED: 'default',
};

const statusIcons: Record<string, React.ReactNode> = {
  PENDING: <ClockCircleOutlined />,
  SUBMITTED: <ClockCircleOutlined />,
  RUNNING: <ClockCircleOutlined spin />,
  COMPLETED: <CheckCircleOutlined />,
  FAILED: <CloseCircleOutlined />,
  RETRYING: <ClockCircleOutlined />,
  TERMINATED: <CloseCircleOutlined />,
};

function LogViewer({ execution, open, onClose, onLoadLogs }: LogViewerProps) {
  const [logs, setLogs] = useState<string>('');
  const [workflowLogs, setWorkflowLogs] = useState<WorkflowLogsResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const isWorkflow = execution?.workflow_id && !execution?.task_id;

  useEffect(() => {
    if (open && execution) {
      setLoading(true);
      setError(null);
      setLogs('');
      setWorkflowLogs(null);

      onLoadLogs(execution.id)
        .then(fetchedData => {
          // Check if it's structured workflow logs or simple logs
          if (typeof fetchedData === 'string') {
            setLogs(fetchedData);
          } else if (fetchedData && 'steps' in fetchedData) {
            setWorkflowLogs(fetchedData as WorkflowLogsResponse);
          } else {
            setLogs('No logs available');
          }
        })
        .catch(err => {
          setError(err.message || 'Failed to load logs');
        })
        .finally(() => {
          setLoading(false);
        });
    }
  }, [open, execution, onLoadLogs]);

  const handleClose = () => {
    setLogs('');
    setWorkflowLogs(null);
    setError(null);
    onClose();
  };

  const renderLogContent = (logText: string) => {
    if (!logText || logText === '(No logs available)') {
      return <Empty description="No logs available" image={Empty.PRESENTED_IMAGE_SIMPLE} />;
    }
    return (
      <div
        style={{
          backgroundColor: '#1e1e1e',
          color: '#d4d4d4',
          padding: 16,
          borderRadius: 4,
          maxHeight: 400,
          overflow: 'auto',
          fontFamily: 'Consolas, Monaco, monospace',
          fontSize: 12,
        }}
      >
        <pre style={{ margin: 0, whiteSpace: 'pre-wrap', wordBreak: 'break-all' }}>
          {logText}
        </pre>
      </div>
    );
  };

  const renderWorkflowLogs = () => {
    if (!workflowLogs) return null;

    const items = workflowLogs.steps.map((step, index) => ({
      key: String(index),
      label: (
        <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
          <Tag color={step.task_type === 'shell' ? 'cyan' : 'blue'}>
            {step.task_type || 'task'}
          </Tag>
          <Text strong>{step.task_name || `Task ${step.step_index + 1}`}</Text>
          <Tag color={statusColors[step.status]} icon={statusIcons[step.status]}>
            {step.status}
          </Tag>
          {step.duration && <Text type="secondary">{step.duration}s</Text>}
        </div>
      ),
      children: (
        <div>
          {step.error_message && (
            <Alert
              type="error"
              message="Error"
              description={step.error_message}
              style={{ marginBottom: 12 }}
              showIcon
            />
          )}
          {renderLogContent(step.logs)}
        </div>
      ),
    }));

    return (
      <div>
        {/* Workflow summary */}
        <Descriptions size="small" column={4} style={{ marginBottom: 16 }}>
          <Descriptions.Item label="Workflow">
            <Text strong>{workflowLogs.workflow_name || 'Workflow'}</Text>
          </Descriptions.Item>
          <Descriptions.Item label="Status">
            <Tag color={statusColors[workflowLogs.workflow_status]} icon={statusIcons[workflowLogs.workflow_status]}>
              {workflowLogs.workflow_status}
            </Tag>
          </Descriptions.Item>
          <Descriptions.Item label="Duration">
            {workflowLogs.workflow_duration ? `${workflowLogs.workflow_duration}s` : '-'}
          </Descriptions.Item>
          <Descriptions.Item label="Total Steps">
            {workflowLogs.total_steps}
          </Descriptions.Item>
        </Descriptions>

        {/* Step logs in tabs */}
        {workflowLogs.steps.length > 0 ? (
          <Tabs
            items={items}
            tabPosition="left"
            style={{ minHeight: 400 }}
          />
        ) : (
          <Empty description="No step executions found" />
        )}
      </div>
    );
  };

  const renderSimpleLogs = () => {
    return (
      <>
        {execution && (
          <Descriptions size="small" column={4} style={{ marginBottom: 16 }}>
            <Descriptions.Item label="Status">
              <Tag color={statusColors[execution.status]}>{execution.status}</Tag>
            </Descriptions.Item>
            <Descriptions.Item label="Trigger">{execution.trigger_source}</Descriptions.Item>
            <Descriptions.Item label="Start">
              {execution.start_time ? dayjs(execution.start_time).format('YYYY-MM-DD HH:mm:ss') : '-'}
            </Descriptions.Item>
            <Descriptions.Item label="Duration">
              {execution.duration ? `${execution.duration}s` : '-'}
            </Descriptions.Item>
          </Descriptions>
        )}

        {logs ? renderLogContent(logs) : <Empty description="No logs available" />}
      </>
    );
  };

  const getTitle = () => {
    if (!execution) return 'Execution Logs';
    if (isWorkflow) {
      return `Workflow Logs - ${execution.workflow_name || execution.id.slice(0, 8)}`;
    }
    return `Execution Logs - ${execution.task_name || execution.spark_app_id || execution.id.slice(0, 8)}`;
  };

  return (
    <Modal
      title={getTitle()}
      open={open}
      onCancel={handleClose}
      footer={null}
      width={900}
    >
      {error && (
        <Alert type="error" message={error} style={{ marginBottom: 16 }} />
      )}

      {loading ? (
        <div style={{ textAlign: 'center', padding: 40 }}>
          <Spin size="large" />
          <Text type="secondary" style={{ display: 'block', marginTop: 16 }}>
            Loading logs...
          </Text>
        </div>
      ) : isWorkflow && workflowLogs ? (
        renderWorkflowLogs()
      ) : (
        renderSimpleLogs()
      )}
    </Modal>
  );
}

export default LogViewer;