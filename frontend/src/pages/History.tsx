import { useState } from 'react';
import { Pagination, Select, Input, Spin, Button, Modal, Descriptions, Tag, Typography } from 'antd';
import { SearchOutlined } from '@ant-design/icons';
import ExecutionHistory from '@/components/ExecutionHistory';
import LogViewer from '@/components/LogViewer';
import WorkflowGantt from '@/components/WorkflowGantt';
import { useExecutions, useTerminateExecution } from '@/hooks/useExecutions';
import type { ExecutionRecord, WorkflowLogsResponse } from '@/types';

const { Title } = Typography;

function History() {
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(20);
  const [statusFilter, setStatusFilter] = useState<string | undefined>();
  const [searchTaskId, setSearchTaskId] = useState('');
  const [selectedExecution, setSelectedExecution] = useState<ExecutionRecord | null>(null);
  const [logsModalOpen, setLogsModalOpen] = useState(false);
  const [detailModalOpen, setDetailModalOpen] = useState(false);
  const [ganttModalOpen, setGanttModalOpen] = useState(false);

  const { data, isLoading } = useExecutions({
    page,
    page_size: pageSize,
    status: statusFilter,
    task_id: searchTaskId || undefined,
  });
  const terminateMutation = useTerminateExecution();

  const handleViewDetail = (execution: ExecutionRecord) => {
    setSelectedExecution(execution);
    // Workflow execution - show Gantt chart with step executions
    if (execution.workflow_id) {
      setGanttModalOpen(true);
    } else {
      // Task execution - show detail modal
      setDetailModalOpen(true);
    }
  };

  const handleViewLogs = (execution: ExecutionRecord) => {
    setSelectedExecution(execution);
    setLogsModalOpen(true);
  };

  const handleTerminate = (executionId: string) => {
    Modal.confirm({
      title: 'Terminate Execution?',
      content: 'Are you sure you want to terminate this execution?',
      onOk: () => terminateMutation.mutate(executionId),
    });
  };

  const handleViewWebUI = (execution: ExecutionRecord) => {
    if (execution.webui_url) {
      window.open(execution.webui_url, '_blank');
    }
  };

  const handleViewTaskDetail = (execution: ExecutionRecord) => {
    setSelectedExecution(execution);
    setDetailModalOpen(true);
    setGanttModalOpen(false);
  };

  const loadLogs = async (executionId: string): Promise<string | WorkflowLogsResponse> => {
    const response = await fetch(`/api/v1/executions/${executionId}/logs`);
    if (!response.ok) throw new Error('Failed to load logs');
    return await response.json();
  };

  const statusOptions = [
    { label: 'All Status', value: '' },
    { label: 'Pending', value: 'PENDING' },
    { label: 'Running', value: 'RUNNING' },
    { label: 'Completed', value: 'COMPLETED' },
    { label: 'Failed', value: 'FAILED' },
    { label: 'Terminated', value: 'TERMINATED' },
  ];

  return (
    <div>
      <Title level={3}>Execution History</Title>

      <div style={{ marginBottom: 16, display: 'flex', gap: 16 }}>
        <Select
          options={statusOptions}
          value={statusFilter}
          onChange={setStatusFilter}
          style={{ width: 150 }}
          placeholder="Filter by status"
          allowClear
        />
        <Input.Search
          placeholder="Filter by Task ID"
          allowClear
          style={{ width: 300 }}
          onSearch={setSearchTaskId}
          enterButton={<SearchOutlined />}
        />
      </div>

      <Spin spinning={isLoading}>
        <ExecutionHistory
          executions={data?.items || []}
          loading={isLoading}
          onViewDetail={handleViewDetail}
          onViewLogs={handleViewLogs}
          onTerminate={handleTerminate}
          onViewWebUI={handleViewWebUI}
        />
      </Spin>

      {data && data.total > pageSize && (
        <div style={{ marginTop: 16, textAlign: 'right' }}>
          <Pagination
            current={page}
            pageSize={pageSize}
            total={data.total}
            showSizeChanger
            showTotal={(total) => `Total ${total} executions`}
            onChange={(p, ps) => {
              setPage(p);
              setPageSize(ps);
            }}
          />
        </div>
      )}

      <LogViewer
        execution={selectedExecution}
        open={logsModalOpen}
        onClose={() => setLogsModalOpen(false)}
        onLoadLogs={loadLogs}
      />

      {/* Task execution detail modal */}
      <Modal
        title="Execution Detail"
        open={detailModalOpen}
        onCancel={() => setDetailModalOpen(false)}
        footer={[
          <Button key="close" onClick={() => setDetailModalOpen(false)}>
            Close
          </Button>,
        ]}
        width={700}
      >
        {selectedExecution && (
          <Descriptions bordered column={2} size="small">
            <Descriptions.Item label="ID" span={2}>
              <code>{selectedExecution.id}</code>
            </Descriptions.Item>
            <Descriptions.Item label="Task Name">
              {selectedExecution.task_name || '-'}
            </Descriptions.Item>
            <Descriptions.Item label="Task Type">
              <Tag color={selectedExecution.task_type === 'shell' ? 'cyan' : 'blue'}>
                {selectedExecution.task_type || '-'}
              </Tag>
            </Descriptions.Item>
            <Descriptions.Item label="Task ID">
              {selectedExecution.task_id ? (
                <code>{selectedExecution.task_id}</code>
              ) : '-'}
            </Descriptions.Item>
            <Descriptions.Item label="Workflow ID">
              {selectedExecution.workflow_id ? (
                <code>{selectedExecution.workflow_id}</code>
              ) : '-'}
            </Descriptions.Item>
            <Descriptions.Item label="Spark App ID" span={2}>
              {selectedExecution.spark_app_id || '-'}
            </Descriptions.Item>
            <Descriptions.Item label="Status">
              <Tag color={
                selectedExecution.status === 'COMPLETED' ? 'success' :
                selectedExecution.status === 'FAILED' ? 'error' :
                selectedExecution.status === 'RUNNING' ? 'processing' : 'default'
              }>
                {selectedExecution.status}
              </Tag>
            </Descriptions.Item>
            <Descriptions.Item label="Trigger">
              {selectedExecution.trigger_source}
            </Descriptions.Item>
            <Descriptions.Item label="Start Time">
              {selectedExecution.start_time || '-'}
            </Descriptions.Item>
            <Descriptions.Item label="End Time">
              {selectedExecution.end_time || '-'}
            </Descriptions.Item>
            <Descriptions.Item label="Duration">
              {selectedExecution.duration ? `${selectedExecution.duration}s` : '-'}
            </Descriptions.Item>
            <Descriptions.Item label="Retry Count">
              {selectedExecution.retry_count}
            </Descriptions.Item>
            <Descriptions.Item label="WebUI URL" span={2}>
              {selectedExecution.webui_url ? (
                <a href={selectedExecution.webui_url} target="_blank" rel="noopener noreferrer">
                  {selectedExecution.webui_url}
                </a>
              ) : '-'}
            </Descriptions.Item>
            {selectedExecution.error_message && (
              <Descriptions.Item label="Error" span={2}>
                <Typography.Text type="danger">{selectedExecution.error_message}</Typography.Text>
              </Descriptions.Item>
            )}
          </Descriptions>
        )}
      </Modal>

      {/* Workflow execution Gantt chart modal */}
      {selectedExecution && selectedExecution.workflow_id && (
        <WorkflowGantt
          execution={selectedExecution}
          open={ganttModalOpen}
          onClose={() => setGanttModalOpen(false)}
          onViewTaskDetail={handleViewTaskDetail}
        />
      )}
    </div>
  );
}

export default History;