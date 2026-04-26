import { Table, Button, Tag, Space, Popconfirm } from 'antd';
import { PlayCircleOutlined, DeleteOutlined, EditOutlined } from '@ant-design/icons';
import type { ColumnsType } from 'antd/es/table';
import type { Task, SparkTask, ShellTask } from '@/types';

interface TaskListProps {
  tasks: Task[];
  loading?: boolean;
  onExecute?: (taskId: string) => void;
  onEdit?: (task: Task) => void;
  onDelete?: (taskId: string) => void;
}

function TaskList({ tasks, loading, onExecute, onEdit, onDelete }: TaskListProps) {
  const isSparkTask = (task: Task): task is SparkTask => task.task_type === 'spark';
  const isShellTask = (task: Task): task is ShellTask => task.task_type === 'shell';

  const columns: ColumnsType<Task> = [
    {
      title: 'Type',
      dataIndex: 'task_type',
      key: 'task_type',
      width: 80,
      render: (type: string) => (
        <Tag color={type === 'spark' ? 'blue' : 'green'}>
          {type.toUpperCase()}
        </Tag>
      ),
    },
    {
      title: 'Name',
      dataIndex: 'name',
      key: 'name',
      render: (text: string) => <strong>{text}</strong>,
    },
    {
      title: 'Image / Command',
      key: 'image_or_command',
      ellipsis: true,
      render: (_: unknown, record: Task) => {
        if (isSparkTask(record)) {
          return <Tag color="default">{record.image}</Tag>;
        }
        if (isShellTask(record)) {
          return <span style={{ fontFamily: 'monospace' }}>{record.command.slice(0, 50)}{record.command.length > 50 ? '...' : ''}</span>;
        }
        return null;
      },
    },
    {
      title: 'Description',
      dataIndex: 'description',
      key: 'description',
      ellipsis: true,
    },
    {
      title: 'Resources / Timeout',
      key: 'resources_or_timeout',
      render: (_: unknown, record: Task) => {
        if (isSparkTask(record)) {
          return (
            <span>
              Driver: {record.driver_config?.cores || 1}c / {record.driver_config?.memory || '512m'}
              <br />
              Executor: {record.executor_config?.instances || 1}x {record.executor_config?.cores || 1}c / {record.executor_config?.memory || '512m'}
            </span>
          );
        }
        if (isShellTask(record)) {
          return <span>Timeout: {record.timeout}s</span>;
        }
        return null;
      },
    },
    {
      title: 'Retry',
      key: 'retry',
      render: (_: unknown, record: Task) => (
        <span>
          {record.retry_count} times / {record.retry_interval}s
        </span>
      ),
    },
    {
      title: 'Actions',
      key: 'actions',
      render: (_: unknown, record: Task) => (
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