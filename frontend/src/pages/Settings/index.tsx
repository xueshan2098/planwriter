import { useState, useEffect } from 'react';
import { Tabs, Form, Input, Select, Button, Table, Popconfirm, message, Space, Descriptions, Tag, Badge } from 'antd';
import { PlusOutlined, DeleteOutlined, CheckOutlined } from '@ant-design/icons';
import { useAuthStore } from '../../stores/authStore';
import { useNavigate } from 'react-router-dom';
import client from '../../api/client';

interface ModelConfig {
  id: string;
  name: string;
  provider: string;
  modelId: string;
  apiKey: string;
  baseUrl: string;
  priority: number;
  enabled: boolean;
}

interface UserInfo {
  id: number;
  username: string;
  display_name: string;
  role: string;
  is_approved: boolean;
}

export default function SettingsPage() {
  const { user, fetchUser } = useAuthStore();
  const navigate = useNavigate();
  const [configs, setConfigs] = useState<ModelConfig[]>([]);
  const [loading, setLoading] = useState(false);
  const [form] = Form.useForm();

  // Admin: user management
  const [users, setUsers] = useState<UserInfo[]>([]);
  const [usersLoading, setUsersLoading] = useState(false);

  useEffect(() => {
    if (!user) fetchUser();
    loadConfigs();
  }, []);

  const loadConfigs = async () => {
    setLoading(true);
    try {
      const res = await client.get('/api/settings/models');
      setConfigs(res.data);
    } catch {
      message.error('加载模型配置失败');
    } finally {
      setLoading(false);
    }
  };

  const saveConfigs = async (updated: ModelConfig[]) => {
    try {
      await client.put('/api/settings/models', updated);
      setConfigs(updated);
    } catch {
      message.error('保存失败');
      loadConfigs();
    }
  };

  const handleAdd = async () => {
    try {
      const values = await form.validateFields();
      const cfg: ModelConfig = {
        id: Date.now().toString(),
        name: values.name,
        provider: values.provider,
        modelId: values.modelId,
        apiKey: values.apiKey || '',
        baseUrl: values.baseUrl || '',
        priority: values.priority || 1,
        enabled: true,
      };
      const updated = [...configs, cfg];
      await saveConfigs(updated);
      form.resetFields();
      message.success('已添加');
    } catch { /* validation error */ }
  };

  const handleDelete = async (id: string) => {
    const updated = configs.filter(c => c.id !== id);
    await saveConfigs(updated);
    message.success('已删除');
  };

  // --- Admin user management ---
  const adminRequest = async (method: string, path: string) => {
    const token = localStorage.getItem('token');
    if (!token) throw new Error('未登录');
    const headers: Record<string, string> = { Authorization: `Bearer ${token}` };
    if (method !== 'GET' && method !== 'DELETE') {
      headers['Content-Type'] = 'application/json';
    }
    const res = await fetch(`http://localhost:8001${path}`, { method, headers });
    if (!res.ok) {
      const data = await res.json().catch(() => ({}));
      const err: any = new Error(data.detail || `HTTP ${res.status}`);
      err.response = { status: res.status, data };
      throw err;
    }
    return res.json().catch(() => null);
  };

  const loadUsers = async () => {
    setUsersLoading(true);
    try {
      const data = await adminRequest('GET', '/api/admin/users');
      setUsers(data);
    } catch (e: any) {
      const detail = e?.response?.data?.detail || e?.message || '未知错误';
      message.error('加载用户列表失败：' + detail);
    } finally {
      setUsersLoading(false);
    }
  };

  const handleApprove = async (userId: number) => {
    try {
      await adminRequest('POST', `/api/admin/users/${userId}/approve`);
      message.success('已审批');
      loadUsers();
    } catch (e: any) {
      message.error(e?.response?.data?.detail || '审批失败');
    }
  };

  const handleDeleteUser = async (userId: number) => {
    try {
      await adminRequest('DELETE', `/api/admin/users/${userId}`);
      message.success('已删除');
      loadUsers();
    } catch (e: any) {
      message.error(e?.response?.data?.detail || '删除失败');
    }
  };

  const modelColumns = [
    { title: '名称', dataIndex: 'name', key: 'name' },
    { title: 'Provider', dataIndex: 'provider', key: 'provider', width: 100 },
    { title: 'Model ID', dataIndex: 'modelId', key: 'modelId' },
    { title: 'API Key', dataIndex: 'apiKey', key: 'apiKey', render: (v: string) => v || '(未设置)' },
    { title: '优先级', dataIndex: 'priority', key: 'priority', width: 80 },
    {
      title: '操作', key: 'actions', width: 80,
      render: (_: any, record: ModelConfig) => (
        <Popconfirm title="确认删除？" onConfirm={() => handleDelete(record.id)}>
          <Button size="small" danger icon={<DeleteOutlined />} />
        </Popconfirm>
      ),
    },
  ];

  const userColumns = [
    { title: '用户名', dataIndex: 'username', key: 'username' },
    { title: '显示名', dataIndex: 'display_name', key: 'display_name' },
    {
      title: '角色', dataIndex: 'role', key: 'role', width: 80,
      render: (v: string) => <Tag color={v === 'admin' ? 'red' : 'blue'}>{v}</Tag>,
    },
    {
      title: '状态', dataIndex: 'is_approved', key: 'is_approved', width: 100,
      render: (v: boolean) => v ? <Badge status="success" text="已审批" /> : <Badge status="processing" text="待审批" />,
    },
    {
      title: '操作', key: 'actions', width: 140,
      render: (_: any, record: UserInfo) => (
        <Space>
          {!record.is_approved && (
            <Popconfirm title="确认审批通过？" onConfirm={() => handleApprove(record.id)}>
              <Button size="small" type="primary" icon={<CheckOutlined />}>通过</Button>
            </Popconfirm>
          )}
          {record.role !== 'admin' && (
            <Popconfirm title="确认删除该用户？相关数据将被清除" onConfirm={() => handleDeleteUser(record.id)}>
              <Button size="small" danger icon={<DeleteOutlined />} />
            </Popconfirm>
          )}
        </Space>
      ),
    },
  ];

  const tabs = [
    {
      key: 'models', label: '模型配置',
      children: (
        <div>
          <Form form={form} layout="inline" style={{ marginBottom: 16 }}
            autoComplete="off"
            initialValues={{ provider: 'bailian', priority: 1 }}
          >
            <Form.Item label="名称" name="name" rules={[{ required: true, message: '请输入' }]}>
              <Input placeholder="配置名称" autoComplete="off" />
            </Form.Item>
            <Form.Item label="Provider" name="provider" rules={[{ required: true }]}>
              <Select options={[
                { label: '百炼', value: 'bailian' },
                { label: 'OpenAI', value: 'openai' },
                { label: 'DeepSeek', value: 'deepseek' },
                { label: 'Ollama', value: 'ollama' },
              ]} style={{ width: 110 }} />
            </Form.Item>
            <Form.Item label="Model ID" name="modelId" rules={[{ required: true, message: '请输入' }]}>
              <Input placeholder="qwen-max" autoComplete="off" />
            </Form.Item>
            <Form.Item label="API Key" name="apiKey">
              <Input.Password placeholder="API Key" autoComplete="new-password" />
            </Form.Item>
            <Form.Item label="优先级" name="priority">
              <Input type="number" style={{ width: 70 }} min={1} max={99} />
            </Form.Item>
            <Form.Item>
              <Button type="primary" icon={<PlusOutlined />} onClick={handleAdd}>添加</Button>
            </Form.Item>
          </Form>
          <Table
            dataSource={configs}
            columns={modelColumns}
            rowKey="id"
            pagination={false}
            loading={loading}
            locale={{ emptyText: '暂无模型配置' }}
          />
        </div>
      ),
    },
    {
      key: 'account', label: '账户',
      children: (
        <div style={{ maxWidth: 400 }}>
          <Descriptions column={1} bordered size="small">
            <Descriptions.Item label="用户名">{user?.username || '—'}</Descriptions.Item>
            <Descriptions.Item label="显示名称">{user?.display_name || '—'}</Descriptions.Item>
            <Descriptions.Item label="角色">{user?.role || '—'}</Descriptions.Item>
          </Descriptions>
        </div>
      ),
    },
  ];

  // Add user management tab for admin
  if (user?.role === 'admin') {
    tabs.push({
      key: 'users', label: '用户管理',
      children: (
        <div>
          <Button type="primary" onClick={loadUsers} loading={usersLoading} style={{ marginBottom: 16 }}>
            刷新列表
          </Button>
          <Table
            dataSource={users}
            columns={userColumns}
            rowKey="id"
            pagination={false}
            loading={usersLoading}
            locale={{ emptyText: '点击"刷新列表"加载用户' }}
          />
        </div>
      ),
    });
  }

  return (
    <div style={{ padding: 24 }}>
      <h2>系统设置</h2>
      <Tabs items={tabs} />
    </div>
  );
}
