import { useState } from 'react';
import { Button, Modal, Input, Pagination, Spin } from 'antd';
import { PlusOutlined, SearchOutlined } from '@ant-design/icons';
import TaskList from '@/components/TaskList';
import TaskForm, { type TaskFormValues } from '@/components/TaskForm';
import { useTasks, useCreateTask, useUpdateTask, useDeleteTask, useExecuteTask } from '@/hooks/useTasks';
import type { SparkTask } from '@/types';

function Tasks() {
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(20);
  const [search, setSearch] = useState('');
  const [modalOpen, setModalOpen] = useState(false);
  const [editingTask, setEditingTask] = useState<SparkTask | null>(null);

  const { data, isLoading } = useTasks({ page, page_size: pageSize, search });
  const createMutation = useCreateTask();
  const updateMutation = useUpdateTask();
  const deleteMutation = useDeleteTask();
  const executeMutation = useExecuteTask();

  const handleCreate = () => {
    setEditingTask(null);
    setModalOpen(true);
  };

  const handleEdit = (task: SparkTask) => {
    setEditingTask(task);
    setModalOpen(true);
  };

  const handleSubmit = (values: TaskFormValues) => {
    if (editingTask) {
      updateMutation.mutate(
        { taskId: editingTask.id, data: values },
        { onSuccess: () => setModalOpen(false) }
      );
    } else {
      createMutation.mutate(values, { onSuccess: () => setModalOpen(false) });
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

  return (
    <div>
      <div style={{ marginBottom: 16, display: 'flex', justifyContent: 'space-between' }}>
        <Input.Search
          placeholder="Search tasks..."
          allowClear
          enterButton={<SearchOutlined />}
          style={{ width: 300 }}
          onSearch={handleSearch}
        />
        <Button type="primary" icon={<PlusOutlined />} onClick={handleCreate}>
          New Task
        </Button>
      </div>

      <Spin spinning={isLoading}>
        <TaskList
          tasks={data?.items || []}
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
        title={editingTask ? 'Edit Task' : 'Create Task'}
        open={modalOpen}
        onCancel={() => setModalOpen(false)}
        footer={null}
        width={800}
        destroyOnClose
      >
        <TaskForm
          initialValues={editingTask || undefined}
          onSubmit={handleSubmit}
          onCancel={() => setModalOpen(false)}
          loading={createMutation.isPending || updateMutation.isPending}
        />
      </Modal>
    </div>
  );
}

export default Tasks;