import client from './client';
import type { TokenResponse, User } from '../types';

export async function login(username: string, password: string): Promise<TokenResponse> {
  const res = await client.post('/api/auth/login', { username, password });
  return res.data;
}

export async function register(username: string, password: string, display_name: string): Promise<TokenResponse> {
  const res = await client.post('/api/auth/register', { username, password, display_name });
  return res.data;
}

export async function me(): Promise<User> {
  const res = await client.get('/api/auth/me');
  return res.data;
}
