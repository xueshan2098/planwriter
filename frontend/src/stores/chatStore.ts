import { create } from 'zustand';
import type { Session, ChatMessage } from '../types';

interface ChatState {
  sessions: Session[];
  currentSessionId: string | null;
  messages: ChatMessage[];
  streaming: boolean;
  creating: boolean;
  setSessions: (s: Session[]) => void;
  addSession: (s: Session) => void;
  setCurrentSession: (id: string) => void;
  setMessages: (msgs: ChatMessage[]) => void;
  addMessage: (m: ChatMessage) => void;
  appendContent: (content: string) => void;
  setStreaming: (v: boolean) => void;
  setCreating: (v: boolean) => void;
  updateSessionTitle: (id: string, title: string) => void;
  updateSessionTemplate: (id: string, template_id: string | null) => void;
  updateSession: (id: string, data: Partial<Session>) => void;
}

export const useChatStore = create<ChatState>((set) => ({
  sessions: [],
  currentSessionId: null,
  messages: [],
  streaming: false,
  creating: false,
  setSessions: (sessions) => set({ sessions }),
  addSession: (s) => set((st) => ({ sessions: [s, ...st.sessions] })),
  setCurrentSession: (id) => set({ currentSessionId: id, messages: [] }),
  setMessages: (messages) => set({ messages }),
  addMessage: (m) => set((st) => ({ messages: [...st.messages, m] })),
  appendContent: (content) => set((st) => {
    const msgs = [...st.messages];
    const last = msgs[msgs.length - 1];
    if (last && last.role === 'assistant') {
      msgs[msgs.length - 1] = { ...last, content: last.content + content };
    }
    return { messages: msgs };
  }),
  setStreaming: (streaming) => set({ streaming }),
  setCreating: (creating) => set({ creating }),
  updateSessionTitle: (id, title) => set((st) => ({
    sessions: st.sessions.map(s => s.id === id ? { ...s, title } : s),
  })),
  updateSessionTemplate: (id, template_id) => set((st) => ({
    sessions: st.sessions.map(s => s.id === id ? { ...s, template_id } : s),
  })),
  updateSession: (id, data) => set((st) => ({
    sessions: st.sessions.map(s => s.id === id ? { ...s, ...data } : s),
  })),
}));
