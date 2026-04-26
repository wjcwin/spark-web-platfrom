import { useState } from 'react';
import { Button, Modal, Input, Pagination, Spin, Tabs, Dropdown, Space } from 'antd';
import { PlusOutlined, SearchOutlined } from '@ant-design/icons';
import TaskList from '@/components/TaskList';
import TaskForm, { type TaskFormValues } from '@/components/TaskForm';
import { useTasks, useCreateTask, useUpdateTask, useDeleteTask, useExecuteTask } from '@/hooks/useTasks';
import { useCreateShellTask, useUpdateShellTask } from '@/hooks/useShellTasks';
import type { Task, SparkTask, ShellTask } from '@/types';

function Tasks() {
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(20);
  const [search, setSearch] = useState('');
  const [taskTypeFilter, setTaskTypeFilter] = useState<string | undefined>(undefined);
  const [modalOpen, setModalOpen] = useState(false);
  const [creatingTaskType, setCreatingTaskType] = useState<'spark' | 'shell'>('spark');
  const [editingTask, setEditingTask] = useState<Task | null>(null);

  const { data, isLoading } = useTasks({
    page,
    page_size: pageSize,
    search,
    task_type: taskTypeFilter,
  });
  const createSparkMutation = useCreateTask();
  const createShellMutation = useCreateShellTask();
  const updateSparkMutation = useUpdateTask();
  const updateShellMutation = useUpdateShellTask();
  const deleteMutation = useDeleteTask();
  const executeMutation = useExecuteTask();

  const handleCreateSpark = () => {
    setEditingTask(null);
    setCreatingTaskType('spark');
    setModalOpen(true);
  };

  const handleCreateShell = () => {
    setEditingTask(null);
    setCreatingTaskType('shell');
    setModalOpen(true);
  };

  const handleEdit = (task: Task) => {
    setEditingTask(task);
    setCreatingTaskType(task.task_type);
    setModalOpen(true);
  };

  const handleSubmit = (values: TaskFormValues) => {
    const isEditing = editingTask !== null;
    const taskType = values.task_type;

    if (isEditing) {
      if (taskType === 'spark') {
        updateSparkMutation.mutate(
          { taskId: editingTask.id, data: values as Partial<SparkTask> },
          { onSuccess: () => setModalOpen(false) }
        );
      } else {
        updateShellMutation.mutate(
          { taskId: editingTask.id, data: values as Partial<ShellTask> },
          { onSuccess: () => setModalOpen(false) }
        );
      }
    } else {
      if (taskType === 'spark') {
        const sparkData = {
          name: values.name,
          description: values.description,
          image: values.image!,
          main_class: values.main_class,
          main_application_file: values.main_application_file,
          arguments: values.arguments,
          driver_config: values.driver_config,
          executor_config: values.executor_config,
          retry_count: values.retry_count,
          retry_interval: values.retry_interval,
          alert_channels: values.alert_channels,
        };
        createSparkMutation.mutate(sparkData, { onSuccess: () => setModalOpen(false) });
      } else {
        const shellData = {
          name: values.name,
          description: values.description,
          command: values.command!,
          working_directory: values.working_directory,
          timeout: values.timeout,
          retry_count: values.retry_count,
          retry_interval: values.retry_interval,
          alert_channels: values.alert_channels,
        };
        createShellMutation.mutate(shellData, { onSuccess: () => setModalOpen(false) });
      }
    }
  };

  const handleDelete = (taskId: string) => {
    deleteMutation.mutate(taskId);
  };

  const handleExecute = (taskId: string) => {
    executeMutation.mutate(taskId);
  };

  const handleSearch = (value: string) => {
    setSearch(value);
    setPage(1);
  };

  const handleTypeFilterChange = (key: string) => {
    setTaskTypeFilter(key === 'all' ? undefined : key);
    setPage(1);
  };

  const createMenuItems = [
    { key: 'spark', label: 'New Spark Task', onClick: handleCreateSpark },
    { key: 'shell', label: 'New Shell Task', onClick: handleCreateShell },
  ];

  const filteredTasks = data?.items || [];

  return (
    <div>
      <div style={{ marginBottom: 16, display: 'flex', justifyContent: 'space-between', gap: 16 }}>
        <Space>
          <Input.Search
            placeholder="Search tasks..."
            allowClear
            enterButton={<SearchOutlined />}
            style={{ width: 300 }}
            onSearch={handleSearch}
          />
          <Tabs
            activeKey={taskTypeFilter || 'all'}
            onChange={handleTypeFilterChange}
            items={[
              { key: 'all', label: 'All' },
              { key: 'spark', label: 'Spark' },
              { key: 'shell', label: 'Shell' },
            ]}
            size="small"
          />
        </Space>
        <Dropdown menu={{ items: createMenuItems }} placement="bottomRight">
          <Button type="primary" icon={<PlusOutlined />}>
            New Task
          </Button>
        </Dropdown>
      </div>

      <Spin spinning={isLoading}>
        <TaskList
          tasks={filteredTasks}
          loading={isLoading}
          onExecute={handleExecute}
          onEdit={handleEdit}
          onDelete={handleDelete}
        />
      </Spin>

      {data && data.total > pageSize && (
        <div style={{ marginTop: 16, textAlign: 'right' }}>
          <Pagination
            current={page}
            pageSize={pageSize}
            total={data.total}
            showSizeChanger
            showTotal={(total) => `Total ${total} tasks`}
            onChange={(p, ps) => {
              setPage(p);
              setPageSize(ps);
            }}
          />
        </div>
      )}

      <Modal
        title={editingTask ? `Edit ${creatingTaskType === 'spark' ? 'Spark' : 'Shell'} Task` : `Create ${creatingTaskType === 'spark' ? 'Spark' : 'Shell'} Task`}
        open={modalOpen}
        onCancel={() => setModalOpen(false)}
        footer={null}
        width={800}
        destroyOnClose
      >
        <TaskForm
          taskType={creatingTaskType}
          initialValues={editingTask || undefined}
          onSubmit={handleSubmit}
          onCancel={() => setModalOpen(false)}
          loading={createSparkMutation.isPending || createShellMutation.isPending || updateSparkMutation.isPending || updateShellMutation.isPending}
        />
      </Modal>
    </div>
  );
}

export default Tasks;