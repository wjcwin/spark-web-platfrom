import { Table, Button, Tag, Space, Popconfirm } from 'antd';
import { PlayCircleOutlined, DeleteOutlined, EditOutlined } from '@ant-design/icons';
import type { ColumnsType } from 'antd/es/table';
import type { SparkTask } from '@/types';

interface TaskListProps {
  tasks: SparkTask[];
  loading?: boolean;
  onExecute?: (taskId: string) => void;
  onEdit?: (task: SparkTask) => void;
  onDelete?: (taskId: string) => void;
}

const statusColors: Record<string, string> = {
  RUNNING: 'processing',
  COMPLETED: 'success',
  FAILED: 'error',
  PENDING: 'default',
};

function TaskList({ tasks, loading, onExecute, onEdit, onDelete }: TaskListProps) {
  const columns: ColumnsType<SparkTask> = [
    {
      title: 'Name',
      dataIndex: 'name',
      key: 'name',
      render: (text: string) => <strong>{text}</strong>,
    },
    {
      title: 'Image',
      dataIndex: 'image',
      key: 'image',
      ellipsis: true,
    },
    {
      title: 'Description',
      dataIndex: 'description',
      key: 'description',
      ellipsis: true,
    },
    {
      title: 'Resources',
      key: 'resources',
      render: (_: unknown, record: SparkTask) => (
        <span>
          Driver: {record.driver_config?.cores || 1}c / {record.driver_config?.memory || '512m'}
          <br />
          Executor: {record.executor_config?.instances || 1}x {record.executor_config?.cores || 1}c / {record.executor_config?.memory || '512m'}
        </span>
      ),
    },
    {
      title: 'Retry',
      key: 'retry',
      render: (_: unknown, record: SparkTask) => (
        <span>
          {record.retry_count} times / {record.retry_interval}s
        </span>
      ),
    },
    {
      title: 'Actions',
      key: 'actions',
      render: (_: unknown, record: SparkTask) => (
        <Space>
          <Button
            type="primary"
            icon={<PlayCircleOutlined />}
            onClick={() => onExecute?.(record.id)}
            size="small"
          >
            Execute
          </Button>
          <Button
            icon={<EditOutlined />}
            onClick={() => onEdit?.(record)}
            size="small"
          >
            Edit
          </Button>
          <Popconfirm
            title="Delete task?"
            description="Are you sure you want to delete this task?"
            onConfirm={() => onDelete?.(record.id)}
            okText="Yes"
            cancelText="No"
          >
            <Button
              danger
              icon={<DeleteOutlined />}
              size="small"
            />
          </Popconfirm>
        </Space>
      ),
    },
  ];

  return (
    <Table
      columns={columns}
      dataSource={tasks}
      rowKey="id"
      loading={loading}
      pagination={false}
    />
  );
}

export default TaskList;