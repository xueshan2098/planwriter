import { Avatar, Card, Tag } from 'antd';
import { UserOutlined, RobotOutlined } from '@ant-design/icons';
import type { ChatMessage } from '../../types';

export default function MessageBubble({ message }: { message: ChatMessage }) {
  const isUser = message.role === 'user';
  const icon = isUser ? <UserOutlined /> : <RobotOutlined />;
  const color = isUser ? '#1890ff' : '#722ed1';

  return (
    <div style={{ display: 'flex', marginBottom: 16, flexDirection: isUser ? 'row-reverse' : 'row' }}>
      <Avatar icon={icon} style={{ backgroundColor: color, flexShrink: 0 }} />
      <div style={{ maxWidth: '70%', marginLeft: isUser ? 0 : 12, marginRight: isUser ? 12 : 0 }}>
        <Card size="small" style={{ background: isUser ? '#e6f4ff' : '#fafafa' }}>
          <div style={{ whiteSpace: 'pre-wrap' }}>{message.content || '(空)'}</div>
          {message.tool_calls && (
            <div style={{ marginTop: 8 }}>
              {message.tool_calls.map((tc, i) => (
                <Tag key={i} color="green">🔧 {tc.name}</Tag>
              ))}
            </div>
          )}
        </Card>
      </div>
    </div>
  );
}
