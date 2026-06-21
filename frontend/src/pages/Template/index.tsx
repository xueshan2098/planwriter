import { useState, useEffect, useRef } from 'react';
import { Layout, Button, message } from 'antd';
import { PlusOutlined, UploadOutlined } from '@ant-design/icons';
import TemplateList from './TemplateList';
import VariablePanel from './VariablePanel';
import { listTemplates, createTemplate, uploadTemplate, deleteTemplate } from '../../api/template';
import type { Template } from '../../types';

const { Sider, Content } = Layout;

export default function TemplatePage() {
  const [templates, setTemplates] = useState<Template[]>([]);
  const [selected, setSelected] = useState<Template | null>(null);
  const [uploading, setUploading] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);

  useEffect(() => { listTemplates().then(setTemplates); }, []);

  const handleCreate = async () => {
    const t = await createTemplate('新模板');
    setTemplates(prev => [t, ...prev]);
    setSelected(t);
    message.success('模板已创建');
  };

  const handleUploadClick = () => {
    fileInputRef.current?.click();
  };

  const handleFileChange = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    // Validate file
    if (file.size === 0) {
      message.error('文件为空，请选择有效的 .docx 文件');
      return;
    }
    if (file.size > 50 * 1024 * 1024) {
      message.error('文件过大，请选择小于 50MB 的文件');
      return;
    }
    setUploading(true);
    try {
      const t = await uploadTemplate(file);
      setTemplates(prev => [t, ...prev]);
      message.success('模板上传成功');
    } catch (e: any) {
      const detail = e?.response?.data?.detail;
      message.error(detail || '上传失败：请确认文件为有效 .docx 格式');
    } finally {
      setUploading(false);
      if (fileInputRef.current) fileInputRef.current.value = '';
    }
  };

  const handleDelete = async (id: string) => {
    await deleteTemplate(id);
    setTemplates(prev => prev.filter(t => t.id !== id));
    if (selected?.id === id) setSelected(null);
    message.success('模板已删除');
  };

  return (
    <Layout style={{ height: '100vh' }}>
      <Sider width={240} style={{ background: '#fff', borderRight: '1px solid #f0f0f0', padding: 12 }}>
        <Button type="primary" icon={<PlusOutlined />} block onClick={handleCreate}>新建模板</Button>
        <input
          ref={fileInputRef}
          type="file"
          accept=".docx"
          style={{ display: 'none' }}
          onChange={handleFileChange}
        />
        <Button icon={<UploadOutlined />} block style={{ marginTop: 8 }} onClick={handleUploadClick} loading={uploading}>上传 .docx</Button>
        <TemplateList templates={templates} selectedId={selected?.id} onSelect={setSelected} onDelete={handleDelete} />
      </Sider>
      <Content style={{ padding: 24 }}>
        {selected ? (
          <div>
            <h2>{selected.name}</h2>
            <VariablePanel variables={selected.variables || []} />
          </div>
        ) : <div style={{ color: '#999', textAlign: 'center', marginTop: 100 }}>选择一个模板</div>}
      </Content>
    </Layout>
  );
}
