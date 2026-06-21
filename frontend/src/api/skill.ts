import client from './client';
import type { Skill } from '../types';

export async function listSkills(): Promise<Skill[]> {
  return (await client.get('/api/skills')).data;
}

export async function installSkill(packagePath: string): Promise<Skill> {
  return (await client.post('/api/skills/install', null, { params: { package_path: packagePath } })).data;
}

export async function uninstallSkill(id: string) {
  await client.delete(`/api/skills/${id}`);
}

export async function toggleSkill(id: string): Promise<Skill> {
  return (await client.post(`/api/skills/${id}/toggle`)).data;
}

export async function configureSkill(id: string, config: Record<string, unknown>): Promise<Skill> {
  return (await client.put(`/api/skills/${id}/config`, config)).data;
}
