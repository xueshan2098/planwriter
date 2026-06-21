import client from './client';
import type { DocTask } from '../types';

export async function generateWord(sessionId: string, templateId: string, projectName: string, version: number = 1): Promise<DocTask> {
  const res = await client.post('/api/doc/generate/word', null, {
    params: { session_id: sessionId, template_id: templateId, project_name: projectName, version }
  });
  return res.data;
}

export async function generatePPTX(sessionId: string, projectName: string, version: number = 1): Promise<DocTask> {
  const res = await client.post('/api/doc/generate/pptx', null, {
    params: { session_id: sessionId, project_name: projectName, version }
  });
  return res.data;
}

export async function getTaskStatus(taskId: string): Promise<DocTask> {
  const res = await client.get(`/api/doc/task/${taskId}`);
  return res.data;
}

export function downloadUrl(taskId: string): string {
  return `/api/doc/download/${taskId}`;
}
