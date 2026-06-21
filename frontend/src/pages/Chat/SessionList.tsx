import { useState } from 'react';
import { Button, List, Popconfirm } from 'antd';
import { PlusOutlined, DeleteOutlined, DownOutlined, UpOutlined, LogoutOutlined } from '@ant-design/icons';
import { useChat } from '../../hooks/useChat';
import { useAuthStore } from '../../stores/authStore';
import { useNavigate } from 'react-router-dom';

const PAGE_SIZE = 6;

export default function SessionList() {
  const { sessions, currentSessionId, creating, newSession, switchSession, removeSession } = useChat();
  const { user, isAdmin, logout } = useAuthStore();
  const navigate = useNavigate();
  const [expanded, setExpanded] = useState(false);

  const displayedSessions = expanded ? sessions : sessions.slice(0, PAGE_SIZE);
  const hasMore = sessions.length > PAGE_SIZE;

  const handleLogout = () => {
    logout();
    // Force page reload to clear all cached state
    window.location.href = '/login';
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100%', padding: 12 }}>
      <Button type="primary" icon={<PlusOutlined />} block onClick={newSession} loading={creating} disabled={creating}>新建对话</Button>
      <div style={{ marginTop: 12, display: 'flex', flexDirection: 'column', gap: 4 }}>
        <Button size="small" onClick={() => navigate('/templates')}>📄 模板管理</Button>
        <Button size="small" onClick={() => navigate('/skills')}>🛠 Skill市场</Button>
        {isAdmin() && (
          <Button size="small" onClick={() => navigate('/settings')}>⚙️ 系统设置</Button>
        )}
      </div>
      <List style={{ marginTop: 12, flex: 1, overflow: 'auto' }}
        dataSource={displayedSessions}
        renderItem={(s) => (
          <List.Item onClick={() => switchSession(s.id)}
            style={{ cursor: 'pointer', padding: '8px 12px', background: s.id === currentSessionId ? '#e6f4ff' : 'transparent', borderRadius: 6, display: 'flex', alignItems: 'center' }}>
            <span style={{ flex: 1, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{s.title}</span>
            <Popconfirm title="删除此会话？" onConfirm={(e) => { e?.stopPropagation(); removeSession(s.id); }} onCancel={(e) => e?.stopPropagation()}>
              <Button size="small" type="text" danger icon={<DeleteOutlined />} onClick={(e) => e.stopPropagation()} />
            </Popconfirm>
          </List.Item>
        )}
      />
      {hasMore && (
        <Button
          type="link"
          block
          size="small"
          icon={expanded ? <UpOutlined /> : <DownOutlined />}
          onClick={() => setExpanded(!expanded)}
          style={{ marginTop: 4 }}
        >
          {expanded ? '收起' : `更多 (${sessions.length - PAGE_SIZE})`}
        </Button>
      )}
      <Popconfirm title="确定要退出登录吗？" onConfirm={handleLogout}>
        <Button
          type="text"
          icon={<LogoutOutlined />}
          style={{ marginTop: hasMore ? 4 : 12, color: '#999' }}
        >
          退出登录（{user?.display_name || user?.username || '用户'}）
        </Button>
      </Popconfirm>
    </div>
  );
}
