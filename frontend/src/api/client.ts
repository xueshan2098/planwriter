import axios from 'axios';
import { message } from 'antd';

const client = axios.create({ baseURL: '/' });

client.interceptors.request.use((config) => {
  const token = localStorage.getItem('token');
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

client.interceptors.response.use(
  (res) => res,
  (error) => {
    if (error.response?.status === 401) {
      // Don't redirect if already on login page — let the page show the error
      if (!window.location.pathname.startsWith('/login')) {
        localStorage.removeItem('token');
        window.location.href = '/login';
      }
    } else if (error.response?.status >= 500) {
      message.error('服务器异常，请稍后重试');
    }
    return Promise.reject(error);
  }
);

export default client;
