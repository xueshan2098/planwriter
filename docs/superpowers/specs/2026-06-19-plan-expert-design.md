# 方案编制专家 — 设计规格说明书

> **版本**: v1.0  
> **日期**: 2026-06-19  
> **状态**: Draft — 待用户审核

---

## 1. 项目概述

### 1.1 项目目标

构建一个面向技术工程师的智能体系统，通过多轮对话辅助编写"项目建设方案"，自动生成 Word 和 PPTX 文档。

### 1.2 用户画像 & 部署模式

- **用户**: 技术工程师，需要深度技术参数配置和模板管理能力
- **部署**: 局域网服务器，3-10 人小团队共享使用
- **认证**: 简单 JWT 登录 + 多用户会话隔离

### 1.3 核心需求

| 类别 | 功能 | 优先级 |
|------|------|--------|
| 通用 | 多轮对话记忆（会话级） | P0 |
| 通用 | Tool 工具调用 | P0 |
| 通用 | MCP 调用 | P0 |
| 通用 | Skill 安装 | P1 |
| 业务 | 模型选择与配置 | P0 |
| 业务 | 模板选择及编辑 | P0 |
| 业务 | 建设方案 Word 自动生成 | P0 |
| 业务 | 一键生成 PPTX | P1 |

---

## 2. 技术架构

### 2.1 架构选型：实用单体

```
┌─────────────────────────────────────────────────────────┐
│              React 18 + Vite 6 + TypeScript              │
│   Chat  │  Template  │  DocGen  │  Marketplace  │  Auth  │
└──────────────────────┬──────────────────────────────────┘
                       │ HTTP + SSE
┌──────────────────────┴──────────────────────────────────┐
│                  FastAPI 后端                             │
│                                                          │
│  API Router (chat / template / doc / skill / auth)       │
│                                                          │
│  ┌──────────┐ ┌───────────┐ ┌──────────┐ ┌───────────┐ │
│  │ Chat     │ │ Template  │ │ DocGen   │ │ Skill/MCP │ │
│  │ Service  │ │ Service   │ │ Service  │ │ Engine    │ │
│  └────┬─────┘ └─────┬─────┘ └────┬─────┘ └─────┬─────┘ │
│       └─────────────┼────────────┼─────────────┘        │
│               ┌─────┴─────┐ ┌───┴──────┐               │
│               │ LLM Router │ │ SQLite   │               │
│               └───────────┘ └──────────┘               │
└─────────────────────────────────────────────────────────┘
```

### 2.2 技术栈明细

**前端:**

| 层 | 选型 | 理由 |
|----|------|------|
| 框架 | React 18 + TypeScript | 用户指定 |
| 构建 | Vite 6 | 用户指定 |
| UI 组件库 | Ant Design 5 | 企业级后台，表单/布局丰富 |
| 状态管理 | Zustand | 轻量，样板代码少 |
| 路由 | React Router v7 | 标准选择 |
| 富文本编辑器 | TipTap (ProseMirror) | 模板需要结构化编辑 |
| 文档预览 | docx-preview / iframe | 在线预览 |
| HTTP | axios + SSE | 聊天流式响应 |

**后端:**

| 层 | 选型 | 理由 |
|----|------|------|
| 框架 | FastAPI + Uvicorn | 用户指定，原生 async + SSE |
| ORM | SQLAlchemy 2.0 (async) + aiosqlite | 搭配 FastAPI 最成熟 |
| LLM 客户端 | httpx + OpenAI SDK | 统一多 provider 接口 |
| Word 生成 | python-docx + docxtpl | 模板填充型 |
| PPTX 生成 | python-pptx | 从模板构建幻灯片 |
| 认证 | python-jose (JWT) | 简单 token 认证 |
| 异步任务 | FastAPI BackgroundTasks | 文档生成异步处理 |

### 2.3 项目目录结构

**后端:**
```
backend/
├── app/
│   ├── api/              # 路由层
│   │   ├── chat.py
│   │   ├── template.py
│   │   ├── doc.py
│   │   ├── skill.py
│   │   └── auth.py
│   ├── services/         # 业务逻辑层
│   │   ├── chat.py
│   │   ├── llm/
│   │   │   ├── base.py          # Provider 抽象基类
│   │   │   ├── bailian.py
│   │   │   ├── openai.py
│   │   │   ├── deepseek.py
│   │   │   ├── ollama.py
│   │   │   └── router.py        # 模型路由/fallback
│   │   ├── template.py
│   │   ├── docgen/
│   │   │   ├── word.py
│   │   │   └── pptx.py
│   │   ├── skill.py
│   │   ├── mcp_engine.py
│   │   └── auth.py
│   ├── models/           # SQLAlchemy 模型
│   ├── schemas/          # Pydantic schemas
│   ├── core/
│   │   ├── config.py
│   │   └── security.py
│   └── main.py
├── skills/               # 已安装的 Skill 目录
├── templates/            # Word/PPTX 模板文件
├── mcp-configs/          # MCP 配置文件
└── data/                 # SQLite DB + 上传文件
```

**前端:**
```
frontend/
├── src/
│   ├── pages/
│   │   ├── Chat/           # 对话页（主界面）
│   │   ├── Template/       # 模板管理页
│   │   ├── DocGen/         # 文档生成页
│   │   ├── SkillMarket/    # Skill/MCP 市场
│   │   ├── Settings/       # 模型配置/系统设置
│   │   └── Login/          # 登录页
│   ├── components/
│   │   ├── Chat/           # Chat UI 组件
│   │   ├── Template/       # 模板编辑器组件
│   │   └── shared/         # 通用组件
│   ├── stores/             # Zustand stores
│   ├── hooks/              # 自定义 hooks
│   ├── api/                # API 调用封装
│   └── types/              # TypeScript 类型
└── vite.config.ts
```

---

## 3. 前端设计

### 3.1 页面结构

```
┌─────────────────────────────────────────────────────────┐
│  侧边栏                       │  主内容区                  │
│ ┌──────────────────────────┐ │                           │
│ │ 🏠 新建对话               │ │                           │
│ │ 📋 历史对话               │ │    当前选中页面内容         │
│ │ 📄 模板管理               │ │                           │
│ │ 🛠 Skill市场              │ │                           │
│ │ ⚙️ 系统设置               │ │                           │
│ └──────────────────────────┘ │                           │
└─────────────────────────────────────────────────────────┘
```

### 3.2 页面 1：对话页（主工作区）

核心交互：
- 顶部栏：模型切换（对话中途可切换）、模板选择下拉
- 消息气泡：展示用户/AI/工具调用结果，工具调用可展开查看详情
- 流式输出 + 中断/重试按钮
- 底部操作栏：上传参考文件（PDF/Word）、预览文档、下载 Word、下载 PPTX
- 多轮对话上下文通过侧边栏"历史对话"切换

### 3.3 页面 2：模板管理

核心交互：
- 左侧模板列表（预设 + 用户自定义）
- 右侧 TipTap 富文本编辑器，支持结构化模板编辑
- 变量面板：列出模板中所有占位符变量
- 变量类型：`用户输入` | `AI 生成` | `用户输入 + AI 辅助`
- 支持上传 .docx 解析为模板，支持导出 .docx

### 3.4 页面 3：Skill/MCP 市场

核心交互：
- 分类浏览：全部 / 已安装 / 官方 / 社区
- Skill 卡片：名称、版本、简介、安装/配置按钮
- MCP 服务器管理：添加/启动/停止，显示运行状态
- Skill 安装流程：浏览 → 安装 → 配置 → 对话中激活

### 3.5 页面 4：系统设置

- 模型配置：添加/编辑/删除 provider 及模型，设置优先级
- 用户管理：团队成员的增删
- 系统参数：会话过期时间、最大工具调用轮次等

### 3.6 页面 5：登录页

- 用户名/密码登录
- 简单注册（管理员审批或开放注册）

---

## 4. 后端服务设计

### 4.1 Chat Service（对话服务）

```
ChatService
├── create_session(user_id, title?) → session_id
├── send_message(session_id, content) → SSE Stream
│   └── 内部流程:
│       1. 加载会话历史 (内存 dict)
│       2. 注入系统 Prompt (模型配置 + 激活 Skill + 模板上下文)
│       3. 构建 Tool 列表 (内置工具 + MCP 工具 + Skill 工具)
│       4. 调用 LLM Router → 流式返回
│       5. 解析 Tool Call → 执行 → 结果注入 → 继续 LLM
│       6. 消息写入历史
├── get_history(session_id) → Message[]
├── list_sessions(user_id) → Session[]
└── delete_session(session_id)
```

**系统 Prompt 组装顺序:**
```
base_system_prompt
  + 当前模型配置（temperature、max_tokens 等）
  + 激活的 Skill prompts
  + 当前模板的结构信息（章节大纲、变量列表）
  + MCP 工具的简短描述
```

### 4.2 LLM Router（模型路由）

```
LLMRouter
├── list_providers() → ProviderInfo[]
├── list_models(provider?) → ModelInfo[]
├── chat(model, messages, tools, stream) → SSE Stream
├── chat_with_fallback(model, messages, tools) → Response
│   └── 依次尝试: 主模型 → 同 provider 备选 → 其他 provider
└── health_check(provider) → bool
```

**Provider 抽象接口:**
```python
class BaseProvider(ABC):
    @abstractmethod
    async def chat(self, model: str, messages: list,
                   tools: list | None, stream: bool) -> AsyncIterator[Chunk]:
        ...
    
    @abstractmethod
    async def list_models(self) -> list[ModelInfo]:
        ...
    
    @abstractmethod
    async def health(self) -> bool:
        ...
```

**支持的 Provider:**
- BaiLian (阿里云百炼): qwen-max, qwen-plus, qwen-turbo...
- OpenAI: gpt-4o, gpt-4.1...
- DeepSeek: deepseek-chat, deepseek-reasoner
- Ollama: 本地部署的任意模型

### 4.3 Template Service（模板服务）

```
TemplateService
├── list_templates(type: "preset"|"user") → Template[]
├── get_template(id) → TemplateDetail
├── create_template(name, file?) → Template
├── update_template(id, content, variables) → Template
├── delete_template(id)
├── upload_template(file.docx) → Template
│   └── 解析 .docx → 提取占位符 → 转换为内部 JSON 结构
├── export_template(id) → file.docx
└── get_variables(template_id) → Variable[]
```

**模板内部结构:** JSON（章节树 + 变量定义 + 样式元数据），与 .docx 双向转换。

### 4.4 DocGen Service（文档生成）

```
DocGenService
├── generate_word(session_id, template_id) → Task
│   └── 流程:
│       1. 加载模板结构
│       2. 遍历章节 → 对每个变量:
│          - user 类型 → 直接取用户输入
│          - ai 类型 → LLM 根据上下文生成
│          - mixed 类型 → 取用户草稿 + LLM 润色
│       3. python-docx 渲染模板
│       4. 保存到 outputs/{session_id}/{project_name}v{version}.docx
│
├── generate_pptx(session_id, template_id) → Task
│   └── 流程:
│       1. 从已生成的 Word 内容提取要点
│       2. LLM 结构化幻灯片（标题页 + 目录页 + 章节页 + 总结页）
│       3. python-pptx 构建幻灯片
│       4. 保存到 outputs/{session_id}/{project_name}v{version}.pptx
│
├── preview_document(session_id, format) → HTML/PDF
└── get_task_status(task_id) → TaskStatus
```

**文件命名规则:** 由模板中的 `project_name` 变量 + 版本号自动拼接，格式为 `{项目名称}v{版本号}.docx/pptx`。例如："数智化转型建设方案v1.docx"。

### 4.5 Skill Service + MCP Engine

```
SkillService
├── list_installed() → Skill[]
├── list_marketplace() → Skill[]
├── install(skill_package) → Skill
├── uninstall(skill_id)
├── configure(skill_id, config) → Skill
├── enable/disable(skill_id)
└── get_active_skills() → Skill[]

MCPEngine
├── list_servers() → MCPServer[]
├── add_server(config: MCPConfig) → MCPServer
├── start_server(id) → 启动子进程/连接
├── stop_server(id)
├── list_tools(server_id) → Tool[]
├── call_tool(server_id, tool_name, args) → Result
└── health_check(server_id) → bool
```

**Skill 包格式（兼容 Claude Code Skill 格式）:**
```
my-skill/
├── skill.yaml          # name, version, description, tools, prompt
├── prompt.md           # Skill 的 System Prompt
├── tools/              # 可选的自定义工具脚本
└── config.schema.json  # 配置项定义
```

### 4.6 Auth Service

```
AuthService
├── login(username, password) → JWT Token
├── register(username, password, display_name)
├── get_current_user(token) → User
└── list_users() → User[]
```

---

## 5. 数据模型

### 5.1 SQLAlchemy 模型

```python
class User:
    id: int (PK, auto)
    username: str (unique)
    password_hash: str
    display_name: str
    role: str = "user"              # user | admin
    created_at: datetime

class Session:
    id: str (UUID, PK)
    user_id: int (FK → User)
    title: str
    model_name: str                 # 当前使用的模型
    template_id: str | None         # 关联的模板
    is_active: bool = True
    created_at: datetime
    updated_at: datetime

class Message:
    id: int (PK, auto)
    session_id: str (FK → Session)
    role: str                       # user | assistant | tool
    content: str
    tool_calls: JSON                # [{name, args, result}]
    tokens: int
    created_at: datetime

class Template:
    id: str (UUID, PK)
    name: str
    type: str                       # preset | user
    category: str                   # 智慧城市 | 信息化建设 | ...
    version: int
    content: JSON                   # TipTap 编辑器输出的 JSON 结构
    variables: JSON                 # [{name, type, default, description}]
    style_config: JSON              # 字体/颜色/页边距等样式预设
    file_path: str | None           # 原始上传 .docx 路径
    created_by: int (FK → User)
    created_at: datetime
    updated_at: datetime

class DocTask:
    id: str (UUID, PK)
    session_id: str (FK → Session)
    type: str                       # word | pptx
    template_id: str (FK → Template)
    status: str                     # pending | running | done | failed
    progress: float                 # 0.0 - 1.0
    result_path: str | None
    error: str | None
    created_at: datetime
    completed_at: datetime | None

class Skill:
    id: str (UUID, PK)
    name: str (unique)
    version: str
    description: str
    author: str
    prompt_content: str
    tools_config: JSON              # Skill 定义的额外工具
    config_schema: JSON             # 可配置项 schema
    user_config: JSON               # 用户当前配置值
    enabled: bool = True
    installed_at: datetime

class MCPServer:
    id: str (UUID, PK)
    name: str
    command: str                    # 启动命令
    args: JSON                      # 命令行参数
    env: JSON                       # 环境变量
    tools: JSON                     # 缓存该 server 提供的工具列表
    status: str                     # running | stopped | error
    auto_start: bool = True
    created_at: datetime

class ModelConfig:
    id: int (PK, auto)
    name: str (unique)
    provider: str                   # bailian | openai | deepseek | ollama
    model_id: str                   # qwen-max | gpt-4o | ...
    api_key: str                    # 加密存储
    api_base: str                   # 自定义 endpoint
    params: JSON                    # {temperature, max_tokens, top_p, ...}
    priority: int                   # 越小越优先
    enabled: bool = True
```

### 5.2 会话内存结构

```python
class SessionContext:
    session_id: str
    user_id: int
    messages: list[ChatMessage]          # 完整消息历史（默认保留最近 50 轮，可配置）
    system_prompt: str                   # 动态组装后的 system prompt
    active_skills: list[str]             # 当前激活的 Skill 名称
    active_mcp_tools: list[ToolDef]      # 当前可用的 MCP 工具
    template_context: dict               # 当前关联模板的结构信息
    model_config: dict                   # 当前模型参数
    metadata: dict                       # 扩展字段
```

### 5.3 文件存储布局

```
data/
├── app.db                        # SQLite 数据库
├── uploads/                      # 用户上传的模板/资料
│   └── {user_id}/
│       └── {template_id}.docx
├── outputs/                      # 生成的文档
│   └── {session_id}/
│       ├── 数智化转型建设方案v1.docx
│       └── 数智化转型建设方案v1.pptx
└── logs/                         # 运行日志
```

---

## 6. 核心数据流

### 6.1 方案编写对话流程

```
用户输入 → ChatService.send_message()
  → 加载会话上下文 (历史 + system prompt + 模板变量)
  → 组装 tools 列表 (内置 + MCP + Skill)
  → LLMRouter.chat() → 流式返回 (SSE)
  → 如 LLM 返回 tool_call:
      → 分发执行 (内置直接调 / MCP→Engine / Skill→Service)
      → 结果注入消息列表 → 再次调用 LLM
  → 用户点击"生成文档"
      → DocGenService.generate_word()
      → 遍历模板变量 → 用户输入直接填 / AI 生成 / 混合
      → python-docx 渲染 → 保存到 outputs/
```

### 6.2 工具调用循环

```
LLM 返回 response → 有 tool_calls?
  ├─ 有 → 解析 → 分发执行 → 结果注入 → 再次调用 LLM (循环最多 10 次，可配置)
  └─ 无 → 流式输出文本给用户
```

### 6.3 Word 生成流程

```
收集上下文 → 遍历模板变量:
  - user 类型 → 取用户输入值
  - ai 类型 → LLM 根据上下文生成
  - mixed 类型 → 用户草稿 + LLM 润色
→ python-docx 填充书签/占位符 → 应用样式 → 生成目录 → 保存
```

### 6.4 PPTX 生成流程

```
从 Word 提取要点 → LLM 结构化幻灯片 (标题/目录/章节/总结)
  → python-pptx 构建 (应用母版 + 填充内容) → 保存
```

---

## 7. 错误处理

### 7.1 前端错误处理

| 层级 | 策略 |
|------|------|
| API 层 (axios interceptor) | 401→跳转登录; 403→无权限提示; 4xx→显示后端消息; 5xx→重试按钮 |
| SSE 流 | 断连自动重连(最多3次); 流中错误保留已出内容+标记错误点; 超时提示 |
| 组件级 | ErrorBoundary 包裹关键页面; 三态处理(空/加载/错误) |

### 7.2 后端错误处理

| 层级 | 策略 |
|------|------|
| FastAPI | 全局异常拦截 → 统一 JSON 错误响应格式 |
| LLM 调用 | 主模型失败 → fallback 备选 → 返回明确错误 |
| MCP | 连接失败标记异常 + 跳过该工具 |
| 文档生成 | 保留进度 + 标记失败章节为"待补充" |
| 会话 | LRU 淘汰 + 可选持久化到 DB |

### 7.3 统一错误响应格式

```json
{
  "error": {
    "code": "LLM_TIMEOUT",
    "message": "模型响应超时，已自动切换到备用模型 qwen-plus",
    "detail": "...",
    "recoverable": true
  }
}
```

### 7.4 关键场景降级

| 场景 | 降级方案 |
|------|----------|
| 主 LLM 不可用 | 按优先级自动 fallback 到备选模型 |
| MCP Server 离线 | 跳过该 MCP 工具，告知用户 |
| 某章节生成失败 | 标记为"待补充"，其余正常生成 |
| 会话内存满 | 自动摘要压缩旧消息 |
| 模板解析失败 | 回退空白模板 + 提示用户手动配置 |

---

## 8. 测试策略

### 8.1 后端测试

| 层 | 工具 | 覆盖范围 |
|----|------|----------|
| 单元测试 | pytest + pytest-asyncio | LLM Router provider 契约; Template docx↔JSON 转换; DocGen 变量填充; Skill 生命周期; Auth JWT |
| 集成测试 | pytest | Chat SSE 完整流程; Tool 调用环路; MCP Engine 启停调用; 文档完整生成 |
| E2E | pytest + Playwright | 登录→对话→SSE; 模板上传→编辑→生成文档; Skill 安装→激活→调用 |

### 8.2 前端测试

| 层 | 工具 | 覆盖范围 |
|----|------|----------|
| 组件测试 | Vitest + React Testing Library | 消息气泡渲染; 模板编辑器操作; 三态(空/加载/错误)覆盖 |
| Hook 测试 | Vitest | useChat SSE 连接/断开/重连; useTemplate CRUD; useAuth Token 刷新 |

### 8.3 Mock 策略

| 依赖 | Mock 方式 |
|------|-----------|
| LLM 调用 | 录制响应 → mock 回放 |
| MCP Server | fixture 配置提供可预测工具 |
| 数据库 | SQLite 内存模式，每次测试独立建表 |

---

## 9. 实施建议

### 9.1 分阶段交付

| 阶段 | 内容 | 产出 |
|------|------|------|
| Phase 1: 骨架 | 项目搭建、Auth、数据库、前后端框架 | 可登录、空对话页 |
| Phase 2: 对话 | Chat Service、LLM Router、SSE 流式 | 多轮对话可用 |
| Phase 3: 工具 | Tool 调用循环、MCP Engine、Skill 安装 | 工具链完整 |
| Phase 4: 文档 | Template Service、DocGen Word、PPTX | 方案文档生成 |
| Phase 5: 完善 | 模板编辑器、Skil 市场UI、错误处理、测试 | 功能完整 |

### 9.2 关键风险

| 风险 | 缓解 |
|------|------|
| LLM 输出格式不稳定 | 结构化输出约束 + retry + fallback |
| .docx 模板解析兼容性 | 限定占位符格式 {{variable}} 或书签，提供规范文档 |
| PPTX 生成质量 | 用户可预览后调整，迭代生成 |
| MCP 子进程稳定性 | 健康检查 + 自动重启 + 隔离错误 |
| 会话内存增长 | 限制历史轮数 + 旧消息摘要压缩 |

---

## 10. 变更记录

| 日期 | 版本 | 变更 |
|------|------|------|
| 2026-06-19 | v1.0 | 初始设计 |
