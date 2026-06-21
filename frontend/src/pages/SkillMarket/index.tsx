import { useState, useEffect } from 'react';
import { Row, Col, Input, message, Tabs } from 'antd';
import SkillCard from './SkillCard';
import MCPServerPanel from './MCPServerPanel';
import { listSkills, installSkill, uninstallSkill, toggleSkill, configureSkill } from '../../api/skill';
import type { Skill } from '../../types';

export default function SkillMarketPage() {
  const [skills, setSkills] = useState<Skill[]>([]);
  const [installPath, setInstallPath] = useState('');

  useEffect(() => { listSkills().then(setSkills); }, []);

  const handleInstall = async () => {
    try {
      const s = await installSkill(installPath);
      setSkills([...skills, s]);
      message.success(`Skill "${s.name}" 安装成功`);
      setInstallPath('');
    } catch (e: any) { message.error(e?.response?.data?.detail || '安装失败'); }
  };

  const handleConfigure = async (id: string, config: Record<string, unknown>) => {
    const updated = await configureSkill(id, config);
    setSkills(skills.map(s => s.id === id ? { ...s, user_config: updated.user_config } : s));
  };

  return (
    <div style={{ padding: 24 }}>
      <h2>Skill & MCP 市场</h2>
      <Tabs items={[
        { key: 'skills', label: 'Skills',
          children: (
            <>
              <div style={{ marginBottom: 16 }}>
                <Input.Search value={installPath} onChange={(e) => setInstallPath(e.target.value)}
                  placeholder="本地路径 或 GitHub URL（如 https://github.com/user/repo/tree/main/skill）"
                  enterButton="安装" onSearch={handleInstall} style={{ maxWidth: 600 }} />
              </div>
              <Row gutter={[16, 16]}>
                {skills.map((s) => (
                  <Col span={8} key={s.id}>
                    <SkillCard skill={s} onToggle={() => toggleSkill(s.id).then(() => listSkills().then(setSkills))}
                      onUninstall={() => uninstallSkill(s.id).then(() => setSkills(skills.filter(x => x.id !== s.id)))}
                      onConfigure={handleConfigure} />
                  </Col>
                ))}
              </Row>
            </>
          ),
        },
        { key: 'mcp', label: 'MCP 服务器', children: <MCPServerPanel /> },
      ]} />
    </div>
  );
}
