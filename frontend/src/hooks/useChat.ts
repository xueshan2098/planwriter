import { useCallback, useRef } from 'react';
import { useChatStore } from '../stores/chatStore';
import { sendMessage, createSession, listSessions, getHistory, deleteSession } from '../api/chat';
import type { ChatMessage } from '../types';

export function useChat() {
  const store = useChatStore();
  const abortRef = useRef<AbortController | null>(null);

  const loadSessions = useCallback(async () => {
    const sessions = await listSessions();
    store.setSessions(sessions);
  }, []);

  const newSession = useCallback(async () => {
    store.setCreating(true);
    try {
      const s = await createSession();
      store.addSession(s);
      store.setCurrentSession(s.id);
    } catch {
      // error already handled by axios interceptor (shows message)
    } finally {
      store.setCreating(false);
    }
  }, []);

  const switchSession = useCallback(async (id: string) => {
    store.setCurrentSession(id);
    const history = await getHistory(id);
    useChatStore.setState({ messages: history });
  }, []);

  const send = useCallback((content: string) => {
    const sid = store.currentSessionId;
    if (!sid) return;

    // Use getState() for fresh sessions — avoids stale closure
    const sessions = useChatStore.getState().sessions;
    const current = sessions.find(s => s.id === sid);
    if (current && current.title === '新建对话') {
      const title = content.length > 20 ? content.slice(0, 20) + '...' : content;
      store.updateSessionTitle(sid, title);
    }

    const userMsg: ChatMessage = {
      id: Date.now(), session_id: sid, role: 'user',
      content, tool_calls: null, tokens: 0, created_at: new Date().toISOString()
    };
    store.addMessage(userMsg);
    store.setStreaming(true);

    const aiMsg: ChatMessage = {
      id: Date.now() + 1, session_id: sid, role: 'assistant',
      content: '', tool_calls: null, tokens: 0, created_at: new Date().toISOString()
    };
    store.addMessage(aiMsg);

    abortRef.current = sendMessage(sid, content,
      (data) => {
        if (data.type === 'text') store.appendContent(data.content);
        else if (data.type === 'error') store.appendContent(data.content);
        else if (data.type === 'done') store.setStreaming(false);
      },
      () => { store.setStreaming(false); abortRef.current = null; },
      () => { store.setStreaming(false); abortRef.current = null; },
    );
  }, [store.currentSessionId]);

  const stop = useCallback(() => {
    if (abortRef.current) {
      abortRef.current.abort();
      abortRef.current = null;
      store.setStreaming(false);
    }
  }, []);

  const removeSession = useCallback(async (id: string) => {
    await deleteSession(id);
    store.setSessions(store.sessions.filter(s => s.id !== id));
    if (store.currentSessionId === id) {
      store.setCurrentSession('');
    }
  }, [store.sessions, store.currentSessionId]);

  return { ...store, loadSessions, newSession, switchSession, send, stop, removeSession };
}
