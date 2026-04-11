import { useEffect, useState } from 'react';
import { Modal, Typography, Spin, Empty, Alert, Descriptions, Tag } from 'antd';
import dayjs from 'dayjs';
import type { ExecutionRecord } from '@/types';

const { Text, Paragraph } = Typography;

interface LogViewerProps {
  execution: ExecutionRecord | null;
  open: boolean;
  onClose: () => void;
  onLoadLogs: (executionId: string) => Promise<string>;
}

const statusColors: Record<string, string> = {
  PENDING: 'default',
  SUBMITTED: 'processing',
  RUNNING: 'processing',
  COMPLETED: 'success',
  FAILED: 'error',
  RETRYING: 'warning',
  TERMINATED: 'default',
};

function LogViewer({ execution, open, onClose, onLoadLogs }: LogViewerProps) {
  const [logs, setLogs] = useState<string>('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (open && execution) {
      // Use stored logs if available, otherwise fetch
      if (execution.logs) {
        setLogs(execution.logs);
        setLoading(false);
      } else {
        setLoading(true);
        setError(null);
        onLoadLogs(execution.id)
          .then(fetchedLogs => {
            setLogs(fetchedLogs);
          })
          .catch(err => {
            setError(err.message || 'Failed to load logs');
          })
          .finally(() => {
            setLoading(false);
          });
      }
    }
  }, [open, execution, onLoadLogs]);

  const handleClose = () => {
    setLogs('');
    setError(null);
    onClose();
  };

  return (
    <Modal
      title={`Execution Logs - ${execution?.spark_app_id || execution?.id?.slice(0, 8)}`}
      open={open}
      onCancel={handleClose}
      footer={null}
      width={900}
    >
      {execution && (
        <Descriptions size="small" column={4} style={{ marginBottom: 16 }}>
          <Descriptions.Item label="Status">
            <Tag color={statusColors[execution.status]}>{execution.status}</Tag>
          </Descriptions.Item>
          <Descriptions.Item label="Trigger">{execution.trigger_source}</Descriptions.Item>
          <Descriptions.Item label="Start">
            {execution.start_time ? dayjs(execution.start_time).format('YYYY-MM-DD HH:mm:ss') : '-'}
          </Descriptions.Item>
          <Descriptions.Item label="Duration">
            {execution.duration ? `${execution.duration}s` : '-'}
          </Descriptions.Item>
        </Descriptions>
      )}

      {error && (
        <Alert type="error" message={error} style={{ marginBottom: 16 }} />
      )}

      {loading ? (
        <div style={{ textAlign: 'center', padding: 40 }}>
          <Spin size="large" />
          <Text type="secondary" style={{ display: 'block', marginTop: 16 }}>
            Loading logs...
          </Text>
        </div>
      ) : logs ? (
        <div
          style={{
            backgroundColor: '#1e1e1e',
            color: '#d4d4d4',
            padding: 16,
            borderRadius: 4,
            maxHeight: 500,
            overflow: 'auto',
            fontFamily: 'Consolas, Monaco, monospace',
            fontSize: 12,
          }}
        >
          <pre style={{ margin: 0, whiteSpace: 'pre-wrap', wordBreak: 'break-all' }}>
            {logs}
          </pre>
        </div>
      ) : (
        <Empty description="No logs available" />
      )}
    </Modal>
  );
}

export default LogViewer;