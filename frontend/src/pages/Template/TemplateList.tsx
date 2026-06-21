import { List, Tag, Button, Popconfirm } from 'antd';
import { FileTextOutlined, DeleteOutlined } from '@ant-design/icons';
import type { Template } from '../../types';

export default function TemplateList({ templates, selectedId, onSelect, onDelete }: {
  templates: Template[]; selectedId?: string; onSelect: (t: Template) => void;
  onDelete: (id: string) => void;
}) {
  return (
    <List style={{ marginTop: 12 }}
      dataSource={templates}
      renderItem={(t) => (
        <List.Item onClick={() => onSelect(t)} style={{
          cursor: 'pointer', padding: '8px 12px',
          background: t.id === selectedId ? '#e6f4ff' : 'transparent',
          borderRadius: 6, display: 'flex', alignItems: 'center', gap: 8,
        }}>
          <FileTextOutlined />
          <span style={{ flex: 1 }}>{t.name}</span>
          <Tag color={t.type === 'preset' ? 'blue' : 'green'}>{t.type === 'preset' ? '预设' : '自定义'}</Tag>
          <Popconfirm title="确认删除此模板？" onConfirm={(e) => { e?.stopPropagation(); onDelete(t.id); }} onCancel={(e) => e?.stopPropagation()}>
            <Button size="small" danger icon={<DeleteOutlined />} onClick={(e) => e.stopPropagation()} />
          </Popconfirm>
        </List.Item>
      )}
    />
  );
}
