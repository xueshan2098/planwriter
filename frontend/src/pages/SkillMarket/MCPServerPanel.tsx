import { useState } from 'react';
import { Table, Button, Tag, Input, Space, message } from 'antd';
import client from '../../api/client';
import type { MCPServer } from '../../types';

export default function MCPServerPanel() {
  const [servers, setServers] = useState<MCPServer[]>([]);
  const [name, setName] = useState('');
  const [command, setCommand] = useState('');

  const handleAdd = async () => {
    try {
      const res = await client.post('/api/mcp/servers', { name, command });
      setServers([...servers, res.data]);
      message.success('MCP 服务器已添加');
      setName(''); setCommand('');
    } catch (e: any) { message.error(e?.response?.data?.detail || '添加失败'); }
  };

  return (
    <div>
      <Space style={{ marginBottom: 16 }}>
        <Input placeholder="服务器名称" value={name} onChange={(e) => setName(e.target.value)} />
        <Input placeholder="启动命令" value={command} onChange={(e) => setCommand(e.target.value)} />
        <Button type="primary" onClick={handleAdd}>添加</Button>
      </Space>
      <Table dataSource={servers} rowKey="id" pagination={false}>
        <Table.Column title="名称" dataIndex="name" />
        <Table.Column title="命令" dataIndex="command" />
        <Table.Column title="状态" dataIndex="status" render={(s: string) => (
          <Tag color={s === 'running' ? 'green' : s === 'error' ? 'red' : 'default'}>{s}</Tag>
        )} />
      </Table>
    </div>
  );
}
