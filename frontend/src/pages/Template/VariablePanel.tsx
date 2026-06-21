import { Table, Tag } from 'antd';
import type { VariableDef } from '../../types';

const typeMap: Record<string, { color: string; label: string }> = {
  user_input: { color: 'blue', label: '用户输入' },
  ai_gen: { color: 'purple', label: 'AI 生成' },
  mixed: { color: 'orange', label: '用户+AI' },
};

export default function VariablePanel({ variables }: { variables: VariableDef[] }) {
  return (
    <Table dataSource={variables} rowKey="name" pagination={false} style={{ marginTop: 16 }}>
      <Table.Column title="变量名" dataIndex="name" />
      <Table.Column title="类型" dataIndex="type" render={(t: string) => <Tag color={typeMap[t]?.color}>{typeMap[t]?.label || t}</Tag>} />
      <Table.Column title="描述" dataIndex="description" />
      <Table.Column title="默认值" dataIndex="default_value" />
    </Table>
  );
}
