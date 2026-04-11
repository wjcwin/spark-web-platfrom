import { useState, useEffect } from 'react';
import { Button, Card, List, Modal, Space, Typography, Empty, Spin } from 'antd';
import { PlusOutlined, PlayCircleOutlined, DeleteOutlined, EditOutlined } from '@ant-design/icons';
import WorkflowEditor from '@/components/WorkflowEditor';
import { useTasks } from '@/hooks/useTasks';
import workflowService from '@/services/workflowService';
import type { Workflow, SparkTask } from '@/types';
import type { Node, Edge } from 'reactflow';

const { Title, Text } = Typography;

function Workflows() {
  const [workflows, setWorkflows] = useState<Workflow[]>([]);
  const [loading, setLoading] = useState(true);
  const [editorOpen, setEditorOpen] = useState(false);
  const [editingWorkflow, setEditingWorkflow] = useState<Workflow | null>(null);

  const { data: tasksData } = useTasks({ page_size: 100 });
  const availableTasks = tasksData?.items || [];

  useEffect(() => {
    loadWorkflows();
  }, []);

  const loadWorkflows = async () => {
    setLoading(true);
    try {
      const data = await workflowService.list();
      setWorkflows(data);
    } catch (error) {
      console.error('Failed to load workflows:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleSave = async (nodes: Node[], edges: Edge[], name: string, failurePolicy: string) => {
    const workflowData = {
      name,
      tasks: {
        nodes: nodes.map((n) => ({
          id: n.id,
          position: n.position,
        })),
        edges: edges.map((e) => ({
          source: e.source,
          target: e.target,
        })),
      },
      failure_policy: failurePolicy as 'stop' | 'continue' | 'skip',
    };

    try {
      if (editingWorkflow) {
        await workflowService.update(editingWorkflow.id, workflowData);
      } else {
        await workflowService.create(workflowData);
      }
      setEditorOpen(false);
      setEditingWorkflow(null);
      loadWorkflows();
    } catch (error) {
      console.error('Failed to save workflow:', error);
    }
  };

  const handleExecute = async (workflowId: string) => {
    try {
      await workflowService.execute(workflowId);
      // Show success message or redirect to history
    } catch (error) {
      console.error('Failed to execute workflow:', error);
    }
  };

  const handleDelete = async (workflowId: string) => {
    Modal.confirm({
      title: 'Delete Workflow?',
      content: 'Are you sure you want to delete this workflow?',
      onOk: async () => {
        await workflowService.delete(workflowId);
        loadWorkflows();
      },
    });
  };

  const openEditor = (workflow?: Workflow) => {
    setEditingWorkflow(workflow || null);
    setEditorOpen(true);
  };

  const getTaskNames = (workflow: Workflow): string[] => {
    const taskIds = workflow.tasks.nodes.map((n) => n.id);
    return taskIds
      .map((id) => availableTasks.find((t) => t.id === id)?.name || id)
      .slice(0, 3);
  };

  return (
    <div>
      <div style={{ marginBottom: 16, display: 'flex', justifyContent: 'space-between' }}>
        <Title level={3} style={{ margin: 0 }}>Workflows</Title>
        <Button type="primary" icon={<PlusOutlined />} onClick={() => openEditor()}>
          New Workflow
        </Button>
      </div>

      <Spin spinning={loading}>
        {workflows.length === 0 ? (
          <Empty description="No workflows yet. Create one to get started." />
        ) : (
          <List
            grid={{ gutter: 16, column: 2 }}
            dataSource={workflows}
            renderItem={(workflow) => (
              <List.Item>
                <Card
                  title={workflow.name}
                  extra={
                    <Space>
                      <Button
                        type="primary"
                        size="small"
                        icon={<PlayCircleOutlined />}
                        onClick={() => handleExecute(workflow.id)}
                      >
                        Execute
                      </Button>
                      <Button
                        size="small"
                        icon={<EditOutlined />}
                        onClick={() => openEditor(workflow)}
                      />
                      <Button
                        danger
                        size="small"
                        icon={<DeleteOutlined />}
                        onClick={() => handleDelete(workflow.id)}
                      />
                    </Space>
                  }
                >
                  <Text type="secondary">{workflow.description || 'No description'}</Text>
                  <div style={{ marginTop: 8 }}>
                    <Text strong>Tasks: </Text>
                    <Text>{getTaskNames(workflow).join(' → ')}
                      {workflow.tasks.nodes.length > 3 && ' ...'}
                    </Text>
                  </div>
                  <div style={{ marginTop: 4 }}>
                    <Text strong>Failure Policy: </Text>
                    <Text>{workflow.failure_policy}</Text>
                  </div>
                </Card>
              </List.Item>
            )}
          />
        )}
      </Spin>

      <Modal
        title={editingWorkflow ? 'Edit Workflow' : 'Create Workflow'}
        open={editorOpen}
        onCancel={() => {
          setEditorOpen(false);
          setEditingWorkflow(null);
        }}
        footer={null}
        width={900}
        destroyOnClose
      >
        <WorkflowEditor
          availableTasks={availableTasks}
          initialNodes={editingWorkflow?.tasks.nodes.map((n) => ({
            id: n.id,
            type: 'default',
            position: n.position,
            data: { label: availableTasks.find((t) => t.id === n.id)?.name || n.id },
          })) || []}
          initialEdges={editingWorkflow?.tasks.edges.map((e) => ({
            id: `${e.source}-${e.target}`,
            source: e.source,
            target: e.target,
          })) || []}
          onSave={handleSave}
          workflowName={editingWorkflow?.name}
          failurePolicy={editingWorkflow?.failure_policy}
        />
      </Modal>
    </div>
  );
}

export default Workflows;