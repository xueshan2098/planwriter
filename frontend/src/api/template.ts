import client from './client';
import type { Template } from '../types';

export async function listTemplates(type?: string): Promise<Template[]> {
  const res = await client.get('/api/templates', { params: { type } });
  return res.data;
}

export async function getTemplate(id: string): Promise<Template> {
  const res = await client.get(`/api/templates/${id}`);
  return res.data;
}

export async function createTemplate(name: string, category?: string): Promise<Template> {
  const res = await client.post('/api/templates', { name, category });
  return res.data;
}

export async function updateTemplate(id: string, data: Partial<Template>): Promise<Template> {
  const res = await client.put(`/api/templates/${id}`, data);
  return res.data;
}

export function uploadTemplate(file: File): Promise<Template> {
  return new Promise((resolve, reject) => {
    const form = new FormData();
    form.append('file', file);
    const token = localStorage.getItem('token');
    const xhr = new XMLHttpRequest();
    xhr.open('POST', 'http://localhost:8001/api/templates/upload');
    if (token) xhr.setRequestHeader('Authorization', `Bearer ${token}`);
    xhr.onload = () => {
      if (xhr.status >= 200 && xhr.status < 300) {
        resolve(JSON.parse(xhr.responseText));
      } else {
        const err: any = new Error('Upload failed');
        try { err.response = { status: xhr.status, data: JSON.parse(xhr.responseText) }; } catch {}
        reject(err);
      }
    };
    xhr.onerror = () => reject(new Error('网络错误'));
    xhr.send(form);
  });
}

export async function deleteTemplate(id: string): Promise<void> {
  await client.delete(`/api/templates/${id}`);
}
