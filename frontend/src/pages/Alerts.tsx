import { useState, useEffect } from 'react';
import { Typography, Table, Button, Tag, Space, Modal, Form, Select, Input, message, Popconfirm } from 'antd';
import { PlusOutlined, CheckCircleOutlined, CloseCircleOutlined } from '@ant-design/icons';
import type { ColumnsType } from 'antd/es/table';
import type { AlertChannel } from '@/types';

const { Title } = Typography;

function Alerts() {
  const [alerts, setAlerts] = useState<AlertChannel[]>([]);
  const [loading, setLoading] = useState(true);
  const [modalOpen, setModalOpen] = useState(false);
  const [form] = Form.useForm();

  useEffect(() => {
    loadAlerts();
  }, []);

  const loadAlerts = async () => {
    setLoading(true);
    try {
      const response = await fetch('/api/v1/alerts');
      const data = await response.json();
      setAlerts(data);
    } catch (error) {
      console.error('Failed to load alerts:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleCreate = async (values: { name: string; type: string; config: Record<string, string> }) => {
    try {
      const response = await fetch('/api/v1/alerts', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(values),
      });
      if (response.ok) {
        message.success('Alert channel created');
        setModalOpen(false);
        form.resetFields();
        loadAlerts();
      }
    } catch (error) {
      message.error('Failed to create alert channel');
    }
  };

  const handleVerify = async (alertId: string) => {
    try {
      const response = await fetch(`/api/v1/alerts/${alertId}/verify`, { method: 'POST' });
      if (response.ok) {
        message.success('Verification successful');
        loadAlerts();
      } else {
        message.error('Verification failed');
      }
    } catch (error) {
      message.error('Verification failed');
    }
  };

  const handleDelete = async (alertId: string) => {
    await fetch(`/api/v1/alerts/${alertId}`, { method: 'DELETE' });
    loadAlerts();
  };

  const typeLabels: Record<string, string> = {
    email: 'Email',
    wecom: 'WeChat Work',
    dingtalk: 'DingTalk',
    feishu: 'Feishu',
  };

  const columns: ColumnsType<AlertChannel> = [
    {
      title: 'Name',
      dataIndex: 'name',
      key: 'name',
    },
    {
      title: 'Type',
      dataIndex: 'type',
      key: 'type',
      render: (type: string) => <Tag color="blue">{typeLabels[type] || type}</Tag>,
    },
    {
      title: 'Status',
      dataIndex: 'verified',
      key: 'verified',
      render: (verified: boolean) => (
        verified ? (
          <Tag color="success" icon={<CheckCircleOutlined />}>Verified</Tag>
        ) : (
          <Tag color="warning" icon={<CloseCircleOutlined />}>Unverified</Tag>
        )
      ),
    },
    {
      title: 'Actions',
      key: 'actions',
      render: (_, record) => (
        <Space>
          {!record.verified && (
            <Button size="small" onClick={() => handleVerify(record.id)}>
              Verify
            </Button>
          )}
          <Popconfirm
            title="Delete alert channel?"
            onConfirm={() => handleDelete(record.id)}
          >
            <Button size="small" danger>Delete</Button>
          </Popconfirm>
        </Space>
      ),
    },
  ];

  return (
    <div>
      <div style={{ marginBottom: 16, display: 'flex', justifyContent: 'space-between' }}>
        <Title level={3} style={{ margin: 0 }}>Alert Channels</Title>
        <Button type="primary" icon={<PlusOutlined />} onClick={() => setModalOpen(true)}>
          Add Channel
        </Button>
      </div>

      <Table
        columns={columns}
        dataSource={alerts}
        rowKey="id"
        loading={loading}
      />

      <Modal
        title="Add Alert Channel"
        open={modalOpen}
        onCancel={() => setModalOpen(false)}
        onOk={() => form.submit()}
      >
        <Form form={form} layout="vertical" onFinish={handleCreate}>
          <Form.Item name="name" label="Name" rules={[{ required: true }]}>
            <Input placeholder="Team Alert Channel" />
          </Form.Item>
          <Form.Item name="type" label="Type" rules={[{ required: true }]}>
            <Select
              options={[
                { label: 'Email', value: 'email' },
                { label: 'WeChat Work', value: 'wecom' },
                { label: 'DingTalk', value: 'dingtalk' },
                { label: 'Feishu', value: 'feishu' },
              ]}
            />
          </Form.Item>
          <Form.Item name={['config', 'webhook_url']} label="Webhook URL">
            <Input placeholder="https://..." />
          </Form.Item>
          <Form.Item name={['config', 'to_address']} label="Email Address">
            <Input placeholder="user@example.com" />
          </Form.Item>
        </Form>
      </Modal>
    </div>
  );
}

export default Alerts;