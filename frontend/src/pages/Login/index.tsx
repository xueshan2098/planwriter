import { useState } from 'react';
import { Form, Input, Button, Card, Tabs, message } from 'antd';
import { UserOutlined, LockOutlined } from '@ant-design/icons';
import { useAuthStore } from '../../stores/authStore';
import { useNavigate } from 'react-router-dom';

export default function LoginPage() {
  const { login, register } = useAuthStore();
  const navigate = useNavigate();
  const [loading, setLoading] = useState(false);

  const handleLogin = async (values: { username: string; password: string }) => {
    setLoading(true);
    try {
      await login(values.username, values.password);
      message.success('登录成功');
      navigate('/chat');
    } catch (e: unknown) {
      const err = e as { response?: { data?: { detail?: string } } };
      message.error(err?.response?.data?.detail || '登录失败');
    } finally { setLoading(false); }
  };

  const handleRegister = async (values: { username: string; password: string; display_name: string }) => {
    setLoading(true);
    try {
      await register(values.username, values.password, values.display_name);
      message.success('注册成功，请等待管理员审批后登录');
    } catch (e: unknown) {
      const err = e as { response?: { data?: { detail?: string } } };
      message.error(err?.response?.data?.detail || '注册失败');
    } finally { setLoading(false); }
  };

  return (
    <div style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', minHeight: '100vh', background: '#f0f2f5' }}>
      <Card title="PlanWriter 方案编制专家" style={{ width: 440 }}>
        <Tabs items={[
          {
            key: 'login', label: '登录',
            children: (
              <Form onFinish={handleLogin}>
                <Form.Item name="username" rules={[{ required: true, message: '请输入用户名' }]}>
                  <Input prefix={<UserOutlined />} placeholder="用户名" />
                </Form.Item>
                <Form.Item name="password" rules={[{ required: true, message: '请输入密码' }]}>
                  <Input.Password prefix={<LockOutlined />} placeholder="密码" />
                </Form.Item>
                <Button type="primary" htmlType="submit" loading={loading} block>登录</Button>
              </Form>
            ),
          },
          {
            key: 'register', label: '注册',
            children: (
              <Form onFinish={handleRegister}>
                <Form.Item name="display_name" rules={[{ required: true, message: '请输入显示名称' }]}>
                  <Input placeholder="显示名称" />
                </Form.Item>
                <Form.Item name="username" rules={[{ required: true, message: '请输入用户名' }]}>
                  <Input placeholder="用户名" />
                </Form.Item>
                <Form.Item name="password" rules={[{ required: true, min: 6, message: '密码至少6位' }]}>
                  <Input.Password placeholder="密码" />
                </Form.Item>
                <Button type="primary" htmlType="submit" loading={loading} block>注册</Button>
              </Form>
            ),
          },
        ]} />
      </Card>
    </div>
  );
}
