import { useState, useRef, useEffect } from 'react';
import { Input, Button, Space, Select, message } from 'antd';
import { SendOutlined, FileWordOutlined, FilePptOutlined } from '@ant-design/icons';
import { useChat } from '../../hooks/useChat';
import { useChatStore } from '../../stores/chatStore';
import { generateWord, generatePPTX, downloadUrl } from '../../api/doc';
import { updateSession } from '../../api/chat';
import { listTemplates } from '../../api/template';
import type { Template } from '../../types';
import MessageBubble from './MessageBubble';

export default function ChatArea() {
  const { messages, streaming, send, stop, currentSessionId, sessions } = useChat();
  const [input, setInput] = useState('');
  const bottomRef = useRef<HTMLDivElement>(null);
  const [exportingWord, setExportingWord] = useState(false);
  const [exportingPptx, setExportingPptx] = useState(false);
  const [templates, setTemplates] = useState<Template[]>([]);

  const [planName, setPlanName] = useState('');

  useEffect(() => { bottomRef.current?.scrollIntoView({ behavior: 'smooth' }); }, [messages]);

  const currentSession = sessions.find(s => s.id === currentSessionId);

  // Sync plan name from session
  useEffect(() => {
    if (currentSession) {
      setPlanName(currentSession.title);
    }
  }, [currentSession?.title]);

  // Load templates on mount
  useEffect(() => {
    listTemplates().then(setTemplates).catch(() => {});
  }, []);

  const handleSend = () => {
    if (!input.trim() || streaming) return;
    send(input.trim());
    setInput('');
  };

  const handlePlanNameBlur = async () => {
    if (!currentSessionId || !planName.trim()) {
      setPlanName(currentSession?.title || '未命名方案');
      return;
    }
    if (planName.trim() === currentSession?.title) return;
    try {
      await updateSession(currentSessionId, { title: planName.trim() });
      useChatStore.getState().updateSessionTitle(currentSessionId, planName.trim());
    } catch {
      message.error('保存方案名称失败');
      setPlanName(currentSession?.title || '未命名方案');
    }
  };

  const handlePlanNameKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter') {
      (e.target as HTMLInputElement).blur();
    }
  };

  const handleTemplateChange = async (templateId: string | undefined) => {
    if (!currentSessionId) return;
    const tid = templateId || null;
    useChatStore.getState().updateSessionTemplate(currentSessionId, tid);
    try {
      await updateSession(currentSessionId, { template_id: tid });
    } catch {
      message.error('保存模板选择失败');
      useChatStore.getState().updateSessionTemplate(currentSessionId, currentSession?.template_id ?? null);
    }
  };

  const handleExportWord = async () => {
    if (!currentSessionId) { message.warning('请先选择会话'); return; }
    const tid = currentSession?.template_id || templates[0]?.id;
    if (!tid) { message.warning('请先在顶部选择模板'); return; }
    setExportingWord(true);
    try {
      const task = await generateWord(currentSessionId, tid, planName || currentSession?.title || '未命名方案');
      if (task.status === 'done') {
        const a = document.createElement('a');
        a.href = downloadUrl(task.id);
        a.download = '';
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        message.success('Word 已生成');
      }
    } catch { /* error handled by interceptor */ }
    finally { setExportingWord(false); }
  };

  const handleExportPPTX = async () => {
    if (!currentSessionId) { message.warning('请先选择会话'); return; }
    setExportingPptx(true);
    try {
      const task = await generatePPTX(currentSessionId!, planName || currentSession?.title || '未命名方案');
      if (task.status === 'done') {
        window.open(downloadUrl(task.id));
        message.success('PPTX 已生成');
      }
    } catch { /* error handled by interceptor */ }
    finally { setExportingPptx(false); }
  };

  if (!currentSessionId) {
    return (
      <div style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', height: '100%', color: '#999' }}>
        选择或新建一个对话
      </div>
    );
  }

  const busy = exportingWord || exportingPptx;

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100%' }}>
      {/* Top bar */}
      <div style={{
        padding: '10px 24px', borderBottom: '1px solid #f0f0f0',
        display: 'flex', alignItems: 'center', gap: 12, flexWrap: 'wrap'
      }}>
        <span style={{ fontSize: 13, color: '#666', whiteSpace: 'nowrap' }}>方案名称</span>
        <Input
          value={planName}
          onChange={(e) => setPlanName(e.target.value)}
          onBlur={handlePlanNameBlur}
          onKeyDown={handlePlanNameKeyDown}
          placeholder="输入方案名称"
          style={{ width: 200 }}
          size="small"
          disabled={!currentSessionId}
        />

        <span style={{ fontSize: 13, color: '#666', whiteSpace: 'nowrap' }}>选择模板</span>
        <Select
          placeholder="选择模板"
          value={currentSession?.template_id || undefined}
          onChange={handleTemplateChange}
          allowClear
          style={{ minWidth: 180 }}
          size="small"
          disabled={!currentSessionId}
          options={templates.map(t => ({ label: t.name, value: t.id }))}
        />

        <div style={{ flex: 1 }} />

        <Space>
          <Button icon={<FileWordOutlined />} size="small" onClick={handleExportWord}
            loading={exportingWord} disabled={!currentSessionId || busy}>DOCX</Button>
          <Button icon={<FilePptOutlined />} size="small" onClick={handleExportPPTX}
            loading={exportingPptx} disabled={!currentSessionId || busy}>PPTX</Button>
        </Space>
      </div>

      {/* Messages area */}
      <div style={{ flex: 1, overflow: 'auto', padding: 24 }}>
        {messages.map((m) => <MessageBubble key={m.id} message={m} />)}
        <div ref={bottomRef} />
      </div>

      {/* Input area */}
      <div style={{ padding: '16px 24px', borderTop: '1px solid #f0f0f0' }}>
        <Space.Compact style={{ width: '100%' }}>
          <Input.TextArea value={input} onChange={(e) => setInput(e.target.value)}
            onPressEnter={(e) => { e.preventDefault(); handleSend(); }}
            placeholder="输入方案需求..." autoSize={{ minRows: 1, maxRows: 4 }} disabled={streaming} />
          {streaming ? (
            <Button danger onClick={stop}>停止</Button>
          ) : (
            <Button type="primary" icon={<SendOutlined />} onClick={handleSend}>发送</Button>
          )}
        </Space.Compact>
      </div>
    </div>
  );
}
