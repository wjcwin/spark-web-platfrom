import { Form, Input, InputNumber, Button, Space, Card } from 'antd';
import { MinusCircleOutlined, PlusOutlined } from '@ant-design/icons';
import type { Task, SparkTask, ShellTask } from '@/types';

interface TaskFormProps {
  taskType: 'spark' | 'shell';
  initialValues?: Partial<Task>;
  onSubmit: (values: TaskFormValues) => void;
  onCancel?: () => void;
  loading?: boolean;
}

export interface TaskFormValues {
  name: string;
  description?: string;
  task_type: 'spark' | 'shell';
  // Spark fields
  image?: string;
  main_class?: string;
  main_application_file?: string;
  arguments?: string[];
  spark_config?: Record<string, string>;
  driver_config?: {
    cores?: number;
    memory?: string;
  };
  executor_config?: {
    cores?: number;
    memory?: string;
    instances?: number;
  };
  // Shell fields
  command?: string;
  working_directory?: string;
  timeout?: number;
  // Common fields
  retry_count?: number;
  retry_interval?: number;
  alert_channels?: string[];
}

function TaskForm({ taskType, initialValues, onSubmit, onCancel, loading }: TaskFormProps) {
  const [form] = Form.useForm();

  const handleSubmit = (values: TaskFormValues) => {
    values.task_type = taskType;
    onSubmit(values);
  };

  const isSpark = taskType === 'spark';
  const isShell = taskType === 'shell';

  const defaultValues = isSpark
    ? {
        retry_count: 0,
        retry_interval: 60,
        driver_config: { cores: 1, memory: '512m' },
        executor_config: { cores: 1, memory: '512m', instances: 1 },
        ...initialValues,
      }
    : {
        retry_count: 0,
        retry_interval: 60,
        timeout: 300,
        ...initialValues,
      };

  return (
    <Form
      form={form}
      layout="vertical"
      initialValues={defaultValues}
      onFinish={handleSubmit}
    >
      {/* Common Fields */}
      <Card title="Basic Information" style={{ marginBottom: 16 }}>
        <Form.Item
          name="name"
          label="Task Name"
          rules={[{ required: true, message: 'Please input task name' }]}
        >
          <Input placeholder="my-task-name" />
        </Form.Item>

        <Form.Item name="description" label="Description">
          <Input.TextArea rows={2} placeholder="Task description" />
        </Form.Item>
      </Card>

      {/* Spark-specific Fields */}
      {isSpark && (
        <>
          <Card title="Spark Configuration" style={{ marginBottom: 16 }}>
            <Form.Item
              name="image"
              label="Docker Image"
              rules={[{ required: true, message: 'Please input image' }]}
            >
              <Input placeholder="spark:3.4.0 or your-registry/your-image:tag" />
            </Form.Item>

            <Form.Item name="main_class" label="Main Class (Java/Scala)">
              <Input placeholder="org.apache.spark.examples.SparkPi" />
            </Form.Item>

            <Form.Item name="main_application_file" label="Main Application File (Python)">
              <Input placeholder="local:///app/main.py" />
            </Form.Item>
          </Card>

          <Card title="Arguments" style={{ marginBottom: 16 }}>
            <Form.List name="arguments">
              {(fields, { add, remove }) => (
                <>
                  {fields.map(({ key, name, ...restField }) => (
                    <Space key={key} style={{ display: 'flex', marginBottom: 8 }} align="baseline">
                      <Form.Item {...restField} name={name} style={{ flex: 1, marginBottom: 0 }}>
                        <Input placeholder="Argument" />
                      </Form.Item>
                      <MinusCircleOutlined onClick={() => remove(name)} />
                    </Space>
                  ))}
                  <Button type="dashed" onClick={() => add()} block icon={<PlusOutlined />}>
                    Add Argument
                  </Button>
                </>
              )}
            </Form.List>
          </Card>

          <Card title="Resource Configuration" style={{ marginBottom: 16 }}>
            <Form.Item label="Driver">
              <Space>
                <Form.Item name={['driver_config', 'cores']} noStyle>
                  <InputNumber min={1} max={64} placeholder="Cores" addonAfter="cores" />
                </Form.Item>
                <Form.Item name={['driver_config', 'memory']} noStyle>
                  <Input placeholder="Memory" style={{ width: 120 }} />
                </Form.Item>
              </Space>
            </Form.Item>

            <Form.Item label="Executor">
              <Space>
                <Form.Item name={['executor_config', 'instances']} noStyle>
                  <InputNumber min={1} max={100} placeholder="Instances" addonAfter="x" />
                </Form.Item>
                <Form.Item name={['executor_config', 'cores']} noStyle>
                  <InputNumber min={1} max={64} placeholder="Cores" addonAfter="cores" />
                </Form.Item>
                <Form.Item name={['executor_config', 'memory']} noStyle>
                  <Input placeholder="Memory" style={{ width: 120 }} />
                </Form.Item>
              </Space>
            </Form.Item>
          </Card>
        </>
      )}

      {/* Shell-specific Fields */}
      {isShell && (
        <Card title="Shell Configuration" style={{ marginBottom: 16 }}>
          <Form.Item
            name="command"
            label="Shell Command"
            rules={[{ required: true, message: 'Please input shell command' }]}
          >
            <Input.TextArea
              rows={4}
              placeholder="echo hello world"
            />
          </Form.Item>

          <Form.Item name="working_directory" label="Working Directory">
            <Input placeholder="/path/to/directory (default: backend/)" />
          </Form.Item>

          <Form.Item name="timeout" label="Timeout (seconds)">
            <InputNumber min={1} max={3600} />
          </Form.Item>
        </Card>
      )}

      {/* Common Retry Configuration */}
      <Card title="Retry Configuration" style={{ marginBottom: 16 }}>
        <Space>
          <Form.Item name="retry_count" label="Retry Count">
            <InputNumber min={0} max={10} />
          </Form.Item>
          <Form.Item name="retry_interval" label="Retry Interval (seconds)">
            <InputNumber min={10} max={3600} />
          </Form.Item>
        </Space>
      </Card>

      <Form.Item>
        <Space>
          <Button type="primary" htmlType="submit" loading={loading}>
            {initialValues ? 'Update' : 'Create'}
          </Button>
          {onCancel && (
            <Button onClick={onCancel}>Cancel</Button>
          )}
        </Space>
      </Form.Item>
    </Form>
  );
}

export default TaskForm;