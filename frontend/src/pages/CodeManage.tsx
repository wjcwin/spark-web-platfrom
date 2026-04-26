import { useState, useEffect } from 'react';
import { Typography, Card, List, Button, Space, Tag, Modal, Form, Input, Select, message } from 'antd';
import { PlusOutlined, SyncOutlined, BuildOutlined, DeleteOutlined } from '@ant-design/icons';
import type { CodeRepository, BuildRecord } from '@/types';

const { Title, Text } = Typography;

function CodeManage() {
  const [repositories, setRepositories] = useState<CodeRepository[]>([]);
  const [builds, setBuilds] = useState<BuildRecord[]>([]);
  const [_loading, setLoading] = useState(true);
  const [modalOpen, setModalOpen] = useState(false);
  const [buildModalOpen, setBuildModalOpen] = useState(false);
  const [selectedRepo, setSelectedRepo] = useState<CodeRepository | null>(null);
  const [form] = Form.useForm();
  const [buildForm] = Form.useForm();

  useEffect(() => {
    loadData();
  }, []);

  const loadData = async () => {
    setLoading(true);
    try {
      const [repoRes, buildRes] = await Promise.all([
        fetch('/api/v1/repositories'),
        fetch('/api/v1/builds'),
      ]);
      const repoData = await repoRes.json();
      const buildData = await buildRes.json();
      setRepositories(repoData);
      setBuilds(buildData.items || []);
    } catch (error) {
      console.error('Failed to load data:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleAddRepo = async (values: { name: string; url: string; username: string; password: string }) => {
    try {
      const response = await fetch('/api/v1/repositories', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(values),
      });
      if (response.ok) {
        message.success('Repository added');
        setModalOpen(false);
        form.resetFields();
        loadData();
      } else {
        const error = await response.json();
        message.error(error.detail || 'Failed to add repository');
      }
    } catch (error) {
      message.error('Failed to add repository');
    }
  };

  const handleTriggerBuild = async (values: { branch: string }) => {
    if (!selectedRepo) return;

    try {
      const response = await fetch(`/api/v1/repositories/${selectedRepo.id}/build`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(values),
      });
      if (response.ok) {
        message.success('Build triggered');
        setBuildModalOpen(false);
        buildForm.resetFields();
        loadData();
      }
    } catch (error) {
      message.error('Failed to trigger build');
    }
  };

  const handleDeleteRepo = async (repoId: string) => {
    await fetch(`/api/v1/repositories/${repoId}`, { method: 'DELETE' });
    loadData();
  };

  const statusColors: Record<string, string> = {
    pending: 'default',
    running: 'processing',
    success: 'success',
    failed: 'error',
  };

  return (
    <div>
      <Title level={3}>Code Management</Title>

      <div style={{ marginBottom: 24 }}>
        <div style={{ marginBottom: 16, display: 'flex', justifyContent: 'space-between' }}>
          <Title level={4} style={{ margin: 0 }}>Repositories</Title>
          <Button type="primary" icon={<PlusOutlined />} onClick={() => setModalOpen(true)}>
            Add Repository
          </Button>
        </div>

        <List
          grid={{ gutter: 16, column: 2 }}
          dataSource={repositories}
          renderItem={(repo) => (
            <List.Item>
              <Card
                title={repo.name}
                extra={
                  <Space>
                    <Button
                      size="small"
                      icon={<BuildOutlined />}
                      onClick={() => {
                        setSelectedRepo(repo);
                        setBuildModalOpen(true);
                      }}
                    >
                      Build
                    </Button>
                    <Button
                      size="small"
                      icon={<SyncOutlined />}
                      onClick={loadData}
                    >
                      Sync
                    </Button>
                    <Button
                      danger
                      size="small"
                      icon={<DeleteOutlined />}
                      onClick={() => handleDeleteRepo(repo.id)}
                    />
                  </Space>
                }
              >
                <Text type="secondary">{repo.url}</Text>
                <div style={{ marginTop: 8 }}>
                  <Text>Branches: </Text>
                  {repo.branches?.slice(0, 3).map((b) => (
                    <Tag key={b}>{b}</Tag>
                  ))}
                  {repo.branches?.length > 3 && <Tag>+{repo.branches.length - 3}</Tag>}
                </div>
              </Card>
            </List.Item>
          )}
        />
      </div>

      <div>
        <Title level={4}>Recent Builds</Title>
        <List
          dataSource={builds}
          renderItem={(build) => {
            const repo = repositories.find((r) => r.id === build.repo_id);
            return (
              <List.Item>
                <List.Item.Meta
                  title={`${repo?.name || build.repo_id} - ${build.branch}`}
                  description={
                    <Space>
                      <Tag color={statusColors[build.status]}>{build.status}</Tag>
                      <Text type="secondary">
                        {build.image_tag || build.commit_hash?.slice(0, 8)}
                      </Text>
                    </Space>
                  }
                />
              </List.Item>
            );
          }}
        />
      </div>

      <Modal
        title="Add Repository"
        open={modalOpen}
        onCancel={() => setModalOpen(false)}
        onOk={() => form.submit()}
      >
        <Form form={form} layout="vertical" onFinish={handleAddRepo}>
          <Form.Item name="name" label="Name" rules={[{ required: true }]}>
            <Input placeholder="My Spark Project" />
          </Form.Item>
          <Form.Item name="url" label="Repository URL" rules={[{ required: true }]}>
            <Input placeholder="https://github.com/user/repo.git" />
          </Form.Item>
          <Form.Item name="username" label="Username" rules={[{ required: true }]}>
            <Input placeholder="git" />
          </Form.Item>
          <Form.Item name="password" label="Password/Token" rules={[{ required: true }]}>
            <Input.Password placeholder="Personal access token" />
          </Form.Item>
        </Form>
      </Modal>

      <Modal
        title={`Build - ${selectedRepo?.name}`}
        open={buildModalOpen}
        onCancel={() => setBuildModalOpen(false)}
        onOk={() => buildForm.submit()}
      >
        <Form form={buildForm} layout="vertical" onFinish={handleTriggerBuild}>
          <Form.Item name="branch" label="Branch" rules={[{ required: true }]}>
            <Select
              options={selectedRepo?.branches?.map((b) => ({ label: b, value: b })) || []}
              placeholder="Select branch"
            />
          </Form.Item>
        </Form>
      </Modal>
    </div>
  );
}

export default CodeManage;