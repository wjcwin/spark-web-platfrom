import { Typography, Card, Empty } from 'antd';
import ReactMarkdown from 'react-markdown';

const { Title, Text } = Typography;

interface AIAnalysisProps {
  report?: {
    id: string;
    content: string;
    analysis_type: string;
    created_at: string;
  } | null;
  loading?: boolean;
}

function AIAnalysis({ report, loading }: AIAnalysisProps) {
  if (loading) {
    return <Card loading />;
  }

  if (!report) {
    return (
      <Empty
        description="No AI analysis available"
        image={Empty.PRESENTED_IMAGE_SIMPLE}
      />
    );
  }

  return (
    <Card
      title={
        <Title level={5} style={{ margin: 0 }}>
          AI Analysis
        </Title>
      }
      extra={<Text type="secondary">{report.analysis_type}</Text>}
    >
      <div style={{ maxHeight: 400, overflow: 'auto' }}>
        <ReactMarkdown>{report.content}</ReactMarkdown>
      </div>
    </Card>
  );
}

export default AIAnalysis;