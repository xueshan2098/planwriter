import { useState } from 'react';
import { Card, Tag, Button, Space, Popconfirm, Modal, Form, Input, message, Empty } from 'antd';
import { SettingOutlined, PlusOutlined, DeleteOutlined } from '@ant-design/icons';
import type { Skill } from '../../types';

interface KV { key: string; value: string }

function KVPair({ item, index, onChange, onRemove }: {
  item: KV; index: number; onChange: (i: number, kv: KV) => void; onRemove: (i: number) => void;
}) {
  return (
    <Space style={{ display: 'flex', marginBottom: 8 }} align="baseline">
      <Input
        placeholder="键"
        style={{ width: 180 }}
        value={item.key}
        onChange={(e) => onChange(index, { ...item, key: e.target.value })}
      />
      <Input
        placeholder="值"
        style={{ width: 220 }}
        value={item.value}
        onChange={(e) => onChange(index, { ...item, value: e.target.value })}
      />
      <Button type="text" danger icon={<DeleteOutlined />} onClick={() => onRemove(index)} />
    </Space>
  );
}

export default function SkillCard({ skill, onToggle, onUninstall, onConfigure }: {
  skill: Skill; onToggle: () => void; onUninstall: () => void;
  onConfigure: (id: string, config: Record<string, string>) => Promise<void>;
}) {
  const [configOpen, setConfigOpen] = useState(false);
  const [saving, setSaving] = useState(false);
  const [form] = Form.useForm();

  // Free-form kv state (only used when no config_schema)
  const [kvList, setKvList] = useState<KV[]>([]);

  const schema = skill.config_schema || {};
  const schemaKeys = Object.keys(schema);

  const handleOpenConfig = () => {
    if (schemaKeys.length > 0) {
      const initial: Record<string, string> = {};
      for (const [key, def] of Object.entries(schema)) {
        initial[key] = skill.user_config?.[key] || def.default || '';
      }
      form.setFieldsValue(initial);
    } else {
      // Free-form: populate kvList from user_config
      const pairs = Object.entries(skill.user_config || {}).map(([k, v]) => ({ key: k, value: String(v) }));
      setKvList(pairs.length > 0 ? pairs : []);
    }
    setConfigOpen(true);
  };

  const handleSaveConfig = async () => {
    try {
      let config: Record<string, string>;
      if (schemaKeys.length > 0) {
        config = await form.validateFields();
      } else {
        // Build from kv list, skip empty keys
        config = {};
        for (const { key, value } of kvList) {
          if (key.trim()) config[key.trim()] = value;
        }
      }
      setSaving(true);
      await onConfigure(skill.id, config);
      message.success('配置已保存');
      setConfigOpen(false);
    } catch (e: any) {
      if (e?.errorFields) return;
      message.error(e?.response?.data?.detail || '保存失败');
    } finally {
      setSaving(false);
    }
  };

  return (
    <>
      <Card
        title={skill.name}
        size="small"
        extra={<Tag color={skill.enabled ? 'green' : 'default'}>{skill.enabled ? '已启用' : '已禁用'}</Tag>}
      >
        <p>{skill.description}</p>
        <p style={{ color: '#999' }}>v{skill.version} by {skill.author}</p>
        <Space>
          <Button size="small" onClick={onToggle}>{skill.enabled ? '禁用' : '启用'}</Button>
          <Button size="small" icon={<SettingOutlined />} onClick={handleOpenConfig}>配置</Button>
          <Popconfirm title="确定卸载?" onConfirm={onUninstall}>
            <Button size="small" danger>卸载</Button>
          </Popconfirm>
        </Space>
      </Card>

      <Modal
        title={`配置 - ${skill.name}`}
        open={configOpen}
        onOk={handleSaveConfig}
        onCancel={() => setConfigOpen(false)}
        confirmLoading={saving}
        destroyOnClose
        width={520}
      >
        <div style={{ marginTop: 16 }}>
          {schemaKeys.length > 0 ? (
            <Form form={form} layout="vertical">
              {schemaKeys.map((key) => {
                const def = schema[key];
                return (
                  <Form.Item
                    key={key}
                    name={key}
                    label={key}
                    rules={def.required ? [{ required: true, message: `请输入${key}` }] : undefined}
                    extra={def.description}
                  >
                    <Input placeholder={def.description || key} />
                  </Form.Item>
                );
              })}
            </Form>
          ) : (
            <div>
              {kvList.length === 0 && (
                <Empty description="暂无配置项，点击下方按钮添加" image={Empty.PRESENTED_IMAGE_SIMPLE} style={{ marginBottom: 12 }} />
              )}
              {kvList.map((item, i) => (
                <KVPair key={i} item={item} index={i}
                  onChange={(idx, kv) => setKvList(kvList.map((x, j) => j === idx ? kv : x))}
                  onRemove={(idx) => setKvList(kvList.filter((_, j) => j !== idx))} />
              ))}
              <Button type="dashed" onClick={() => setKvList([...kvList, { key: '', value: '' }])} block icon={<PlusOutlined />}>
                添加配置项
              </Button>
            </div>
          )}
        </div>
      </Modal>
    </>
  );
}
