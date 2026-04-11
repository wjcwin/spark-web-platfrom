import { useState, useCallback } from 'react';
import ReactFlow, {
  Node,
  Edge,
  addEdge,
  Connection,
  useNodesState,
  useEdgesState,
  Controls,
  Background,
  BackgroundVariant,
  Panel,
} from 'reactflow';
import 'reactflow/dist/style.css';
import { Button, Select, Space, Modal, Input, message } from 'antd';
import { PlayCircleOutlined, SaveOutlined, PlusOutlined } from '@ant-design/icons';
import type { SparkTask } from '@/types';

interface WorkflowEditorProps {
  availableTasks: SparkTask[];
  initialNodes?: Node[];
  initialEdges?: Edge[];
  onSave: (nodes: Node[], edges: Edge[], name: string, failurePolicy: string) => void;
  onExecute?: () => void;
  workflowName?: string;
  failurePolicy?: string;
}

function WorkflowEditor({
  availableTasks,
  initialNodes = [],
  initialEdges = [],
  onSave,
  onExecute,
  workflowName = '',
  failurePolicy = 'stop',
}: WorkflowEditorProps) {
  const [nodes, setNodes, onNodesChange] = useNodesState(initialNodes);
  const [edges, setEdges, onEdgesChange] = useEdgesState(initialEdges);
  const [name, setName] = useState(workflowName);
  const [policy, setPolicy] = useState(failurePolicy);
  const [addTaskModalOpen, setAddTaskModalOpen] = useState(false);
  const [selectedTaskId, setSelectedTaskId] = useState<string>();

  const onConnect = useCallback(
    (params: Connection) => setEdges((eds) => addEdge(params, eds)),
    [setEdges]
  );

  const handleAddTask = () => {
    if (!selectedTaskId) return;

    const task = availableTasks.find((t) => t.id === selectedTaskId);
    if (!task) return;

    const newNode: Node = {
      id: task.id,
      type: 'default',
      data: { label: task.name },
      position: {
        x: Math.random() * 400 + 100,
        y: Math.random() * 300 + 100,
      },
    };

    setNodes((nds) => [...nds, newNode]);
    setAddTaskModalOpen(false);
    setSelectedTaskId(undefined);
  };

  const handleSave = () => {
    if (!name.trim()) {
      message.error('Please enter workflow name');
      return;
    }
    onSave(nodes, edges, name, policy);
  };

  const policyOptions = [
    { label: 'Stop on failure', value: 'stop' },
    { label: 'Continue on failure', value: 'continue' },
    { label: 'Skip failed task', value: 'skip' },
  ];

  return (
    <div style={{ height: 500, border: '1px solid #ddd', borderRadius: 4 }}>
      <ReactFlow
        nodes={nodes}
        edges={edges}
        onNodesChange={onNodesChange}
        onEdgesChange={onEdgesChange}
        onConnect={onConnect}
        fitView
      >
        <Background variant={BackgroundVariant.Dots} gap={12} size={1} />
        <Controls />
        <Panel position="top-right">
          <Space>
            <Input
              placeholder="Workflow name"
              value={name}
              onChange={(e) => setName(e.target.value)}
              style={{ width: 200 }}
            />
            <Select
              value={policy}
              onChange={setPolicy}
              options={policyOptions}
              style={{ width: 150 }}
            />
            <Button icon={<PlusOutlined />} onClick={() => setAddTaskModalOpen(true)}>
              Add Task
            </Button>
            <Button type="primary" icon={<SaveOutlined />} onClick={handleSave}>
              Save
            </Button>
            {onExecute && (
              <Button icon={<PlayCircleOutlined />} onClick={onExecute}>
                Execute
              </Button>
            )}
          </Space>
        </Panel>
      </ReactFlow>

      <Modal
        title="Add Task to Workflow"
        open={addTaskModalOpen}
        onOk={handleAddTask}
        onCancel={() => setAddTaskModalOpen(false)}
      >
        <Select
          placeholder="Select a task"
          value={selectedTaskId}
          onChange={setSelectedTaskId}
          options={availableTasks.map((t) => ({ label: t.name, value: t.id }))}
          style={{ width: '100%' }}
          showSearch
          filterOption={(input, option) =>
            (option?.label ?? '').toLowerCase().includes(input.toLowerCase())
          }
        />
      </Modal>
    </div>
  );
}

export default WorkflowEditor;