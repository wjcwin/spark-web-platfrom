import { Table, Tag, Button, Space, Tooltip } from 'antd';
import { EyeOutlined, StopOutlined, LinkOutlined } from '@ant-design/icons';
import type { ColumnsType } from 'antd/es/table';
import dayjs from 'dayjs';
import type { ExecutionRecord } from '@/types';

interface ExecutionHistoryProps {
  executions: ExecutionRecord[];
  loading?: boolean;
  onViewDetail?: (execution: ExecutionRecord) => void;
  onViewLogs?: (execution: ExecutionRecord) => void;
  onTerminate?: (executionId: string) => void;
  onViewWebUI?: (execution: ExecutionRecord) => void;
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

const statusLabels: Record<string, string> = {
  PENDING: 'Pending',
  SUBMITTED: 'Submitted',
  RUNNING: 'Running',
  COMPLETED: 'Completed',
  FAILED: 'Failed',
  RETRYING: 'Retrying',
  TERMINATED: 'Terminated',
};

function ExecutionHistory({
  executions,
  loading,
  onViewDetail,
  onViewLogs,
  onTerminate,
  onViewWebUI,
}: ExecutionHistoryProps) {
  const columns: ColumnsType<ExecutionRecord> = [
    {
      title: 'ID',
      dataIndex: 'id',
      key: 'id',
      width: 100,
      ellipsis: true,
      render: (id: string) => (
        <Tooltip title={id}>
          <code>{id.slice(0, 8)}...</code>
        </Tooltip>
      ),
    },
    {
      title: 'Name',
      key: 'name',
      width: 200,
      ellipsis: true,
      render: (_: unknown, record: ExecutionRecord) => {
        // Workflow execution (has workflow_id but no task_id)
        if (record.workflow_id && !record.task_id) {
          return (
            <Tooltip title={`Workflow ID: ${record.workflow_id}`}>
              <Space>
                <Tag color="purple">Workflow</Tag>
                <span>{record.workflow_name || 'Workflow'}</span>
              </Space>
            </Tooltip>
          );
        }
        // Task execution (has task_id)
        if (record.task_id) {
          const typeColor = record.task_type === 'shell' ? 'cyan' : 'blue';
          return (
            <Tooltip title={`Task ID: ${record.task_id}`}>
              <Space>
                <Tag color={typeColor}>{record.task_type || 'task'}</Tag>
                <span>{record.task_name || 'Unknown Task'}</span>
              </Space>
            </Tooltip>
          );
        }
        return '-';
      },
    },
    {
      title: 'Spark App',
      dataIndex: 'spark_app_id',
      key: 'spark_app_id',
      width: 150,
      ellipsis: true,
      render: (appId: string) => appId ? (
        <Tooltip title={appId}>
          <code>{appId.slice(0, 20)}...</code>
        </Tooltip>
      ) : '-',
    },
    {
      title: 'Status',
      dataIndex: 'status',
      key: 'status',
      width: 100,
      render: (status: string) => (
        <Tag color={statusColors[status] || 'default'}>
          {statusLabels[status] || status}
        </Tag>
      ),
    },
    {
      title: 'Trigger',
      dataIndex: 'trigger_source',
      key: 'trigger_source',
      width: 80,
      render: (source: string) => source?.charAt(0).toUpperCase() + source?.slice(1),
    },
    {
      title: 'Start Time',
      dataIndex: 'start_time',
      key: 'start_time',
      width: 150,
      render: (time: string) => time ? dayjs(time).format('MM/DD HH:mm:ss') : '-',
    },
    {
      title: 'Duration',
      dataIndex: 'duration',
      key: 'duration',
      width: 100,
      render: (duration: number) => {
        if (!duration) return '-';
        if (duration < 60) return `${duration}s`;
        if (duration < 3600) return `${Math.floor(duration / 60)}m ${duration % 60}s`;
        return `${Math.floor(duration / 3600)}h ${Math.floor((duration % 3600) / 60)}m`;
      },
    },
    {
      title: 'Actions',
      key: 'actions',
      width: 200,
      render: (_: unknown, record: ExecutionRecord) => (
        <Space>
          <Button
            size="small"
            icon={<EyeOutlined />}
            onClick={() => onViewDetail?.(record)}
          >
            Detail
          </Button>
          <Button
            size="small"
            onClick={() => onViewLogs?.(record)}
          >
            Logs
          </Button>
          {record.webui_url && (
            <Button
              size="small"
              icon={<LinkOutlined />}
              onClick={() => onViewWebUI?.(record)}
            >
              UI
            </Button>
          )}
          {record.status === 'RUNNING' && (
            <Button
              size="small"
              danger
              icon={<StopOutlined />}
              onClick={() => onTerminate?.(record.id)}
            >
              Stop
            </Button>
          )}
        </Space>
      ),
    },
  ];

  return (
    <Table
      columns={columns}
      dataSource={executions}
      rowKey="id"
      loading={loading}
      pagination={false}
    />
  );
}

export default ExecutionHistory;