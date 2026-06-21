import { useEffect } from 'react';
import { Layout } from 'antd';
import SessionList from './SessionList';
import ChatArea from './ChatArea';
import { useChat } from '../../hooks/useChat';

const { Sider, Content } = Layout;

export default function ChatPage() {
  const { loadSessions, currentSessionId } = useChat();
  useEffect(() => { loadSessions(); }, []);

  return (
    <Layout style={{ height: '100vh' }}>
      <Sider width={260} style={{ background: '#fff', borderRight: '1px solid #f0f0f0' }}>
        <SessionList />
      </Sider>
      <Content>
        {currentSessionId ? <ChatArea /> : (
          <div style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', height: '100%', color: '#999' }}>
            选择或新建一个对话
          </div>
        )}
      </Content>
    </Layout>
  );
}
