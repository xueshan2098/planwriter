import client from './client';
import type { Session, ChatMessage } from '../types';

export async function createSession(title?: string): Promise<Session> {
  const res = await client.post('/api/chat/sessions', { title: title || '新建对话' });
  return res.data;
}

export async function listSessions(): Promise<Session[]> {
  const res = await client.get('/api/chat/sessions');
  return res.data;
}

export async function getHistory(sessionId: string): Promise<ChatMessage[]> {
  const res = await client.get(`/api/chat/sessions/${sessionId}/history`);
  return res.data;
}

export async function updateSession(sessionId: string, data: { title?: string; template_id?: string }): Promise<Session> {
  const res = await client.patch(`/api/chat/sessions/${sessionId}`, data);
  return res.data;
}

export async function deleteSession(sessionId: string): Promise<void> {
  const token = localStorage.getItem('token');
  const res = await fetch(`http://localhost:8001/api/chat/sessions/${sessionId}`, {
    method: 'DELETE',
    headers: token ? { Authorization: `Bearer ${token}` } : {},
  });
  if (!res.ok) {
    const data = await res.json().catch(() => ({}));
    throw new Error((data as any).detail || '删除失败');
  }
}

export function sendMessage(
  sessionId: string, content: string,
  onMessage: (data: any) => void,
  onDone: () => void,
  onError: (err: Event) => void
): AbortController {
  const controller = new AbortController();
  const token = localStorage.getItem('token');
  fetch(`/api/chat/sessions/${sessionId}/send`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'Authorization': `Bearer ${token}` },
    body: JSON.stringify({ content }),
    signal: controller.signal,
  }).then(async (res) => {
    const reader = res.body?.getReader();
    if (!reader) return;
    const decoder = new TextDecoder();
    let buffer = '';
    while (true) {
      const { done, value } = await reader.read();
      if (done) { onDone(); break; }
      buffer += decoder.decode(value, { stream: true });
      const lines = buffer.split('\n');
      buffer = lines.pop() || '';
      for (const line of lines) {
        if (line.startsWith('data: ')) {
          try { onMessage(JSON.parse(line.slice(6))); } catch {}
        }
      }
    }
  }).catch(onError);
  return controller;
}
