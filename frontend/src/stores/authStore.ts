import { create } from 'zustand';
import { me } from '../api/auth';

interface AuthState {
  token: string | null;
  user: { id: number; username: string; display_name: string; role: string; is_approved: boolean } | null;
  login: (username: string, password: string) => Promise<void>;
  register: (username: string, password: string, display_name: string) => Promise<void>;
  fetchUser: () => Promise<void>;
  logout: () => void;
  isAuthenticated: () => boolean;
  isAdmin: () => boolean;
}

export const useAuthStore = create<AuthState>((set, get) => ({
  token: localStorage.getItem('token'),
  user: null,
  login: async (username, password) => {
    const { login: apiLogin } = await import('../api/auth');
    const res = await apiLogin(username, password);
    localStorage.setItem('token', res.access_token);
    set({ token: res.access_token, user: { id: res.user_id, username, display_name: res.display_name, role: 'user', is_approved: true } });
    try {
      const u = await me();
      set({ user: { id: u.id, username: u.username, display_name: u.display_name, role: u.role, is_approved: u.is_approved } });
    } catch {}
  },
  register: async (username, password, display_name) => {
    const { register: apiRegister } = await import('../api/auth');
    await apiRegister(username, password, display_name);
    // Don't auto-login — user needs admin approval
  },
  fetchUser: async () => {
    try {
      const u = await me();
      set({ user: { id: u.id, username: u.username, display_name: u.display_name, role: u.role, is_approved: u.is_approved } });
    } catch {
      localStorage.removeItem('token');
      set({ token: null, user: null });
    }
  },
  logout: () => {
    localStorage.removeItem('token');
    set({ token: null, user: null });
  },
  isAuthenticated: () => !!get().token,
  isAdmin: () => get().user?.role === 'admin',
}));
