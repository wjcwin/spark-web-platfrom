import { useState } from 'react';
import { Table, Button, Tag, Space, Modal, Form, Select, Input, Popconfirm } from 'antd';
import { PauseCircleOutlined, PlayCircleOutlined, DeleteOutlined } from '@ant-design/icons';
import type { ColumnsType } from 'antd/es/table';
import dayjs from 'dayjs';
import cronstrue from 'cronstrue';
import type { SchedulePlan, Task, Workflow } from '@/types';

interface ScheduleListProps {
  schedules: SchedulePlan[];
  tasks: Task[];
  workflows: Workflow[];
  loading?: boolean;
  onPause?: (scheduleId: string) => void;
  onResume?: (scheduleId: string) => void;
  onDelete?: (scheduleId: string) => void;
  onCreate?: (data: { target_id: string; target_type: string; cron_expression: string }) => void;
}

function ScheduleList({
  schedules,
  tasks,
  workflows,
  loading,
  onPause,
  onResume,
  onDelete,
  onCreate,
}: ScheduleListProps) {
  const [modalOpen, setModalOpen] = useState(false);
  const [form] = Form.useForm();

  const getTargetName = (schedule: SchedulePlan): string => {
    if (schedule.target_type === 'task') {
      const task = tasks.find((t) => t.id === schedule.target_id);
      return task?.name || schedule.target_id;
    } else {
      const workflow = workflows.find((w) => w.id === schedule.target_id);
      return workflow?.name || schedule.target_id;
    }
  };

  const handleCreate = (values: { target_id: string; target_type: string; cron_expression: string }) => {
    onCreate?.(values);
    form.resetFields();
    setModalOpen(false);
  };

  const columns: ColumnsType<SchedulePlan> = [
    {
      title: 'Target',
      key: 'target',
      render: (_, record) => (
        <Space direction="vertical" size={0}>
          <strong>{getTargetName(record)}</strong>
          <Tag color={record.target_type === 'task' ? 'blue' : 'green'}>
            {record.target_type}
          </Tag>
        </Space>
      ),
    },
    {
      title: 'Schedule',
      dataIndex: 'cron_expression',
      key: 'cron_expression',
      render: (cron: string) => (
        <Space direction="vertical" size={0}>
          <code>{cron}</code>
          <span style={{ fontSize: 12, color: '#888' }}>
            {cronstrue.toString(cron)}
          </span>
        </Space>
      ),
    },
    {
      title: 'Next Run',
      dataIndex: 'next_run_time',
      key: 'next_run_time',
      render: (time: string) => time ? dayjs(time).format('YYYY-MM-DD HH:mm') : '-',
    },
    {
      title: 'Status',
      dataIndex: 'status',
      key: 'status',
      render: (status: string) => (
        <Tag color={status === 'active' ? 'success' : 'default'}>
          {status.toUpperCase()}
        </Tag>
      ),
    },
    {
      title: 'Actions',
      key: 'actions',
      render: (_, record) => (
        <Space>
          {record.status === 'active' ? (
            <Button
              size="small"
              icon={<PauseCircleOutlined />}
              onClick={() => onPause?.(record.id)}
            >
              Pause
            </Button>
          ) : (
            <Button
              size="small"
              type="primary"
              icon={<PlayCircleOutlined />}
              onClick={() => onResume?.(record.id)}
            >
              Resume
            </Button>
          )}
          <Popconfirm
            title="Delete schedule?"
            onConfirm={() => onDelete?.(record.id)}
          >
            <Button size="small" danger icon={<DeleteOutlined />} />
          </Popconfirm>
        </Space>
      ),
    },
  ];

  return (
    <>
      <div style={{ marginBottom: 16 }}>
        <Button type="primary" onClick={() => setModalOpen(true)}>
          Create Schedule
        </Button>
      </div>

      <Table
        columns={columns}
        dataSource={schedules}
        rowKey="id"
        loading={loading}
      />

      <Modal
        title="Create Schedule"
        open={modalOpen}
        onCancel={() => setModalOpen(false)}
        onOk={() => form.submit()}
      >
        <Form form={form} layout="vertical" onFinish={handleCreate}>
          <Form.Item
            name="target_type"
            label="Target Type"
            rules={[{ required: true }]}
          >
            <Select
              options={[
                { label: 'Task', value: 'task' },
                { label: 'Workflow', value: 'workflow' },
              ]}
            />
          </Form.Item>
          <Form.Item
            name="target_id"
            label="Target"
            rules={[{ required: true }]}
          >
            <Select
              showSearch
              filterOption={(input, option) =>
                typeof option?.label === 'string' && option.label.toLowerCase().includes(input.toLowerCase())
              }
            />
          </Form.Item>
          <Form.Item
            name="cron_expression"
            label="Cron Expression"
            rules={[{ required: true }]}
            extra="Format: minute hour day month weekday (e.g., '0 2 * * *' for daily at 2 AM)"
          >
            <Input placeholder="0 2 * * *" />
          </Form.Item>
        </Form>
      </Modal>
    </>
  );
}

export default ScheduleList;