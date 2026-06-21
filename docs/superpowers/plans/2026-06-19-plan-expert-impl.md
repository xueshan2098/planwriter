# 方案编制专家 — 实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 构建一个基于 React + Vite + FastAPI 的方案编制智能体，支持多轮对话、工具调用、MCP/Skill 扩展，自动生成 Word 和 PPTX 文档。

**Architecture:** 实用单体 — FastAPI 后端（SQLite + 内存会话）提供 REST + SSE 接口，React SPA 前端通过 axios 调用。后端分 6 个 Service（Chat、LLM Router、Template、DocGen、Skill、Auth），LLM Provider 抽象层支持百炼/OpenAI/DeepSeek/Ollama。

**Tech Stack:** React 18 + Vite 6 + TypeScript + Ant Design 5 + Zustand, FastAPI + SQLAlchemy 2.0 async + aiosqlite + python-docx + python-pptx

## Global Constraints

- 部署: 局域网 3-10 人，SQLite 足够
- 认证: JWT (python-jose)，无外部 OAuth
- 会话: 内存 dict 为主，保留最近 50 轮，可配置
- 工具调用: 最多 10 轮循环，可配置
- 文档命名: `{project_name}v{version}.docx/pptx`
- Skill 格式: 兼容 Claude Code Skill（skill.yaml + prompt.md）
- LLM Provider: 抽象基类，4 个实现（百炼、OpenAI、DeepSeek、Ollama）
- 错误降级: LLM fallback → MCP 跳过 → 章节标记"待补充"

---

## 文件结构

### 后端文件清单
```
backend/
├── requirements.txt
├── app/
│   ├── __init__.py
│   ├── main.py                          # FastAPI 入口，挂载路由，CORS
│   ├── core/
│   │   ├── __init__.py
│   │   ├── config.py                    # Settings (pydantic-settings)
│   │   ├── security.py                  # JWT encode/decode, password hash
│   │   └── database.py                  # AsyncEngine, SessionLocal, Base
│   ├── models/
│   │   ├── __init__.py                  # 导出所有模型
│   │   ├── user.py                      # User
│   │   ├── session.py                   # Session + Message
│   │   ├── template.py                  # Template
│   │   ├── doc_task.py                  # DocTask
│   │   ├── skill.py                     # Skill
│   │   ├── mcp_server.py               # MCPServer
│   │   └── model_config.py             # ModelConfig
│   ├── schemas/
│   │   ├── __init__.py
│   │   ├── user.py                      # UserCreate/Read/Login
│   │   ├── chat.py                      # SessionCreate, MessageRead, ChatRequest, SSEChunk
│   │   ├── template.py                  # TemplateCreate/Read/Update, VariableDef
│   │   ├── doc.py                       # DocTaskCreate/Read, GenerateRequest
│   │   ├── skill.py                     # SkillInstall/Read/Config
│   │   └── auth.py                      # Token, LoginRequest
│   ├── api/
│   │   ├── __init__.py                  # 创建 APIRouter 并注册子路由
│   │   ├── deps.py                      # get_current_user, get_db 依赖
│   │   ├── auth.py                      # POST /login, /register
│   │   ├── chat.py                      # POST /sessions, GET /sessions, POST /chat/{id}, GET /history/{id}
│   │   ├── template.py                  # CRUD /templates, POST /upload, GET /export
│   │   ├── doc.py                       # POST /generate/word, POST /generate/pptx, GET /task/{id}
│   │   └── skill.py                     # GET /skills, POST /install, DELETE /{id}, PUT /{id}/config
│   └── services/
│       ├── __init__.py
│       ├── auth.py                      # AuthService: login, register, get_user
│       ├── chat.py                      # ChatService: session CRUD, send_message (SSE)
│       ├── llm/
│       │   ├── __init__.py
│       │   ├── base.py                  # BaseProvider (ABC), Chunk, ModelInfo
│       │   ├── router.py               # LLMRouter: chat, chat_with_fallback
│       │   ├── bailian.py              # BaiLianProvider
│       │   ├── openai.py               # OpenAIProvider
│       │   ├── deepseek.py             # DeepSeekProvider
│       │   └── ollama.py               # OllamaProvider
│       ├── template.py                  # TemplateService: CRUD, docx↔JSON 转换
│       ├── docgen/
│       │   ├── __init__.py
│       │   ├── word.py                  # WordGenerator: 模板填充、渲染
│       │   └── pptx.py                  # PPTXGenerator: 要点提取、幻灯片构建
│       ├── skill.py                     # SkillService: 安装/卸载/配置/激活
│       └── mcp_engine.py               # MCPEngine: 启停子进程、工具发现、调用
├── skills/                              # 已安装 Skill 包目录
├── templates/                           # Word/PPTX 模板文件
├── mcp-configs/                         # MCP 服务器配置 JSON
└── data/                                # SQLite + 上传 + 输出
```

### 前端文件清单
```
frontend/
├── package.json
├── vite.config.ts
├── tsconfig.json
├── tsconfig.app.json
├── index.html
├── src/
│   ├── main.tsx                         # ReactDOM.createRoot 入口
│   ├── App.tsx                          # Router + AuthGuard
│   ├── vite-env.d.ts
│   ├── types/
│   │   └── index.ts                     # 所有 TS 接口/类型
│   ├── api/
│   │   ├── client.ts                    # axios 实例 + interceptor
│   │   ├── auth.ts                      # login, register
│   │   ├── chat.ts                      # createSession, sendMessage (SSE), getHistory
│   │   ├── template.ts                  # CRUD + upload + export
│   │   ├── doc.ts                       # generateWord, generatePPTX, getTaskStatus
│   │   └── skill.ts                     # list, install, uninstall, configure, MCP CRUD
│   ├── stores/
│   │   ├── authStore.ts                 # user, token, login/logout
│   │   ├── chatStore.ts                 # sessions, currentSession, messages
│   │   └── settingsStore.ts             # modelConfig, systemParams
│   ├── hooks/
│   │   ├── useChat.ts                   # sendMessage + SSE 流处理
│   │   └── useAuth.ts                   # login/logout guard
│   ├── pages/
│   │   ├── Login/
│   │   │   └── index.tsx
│   │   ├── Chat/
│   │   │   ├── index.tsx                # 主布局: 侧边栏 + 对话区
│   │   │   ├── ChatArea.tsx             # 消息列表 + 输入框
│   │   │   ├── MessageBubble.tsx        # 单条消息（文本/工具调用）
│   │   │   └── SessionList.tsx          # 侧边栏历史对话列表
│   │   ├── Template/
│   │   │   ├── index.tsx                # 模板管理页布局
│   │   │   ├── TemplateList.tsx         # 左侧模板列表
│   │   │   ├── TemplateEditor.tsx       # TipTap 编辑器
│   │   │   └── VariablePanel.tsx        # 变量定义面板
│   │   ├── SkillMarket/
│   │   │   ├── index.tsx                # Skill 市场布局
│   │   │   ├── SkillCard.tsx            # Skill/MCP 卡片
│   │   │   └── MCPServerPanel.tsx       # MCP 服务器管理面板
│   │   └── Settings/
│   │       └── index.tsx                # 模型配置 + 用户管理
│   └── components/
│       ├── shared/
│       │   ├── ErrorBoundary.tsx
│       │   └── Loading.tsx
│       └── layout/
│           └── Sidebar.tsx              # 全局侧边栏导航
```

---

## Phase 1: 项目骨架 & 认证

### Task 1: 初始化前后端项目

**Files:**
- Create: `backend/requirements.txt`, `backend/app/__init__.py`, `backend/app/main.py`, `backend/app/core/__init__.py`, `backend/app/core/config.py`
- Create: `frontend/package.json`, `frontend/vite.config.ts`, `frontend/tsconfig.json`, `frontend/tsconfig.app.json`, `frontend/index.html`, `frontend/src/main.tsx`, `frontend/src/App.tsx`, `frontend/src/vite-env.d.ts`

**Interfaces:**
- Produces: `Settings` (pydantic BaseSettings), `create_app()` factory

- [ ] **Step 1: 创建后端 requirements.txt**

```
fastapi==0.115.0
uvicorn[standard]==0.32.0
sqlalchemy[asyncio]==2.0.35
aiosqlite==0.20.0
pydantic-settings==2.6.0
python-jose[cryptography]==3.3.0
passlib[bcrypt]==1.7.4
python-multipart==0.0.14
httpx==0.28.0
openai==1.58.0
python-docx==1.1.2
docxtpl==0.19.0
python-pptx==1.0.2
pyyaml==6.0.2
```

- [ ] **Step 2: 创建后端 config.py**

```python
# backend/app/core/config.py
from pydantic_settings import BaseSettings
from pathlib import Path

class Settings(BaseSettings):
    APP_NAME: str = "方案编制专家"
    SECRET_KEY: str = "change-me-in-production"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = 480  # 8 小时
    DATABASE_URL: str = "sqlite+aiosqlite:///./data/app.db"
    BASE_DIR: Path = Path(__file__).parent.parent.parent
    SKILLS_DIR: Path = BASE_DIR / "skills"
    TEMPLATES_DIR: Path = BASE_DIR / "templates"
    MCP_CONFIGS_DIR: Path = BASE_DIR / "mcp-configs"
    DATA_DIR: Path = BASE_DIR / "data"
    UPLOADS_DIR: Path = DATA_DIR / "uploads"
    OUTPUTS_DIR: Path = DATA_DIR / "outputs"
    MAX_TOOL_CALL_ROUNDS: int = 10
    MAX_CHAT_HISTORY_ROUNDS: int = 50
    CORS_ORIGINS: list[str] = ["http://localhost:5173"]

    model_config = {"env_file": ".env"}

settings = Settings()
```

- [ ] **Step 3: 创建后端 main.py**

```python
# backend/app/main.py
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings

@asynccontextmanager
async def lifespan(app: FastAPI):
    settings.DATA_DIR.mkdir(parents=True, exist_ok=True)
    settings.SKILLS_DIR.mkdir(parents=True, exist_ok=True)
    settings.TEMPLATES_DIR.mkdir(parents=True, exist_ok=True)
    settings.MCP_CONFIGS_DIR.mkdir(parents=True, exist_ok=True)
    settings.UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
    settings.OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)
    yield

def create_app() -> FastAPI:
    app = FastAPI(title=settings.APP_NAME, lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    return app

app = create_app()
```

- [ ] **Step 4: 用 Vite 创建前端项目**

Run:
```bash
cd F:/my-project/frontend
npm create vite@latest . -- --template react-ts
npm install antd zustand react-router-dom axios @ant-design/icons
npm install -D @types/node
```

- [ ] **Step 5: 提交**

```bash
git add backend/ frontend/
git commit -m "feat: initialize project scaffold with FastAPI + Vite + React"
```

---

### Task 2: 数据库基础设施 & User 模型

**Files:**
- Create: `backend/app/core/database.py`, `backend/app/models/__init__.py`, `backend/app/models/user.py`, `backend/app/schemas/__init__.py`, `backend/app/schemas/user.py`
- Modify: `backend/app/main.py` — 在 lifespan 中调用 `init_db()`

**Interfaces:**
- Produces: `async get_db()` generator, `Base` declarative base, `User` model, `UserCreate/UserRead/LoginRequest` schemas
- Consumes: `settings` from Task 1

- [ ] **Step 1: 创建 database.py**

```python
# backend/app/core/database.py
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase
from app.core.config import settings

engine = create_async_engine(settings.DATABASE_URL, echo=False)
async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

class Base(DeclarativeBase):
    pass

async def get_db():
    async with async_session() as session:
        yield session

async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
```

- [ ] **Step 2: 创建 User 模型**

```python
# backend/app/models/user.py
from datetime import datetime
from sqlalchemy import Integer, String, DateTime, func
from sqlalchemy.orm import Mapped, mapped_column
from app.core.database import Base

class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(128), nullable=False)
    display_name: Mapped[str] = mapped_column(String(50), default="")
    role: Mapped[str] = mapped_column(String(10), default="user")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
```

- [ ] **Step 3: 创建 models/__init__.py**

```python
# backend/app/models/__init__.py
from app.models.user import User

__all__ = ["User"]
```

- [ ] **Step 4: 创建用户 schemas**

```python
# backend/app/schemas/user.py
from pydantic import BaseModel, Field

class UserCreate(BaseModel):
    username: str = Field(min_length=2, max_length=50)
    password: str = Field(min_length=6, max_length=100)
    display_name: str = ""

class UserRead(BaseModel):
    id: int
    username: str
    display_name: str
    role: str
    class Config: from_attributes = True
```

- [ ] **Step 5: 更新 main.py 添加 init_db 调用**

```python
# 在 lifespan 中 engine begin 之前添加:
from app.core.database import init_db
await init_db()
```

- [ ] **Step 6: 提交**

```bash
git add backend/app/core/database.py backend/app/models/ backend/app/schemas/
git commit -m "feat: add database infrastructure and User model"
```

---

### Task 3: Auth Service & API

**Files:**
- Create: `backend/app/core/security.py`, `backend/app/services/__init__.py`, `backend/app/services/auth.py`, `backend/app/schemas/auth.py`, `backend/app/api/__init__.py`, `backend/app/api/deps.py`, `backend/app/api/auth.py`
- Modify: `backend/app/main.py` — 注册 auth router

**Interfaces:**
- Produces: `AuthService.login()`, `AuthService.register()`, `get_current_user` dependency, `POST /api/auth/login`, `POST /api/auth/register`
- Consumes: `User` model from Task 2

- [ ] **Step 1: 创建 security.py**

```python
# backend/app/core/security.py
from datetime import datetime, timedelta, timezone
from jose import jwt, JWTError
from passlib.context import CryptContext
from app.core.config import settings

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def hash_password(password: str) -> str:
    return pwd_context.hash(password)

def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)

def create_token(user_id: int) -> str:
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.JWT_EXPIRE_MINUTES)
    return jwt.encode(
        {"sub": str(user_id), "exp": expire},
        settings.SECRET_KEY,
        algorithm=settings.JWT_ALGORITHM,
    )

def decode_token(token: str) -> int | None:
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
        return int(payload["sub"])
    except JWTError:
        return None
```

- [ ] **Step 2: 创建 AuthService**

```python
# backend/app/services/auth.py
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.user import User
from app.core.security import hash_password, verify_password, create_token
from app.schemas.user import UserCreate, UserRead

class AuthService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def register(self, data: UserCreate) -> UserRead:
        result = await self.db.execute(select(User).where(User.username == data.username))
        if result.scalar_one_or_none():
            raise ValueError("用户名已存在")
        user = User(
            username=data.username,
            password_hash=hash_password(data.password),
            display_name=data.display_name or data.username,
        )
        self.db.add(user)
        await self.db.commit()
        await self.db.refresh(user)
        return UserRead.model_validate(user)

    async def login(self, username: str, password: str) -> tuple[str, UserRead]:
        result = await self.db.execute(select(User).where(User.username == username))
        user = result.scalar_one_or_none()
        if not user or not verify_password(password, user.password_hash):
            raise ValueError("用户名或密码错误")
        return create_token(user.id), UserRead.model_validate(user)

    async def get_user(self, user_id: int) -> UserRead | None:
        result = await self.db.execute(select(User).where(User.id == user_id))
        user = result.scalar_one_or_none()
        return UserRead.model_validate(user) if user else None
```

- [ ] **Step 3: 创建 auth schemas**

```python
# backend/app/schemas/auth.py
from pydantic import BaseModel

class LoginRequest(BaseModel):
    username: str
    password: str

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user_id: int
    display_name: str
```

- [ ] **Step 4: 创建 deps.py**

```python
# backend/app/api/deps.py
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.security import decode_token

security_scheme = HTTPBearer()

async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security_scheme),
    db: AsyncSession = Depends(get_db),
) -> int:
    user_id = decode_token(credentials.credentials)
    if user_id is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token 无效或已过期")
    return user_id
```

- [ ] **Step 5: 创建 auth API 路由**

```python
# backend/app/api/auth.py
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.services.auth import AuthService
from app.schemas.user import UserCreate
from app.schemas.auth import LoginRequest, TokenResponse
from app.api.deps import get_current_user

router = APIRouter(prefix="/api/auth", tags=["auth"])

@router.post("/register", response_model=TokenResponse)
async def register(data: UserCreate, db: AsyncSession = Depends(get_db)):
    svc = AuthService(db)
    try:
        user = await svc.register(data)
        token, _ = await svc.login(data.username, data.password)
        return TokenResponse(access_token=token, user_id=user.id, display_name=user.display_name)
    except ValueError as e:
        raise HTTPException(400, detail=str(e))

@router.post("/login", response_model=TokenResponse)
async def login(data: LoginRequest, db: AsyncSession = Depends(get_db)):
    svc = AuthService(db)
    try:
        token, user = await svc.login(data.username, data.password)
        return TokenResponse(access_token=token, user_id=user.id, display_name=user.display_name)
    except ValueError as e:
        raise HTTPException(401, detail=str(e))

@router.get("/me")
async def me(user_id: int = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    svc = AuthService(db)
    user = await svc.get_user(user_id)
    return user
```

- [ ] **Step 6: 创建 api/__init__.py 并注册路由**

```python
# backend/app/api/__init__.py
from fastapi import APIRouter
from app.api.auth import router as auth_router

api_router = APIRouter()
api_router.include_router(auth_router)
```

- [ ] **Step 7: 在 main.py 注册 api_router**

```python
from app.api import api_router
app.include_router(api_router)
```

- [ ] **Step 8: 提交**

```bash
git add backend/app/core/security.py backend/app/services/ backend/app/schemas/auth.py backend/app/api/
git commit -m "feat: add JWT auth service and login/register API"
```

---

### Task 4: 前端登录页 & Auth 状态管理

**Files:**
- Create: `frontend/src/types/index.ts`, `frontend/src/api/client.ts`, `frontend/src/api/auth.ts`, `frontend/src/stores/authStore.ts`, `frontend/src/hooks/useAuth.ts`, `frontend/src/pages/Login/index.tsx`
- Modify: `frontend/src/App.tsx` — 添加路由 + AuthGuard

**Interfaces:**
- Produces: `AuthStore` (Zustand), `useAuth()` hook, `LoginPage`, `AuthGuard` component
- Consumes: 后端 `POST /api/auth/login`

- [ ] **Step 1: 创建 TypeScript 类型**

```typescript
// frontend/src/types/index.ts
export interface User {
  id: number;
  username: string;
  display_name: string;
  role: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  user_id: number;
  display_name: string;
}

export interface Session {
  id: string;
  title: string;
  model_name: string;
  template_id: string | null;
  created_at: string;
  updated_at: string;
}

export interface ChatMessage {
  id: number;
  session_id: string;
  role: 'user' | 'assistant' | 'tool';
  content: string;
  tool_calls: ToolCall[] | null;
  tokens: number;
  created_at: string;
}

export interface ToolCall {
  name: string;
  args: Record<string, unknown>;
  result?: string;
}

export interface Template {
  id: string;
  name: string;
  type: 'preset' | 'user';
  category: string;
  version: number;
  content: unknown;
  variables: VariableDef[];
}

export interface VariableDef {
  name: string;
  type: 'user_input' | 'ai_gen' | 'mixed';
  default_value?: string;
  description: string;
}

export interface DocTask {
  id: string;
  session_id: string;
  type: 'word' | 'pptx';
  status: 'pending' | 'running' | 'done' | 'failed';
  progress: number;
  result_path: string | null;
  error: string | null;
}

export interface ModelConfig {
  id: number;
  name: string;
  provider: string;
  model_id: string;
  params: Record<string, unknown>;
  priority: number;
  enabled: boolean;
}

export interface Skill {
  id: string;
  name: string;
  version: string;
  description: string;
  author: string;
  enabled: boolean;
}

export interface MCPServer {
  id: string;
  name: string;
  command: string;
  status: 'running' | 'stopped' | 'error';
  tools: ToolDef[];
}

export interface ToolDef {
  name: string;
  description: string;
  parameters: Record<string, unknown>;
}
```

- [ ] **Step 2: 创建 axios client**

```typescript
// frontend/src/api/client.ts
import axios from 'axios';
import { message } from 'antd';

const client = axios.create({ baseURL: 'http://localhost:8000' });

client.interceptors.request.use((config) => {
  const token = localStorage.getItem('token');
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

client.interceptors.response.use(
  (res) => res,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('token');
      window.location.href = '/login';
    } else if (error.response?.status >= 500) {
      message.error('服务器异常，请稍后重试');
    }
    return Promise.reject(error);
  }
);

export default client;
```

- [ ] **Step 3: 创建 auth API**

```typescript
// frontend/src/api/auth.ts
import client from './client';
import type { TokenResponse } from '../types';

export async function login(username: string, password: string): Promise<TokenResponse> {
  const res = await client.post('/api/auth/login', { username, password });
  return res.data;
}

export async function register(username: string, password: string, display_name: string): Promise<TokenResponse> {
  const res = await client.post('/api/auth/register', { username, password, display_name });
  return res.data;
}
```

- [ ] **Step 4: 创建 authStore**

```typescript
// frontend/src/stores/authStore.ts
import { create } from 'zustand';
import type { TokenResponse } from '../types';

interface AuthState {
  token: string | null;
  user: { id: number; display_name: string } | null;
  login: (username: string, password: string) => Promise<void>;
  register: (username: string, password: string, display_name: string) => Promise<void>;
  logout: () => void;
  isAuthenticated: () => boolean;
}

export const useAuthStore = create<AuthState>((set, get) => ({
  token: localStorage.getItem('token'),
  user: null,
  login: async (username, password) => {
    const { login: apiLogin } = await import('../api/auth');
    const res = await apiLogin(username, password);
    localStorage.setItem('token', res.access_token);
    set({ token: res.access_token, user: { id: res.user_id, display_name: res.display_name } });
  },
  register: async (username, password, display_name) => {
    const { register: apiRegister } = await import('../api/auth');
    const res = await apiRegister(username, password, display_name);
    localStorage.setItem('token', res.access_token);
    set({ token: res.access_token, user: { id: res.user_id, display_name: res.display_name } });
  },
  logout: () => {
    localStorage.removeItem('token');
    set({ token: null, user: null });
  },
  isAuthenticated: () => !!get().token,
}));
```

- [ ] **Step 5: 创建 Login 页面**

```typescript
// frontend/src/pages/Login/index.tsx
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
      message.success('注册成功');
      navigate('/chat');
    } catch (e: unknown) {
      const err = e as { response?: { data?: { detail?: string } } };
      message.error(err?.response?.data?.detail || '注册失败');
    } finally { setLoading(false); }
  };

  return (
    <div style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', minHeight: '100vh', background: '#f0f2f5' }}>
      <Card title="方案编制专家" style={{ width: 400 }}>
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
```

- [ ] **Step 6: 更新 App.tsx 添加路由守卫**

```typescript
// frontend/src/App.tsx
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { ConfigProvider } from 'antd';
import zhCN from 'antd/locale/zh_CN';
import LoginPage from './pages/Login';
import { useAuthStore } from './stores/authStore';

function AuthGuard({ children }: { children: React.ReactNode }) {
  const isAuth = useAuthStore((s) => s.isAuthenticated());
  if (!isAuth) return <Navigate to="/login" replace />;
  return <>{children}</>;
}

export default function App() {
  return (
    <ConfigProvider locale={zhCN}>
      <BrowserRouter>
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          <Route path="/chat" element={<AuthGuard><div>Chat (coming soon)</div></AuthGuard>} />
          <Route path="*" element={<Navigate to="/chat" replace />} />
        </Routes>
      </BrowserRouter>
    </ConfigProvider>
  );
}
```

- [ ] **Step 7: 更新 main.tsx**

```typescript
// frontend/src/main.tsx
import React from 'react';
import ReactDOM from 'react-dom/client';
import App from './App';
import 'antd/dist/reset.css';

ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode><App /></React.StrictMode>
);
```

- [ ] **Step 8: 提交**

```bash
git add frontend/
git commit -m "feat: add login page, auth store, and route guard"
```

---

## Phase 2: 多轮对话

### Task 5: Session & Message 模型

**Files:**
- Create: `backend/app/models/session.py`
- Modify: `backend/app/models/__init__.py` — 导出 Session, Message

**Interfaces:**
- Produces: `Session` model, `Message` model
- Consumes: `User` model from Task 2

- [ ] **Step 1: 创建 Session + Message 模型**

```python
# backend/app/models/session.py
import uuid
from datetime import datetime
from sqlalchemy import String, Integer, Boolean, DateTime, Text, JSON, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column
from app.core.database import Base

def gen_uuid() -> str:
    return str(uuid.uuid4())

class Session(Base):
    __tablename__ = "sessions"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=gen_uuid)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False)
    title: Mapped[str] = mapped_column(String(200), default="新建对话")
    model_name: Mapped[str] = mapped_column(String(100), default="")
    template_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())

class Message(Base):
    __tablename__ = "messages"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    session_id: Mapped[str] = mapped_column(String(36), ForeignKey("sessions.id"), nullable=False)
    role: Mapped[str] = mapped_column(String(10), nullable=False)
    content: Mapped[str] = mapped_column(Text, default="")
    tool_calls: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    tokens: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
```

- [ ] **Step 2: 更新 models/__init__.py**

```python
# backend/app/models/__init__.py
from app.models.user import User
from app.models.session import Session, Message

__all__ = ["User", "Session", "Message"]
```

- [ ] **Step 3: 提交**

```bash
git add backend/app/models/
git commit -m "feat: add Session and Message models"
```

---

### Task 6: LLM Provider 抽象层 & 百炼实现

**Files:**
- Create: `backend/app/services/llm/__init__.py`, `backend/app/services/llm/base.py`, `backend/app/services/llm/router.py`, `backend/app/services/llm/bailian.py`

**Interfaces:**
- Produces: `BaseProvider(ABC)`, `Chunk`, `ModelInfo`, `LLMRouter`, `BaiLianProvider`
- Consumes: `settings` from Task 1

- [ ] **Step 1: 创建 Provider 抽象基类**

```python
# backend/app/services/llm/base.py
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import AsyncIterator

@dataclass
class Chunk:
    content: str = ""
    tool_calls: list[dict] | None = None
    finish_reason: str | None = None

@dataclass
class ModelInfo:
    id: str
    name: str
    provider: str

@dataclass
class ToolDef:
    name: str
    description: str
    parameters: dict

class BaseProvider(ABC):
    @abstractmethod
    async def chat(
        self, model: str, messages: list[dict],
        tools: list[ToolDef] | None = None, stream: bool = True
    ) -> AsyncIterator[Chunk]:
        ...

    @abstractmethod
    async def list_models(self) -> list[ModelInfo]:
        ...

    @abstractmethod
    async def health(self) -> bool:
        ...
```

- [ ] **Step 2: 创建百炼 Provider**

```python
# backend/app/services/llm/bailian.py
import os
from typing import AsyncIterator
from openai import AsyncOpenAI
from app.services.llm.base import BaseProvider, Chunk, ModelInfo, ToolDef

class BaiLianProvider(BaseProvider):
    def __init__(self, api_key: str | None = None, base_url: str | None = None):
        self.client = AsyncOpenAI(
            api_key=api_key or os.getenv("BAILIAN_API_KEY", ""),
            base_url=base_url or "https://dashscope.aliyuncs.com/compatible-mode/v1",
        )

    async def chat(self, model: str, messages: list[dict], tools: list[ToolDef] | None = None, stream: bool = True) -> AsyncIterator[Chunk]:
        kwargs = {"model": model, "messages": messages, "stream": stream}
        if tools:
            kwargs["tools"] = [{"type": "function", "function": {"name": t.name, "description": t.description, "parameters": t.parameters}} for t in tools]
        response = await self.client.chat.completions.create(**kwargs)
        if stream:
            async for part in response:
                delta = part.choices[0].delta if part.choices else None
                tc = [{"name": tc.function.name, "args": tc.function.arguments} for tc in delta.tool_calls] if delta and delta.tool_calls else None
                yield Chunk(content=delta.content or "" if delta else "", tool_calls=tc, finish_reason=part.choices[0].finish_reason if part.choices else None)
        else:
            choice = response.choices[0]
            tc = [{"name": tc.function.name, "args": tc.function.arguments} for tc in choice.message.tool_calls] if choice.message.tool_calls else None
            yield Chunk(content=choice.message.content or "", tool_calls=tc, finish_reason=choice.finish_reason)

    async def list_models(self) -> list[ModelInfo]:
        return [
            ModelInfo("qwen-max", "通义千问-Max", "bailian"),
            ModelInfo("qwen-plus", "通义千问-Plus", "bailian"),
            ModelInfo("qwen-turbo", "通义千问-Turbo", "bailian"),
        ]

    async def health(self) -> bool:
        try:
            await self.client.models.list()
            return True
        except Exception:
            return False
```

- [ ] **Step 3: 创建 LLM Router**

```python
# backend/app/services/llm/router.py
from typing import AsyncIterator
from app.services.llm.base import BaseProvider, Chunk, ToolDef

class LLMRouter:
    def __init__(self):
        self._providers: dict[str, BaseProvider] = {}

    def register(self, name: str, provider: BaseProvider):
        self._providers[name] = provider

    async def chat(
        self, provider: str, model: str, messages: list[dict],
        tools: list[ToolDef] | None = None, stream: bool = True
    ) -> AsyncIterator[Chunk]:
        p = self._providers.get(provider)
        if not p:
            raise ValueError(f"Unknown provider: {provider}")
        async for chunk in p.chat(model, messages, tools, stream):
            yield chunk

    async def chat_with_fallback(
        self, providers: list[str], model: str, messages: list[dict],
        tools: list[ToolDef] | None = None
    ) -> AsyncIterator[Chunk]:
        last_error = None
        for i, provider_name in enumerate(providers):
            try:
                async for chunk in self.chat(provider_name, model, messages, tools):
                    yield chunk
                return
            except Exception as e:
                last_error = e
                if i < len(providers) - 1:
                    yield Chunk(content=f"\n\n[主模型不可用，切换到 {providers[i+1]}...]\n")
        raise last_error or RuntimeError("All providers failed")

    async def health(self, name: str) -> bool:
        p = self._providers.get(name)
        return await p.health() if p else False
```

- [ ] **Step 4: 创建 llm/__init__.py**

```python
# backend/app/services/llm/__init__.py
from app.services.llm.base import BaseProvider, Chunk, ModelInfo, ToolDef
from app.services.llm.router import LLMRouter
from app.services.llm.bailian import BaiLianProvider

__all__ = ["BaseProvider", "Chunk", "ModelInfo", "ToolDef", "LLMRouter", "BaiLianProvider"]
```

- [ ] **Step 5: 提交**

```bash
git add backend/app/services/llm/
git commit -m "feat: add LLM provider abstraction and Bailian implementation"
```

---

### Task 7: Chat Service & SSE 流式对话 API

**Files:**
- Create: `backend/app/services/chat.py`, `backend/app/schemas/chat.py`, `backend/app/api/chat.py`
- Modify: `backend/app/api/__init__.py` — 注册 chat router

**Interfaces:**
- Produces: `ChatService` (session CRUD + send_message SSE), `POST /api/chat/sessions`, `GET /api/chat/sessions`, `POST /api/chat/sessions/{id}/send`, `GET /api/chat/sessions/{id}/history`
- Consumes: `LLMRouter` from Task 6, `Session`/`Message` models from Task 5

- [ ] **Step 1: 创建 chat schemas**

```python
# backend/app/schemas/chat.py
from pydantic import BaseModel

class SessionCreate(BaseModel):
    title: str = "新建对话"
    model_name: str = ""
    template_id: str | None = None

class SessionRead(BaseModel):
    id: str
    title: str
    model_name: str
    template_id: str | None
    is_active: bool
    created_at: str
    updated_at: str
    class Config: from_attributes = True

class ChatRequest(BaseModel):
    content: str

class MessageRead(BaseModel):
    id: int
    role: str
    content: str
    tool_calls: dict | None
    tokens: int
    created_at: str
    class Config: from_attributes = True
```

- [ ] **Step 2: 创建 ChatService**

```python
# backend/app/services/chat.py
import json
import asyncio
from typing import AsyncIterator
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.session import Session, Message
from app.services.llm.base import ToolDef
from app.services.llm.router import LLMRouter

class SessionContext:
    def __init__(self, session_id: str, user_id: int):
        self.session_id = session_id
        self.user_id = user_id
        self.messages: list[dict] = []
        self.system_prompt: str = ""
        self.active_skills: list[str] = []
        self.active_mcp_tools: list[dict] = []
        self.template_context: dict = {}
        self.model_config: dict = {}

# 全局会话内存存储
session_store: dict[str, SessionContext] = {}

class ChatService:
    def __init__(self, db: AsyncSession, llm_router: LLMRouter):
        self.db = db
        self.llm = llm_router

    async def create_session(self, user_id: int, title: str = "新建对话") -> Session:
        sess = Session(user_id=user_id, title=title)
        self.db.add(sess)
        await self.db.commit()
        await self.db.refresh(sess)
        session_store[sess.id] = SessionContext(sess.id, user_id)
        return sess

    async def list_sessions(self, user_id: int) -> list[Session]:
        result = await self.db.execute(
            select(Session).where(Session.user_id == user_id).order_by(Session.updated_at.desc())
        )
        return list(result.scalars().all())

    async def send_message(self, session_id: str, content: str, user_id: int,
                           provider: str = "bailian", model: str = "qwen-max") -> AsyncIterator[str]:
        ctx = session_store.get(session_id) or SessionContext(session_id, user_id)

        # 保存用户消息
        ctx.messages.append({"role": "user", "content": content})
        msg = Message(session_id=session_id, role="user", content=content)
        self.db.add(msg)

        # 构建 system prompt
        system_msg = ctx.system_prompt or "你是方案编制专家，帮助用户编写项目建设方案。"
        messages = [{"role": "system", "content": system_msg}] + ctx.messages[-100:]

        # 构建 tools
        tools = self._build_tools(ctx)

        # 工具调用循环
        max_rounds = 10
        for _ in range(max_rounds):
            full_content = ""
            tool_calls_buffer: list[dict] = {}

            async for chunk in self.llm.chat(provider, model, messages, tools):
                if chunk.tool_calls:
                    for tc in chunk.tool_calls:
                        idx = str(len(tool_calls_buffer))
                        if tc["name"]:
                            tool_calls_buffer[idx] = tc
                        elif tc["args"]:
                            key = str(len(tool_calls_buffer) - 1)
                            if key in tool_calls_buffer:
                                tool_calls_buffer[key]["args"] = (tool_calls_buffer[key].get("args", "") + tc["args"])
                if chunk.content:
                    full_content += chunk.content
                    yield f"data: {json.dumps({'type': 'text', 'content': chunk.content})}\n\n"

            if tool_calls_buffer:
                tool_results = await self._execute_tools(list(tool_calls_buffer.values()))
                messages.append({"role": "assistant", "content": full_content or None, "tool_calls": [{"id": k, "type": "function", "function": v} for k, v in tool_calls_buffer.items()]})
                for tr in tool_results:
                    messages.append(tr)
                yield f"data: {json.dumps({'type': 'tool_calls', 'calls': list(tool_calls_buffer.values()), 'results': [r['content'] for r in tool_results]})}\n\n"
            else:
                # AI 最终回复
                ctx.messages.append({"role": "user", "content": content})
                ctx.messages.append({"role": "assistant", "content": full_content})
                ai_msg = Message(session_id=session_id, role="assistant", content=full_content)
                self.db.add(ai_msg)
                break

        await self.db.commit()
        yield "data: {\"type\": \"done\"}\n\n"

    def _build_tools(self, ctx: SessionContext) -> list[ToolDef]:
        tools = [
            ToolDef("generate_outline", "根据项目信息生成方案章节大纲", {"type": "object", "properties": {"systems": {"type": "array", "items": {"type": "string"}}, "budget": {"type": "string"}}, "required": ["systems"]}),
            ToolDef("fill_section", "生成方案指定章节内容", {"type": "object", "properties": {"section_name": {"type": "string"}, "context": {"type": "string"}}, "required": ["section_name"]}),
        ]
        for mcp_tool in ctx.active_mcp_tools:
            tools.append(ToolDef(**mcp_tool))
        return tools

    async def _execute_tools(self, tool_calls: list[dict]) -> list[dict]:
        results = []
        for tc in tool_calls:
            # 内置工具直接处理
            if tc["name"] == "generate_outline":
                results.append({"role": "tool", "tool_call_id": tc.get("id", "0"), "content": json.dumps({"outline": ["项目概述", "需求分析", "技术方案", "实施计划", "预算", "风险评估"]})})
            elif tc["name"] == "fill_section":
                results.append({"role": "tool", "tool_call_id": tc.get("id", "0"), "content": f"[{tc.get('args', {}).get('section_name', '')} 章节内容将由 AI 在后续轮次生成]"})
            else:
                results.append({"role": "tool", "tool_call_id": tc.get("id", "0"), "content": f"Tool {tc['name']} not implemented yet"})
        return results

    async def get_history(self, session_id: str) -> list[Message]:
        result = await self.db.execute(
            select(Message).where(Message.session_id == session_id).order_by(Message.created_at)
        )
        return list(result.scalars().all())
```

- [ ] **Step 3: 创建 chat API**

```python
# backend/app/api/chat.py
import json
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.api.deps import get_current_user
from app.services.chat import ChatService
from app.services.llm.router import LLMRouter
from app.schemas.chat import SessionCreate, SessionRead, ChatRequest, MessageRead

router = APIRouter(prefix="/api/chat", tags=["chat"])
llm_router = LLMRouter()

@router.post("/sessions", response_model=SessionRead)
async def create_session(data: SessionCreate, user_id: int = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    svc = ChatService(db, llm_router)
    return await svc.create_session(user_id, data.title)

@router.get("/sessions", response_model=list[SessionRead])
async def list_sessions(user_id: int = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    svc = ChatService(db, llm_router)
    return await svc.list_sessions(user_id)

@router.post("/sessions/{session_id}/send")
async def send_message(session_id: str, data: ChatRequest, user_id: int = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    svc = ChatService(db, llm_router)
    return StreamingResponse(
        svc.send_message(session_id, data.content, user_id),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "Connection": "keep-alive"},
    )

@router.get("/sessions/{session_id}/history", response_model=list[MessageRead])
async def get_history(session_id: str, user_id: int = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    svc = ChatService(db, llm_router)
    return await svc.get_history(session_id)
```

- [ ] **Step 4: 更新 api/__init__.py**

```python
from app.api.chat import router as chat_router
api_router.include_router(chat_router)
```

- [ ] **Step 5: 提交**

```bash
git add backend/app/services/chat.py backend/app/schemas/chat.py backend/app/api/chat.py backend/app/api/__init__.py
git commit -m "feat: add ChatService with SSE streaming and tool call loop"
```

---

### Task 8: 前端对话页 & SSE 消息流

**Files:**
- Create: `frontend/src/stores/chatStore.ts`, `frontend/src/hooks/useChat.ts`, `frontend/src/api/chat.ts`, `frontend/src/pages/Chat/index.tsx`, `frontend/src/pages/Chat/SessionList.tsx`, `frontend/src/pages/Chat/ChatArea.tsx`, `frontend/src/pages/Chat/MessageBubble.tsx`
- Modify: `frontend/src/App.tsx` — 添加 Chat 页路由

**Interfaces:**
- Produces: `ChatPage`（完整对话界面）, `useChat()` hook
- Consumes: `POST /api/chat/sessions`, `POST /api/chat/sessions/{id}/send` (SSE), `GET /api/chat/sessions/{id}/history`

- [ ] **Step 1: 创建 chat API**

```typescript
// frontend/src/api/chat.ts
import client from './client';
import type { Session, ChatMessage } from '../types';

export async function createSession(title?: string): Promise<Session> {
  const res = await client.post('/api/chat/sessions', { title: title || '新建对话' });
  return res.data;
}

export async function listSessions(): Promise<Session[]> {
  const res = await client.get('/api/chat/sessions');
  return res.data;
}

export async function getHistory(sessionId: string): Promise<ChatMessage[]> {
  const res = await client.get(`/api/chat/sessions/${sessionId}/history`);
  return res.data;
}

export function sendMessage(sessionId: string, content: string, onMessage: (data: any) => void, onDone: () => void, onError: (err: Event) => void): AbortController {
  const controller = new AbortController();
  const token = localStorage.getItem('token');
  fetch(`http://localhost:8000/api/chat/sessions/${sessionId}/send`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'Authorization': `Bearer ${token}` },
    body: JSON.stringify({ content }),
    signal: controller.signal,
  }).then(async (res) => {
    const reader = res.body?.getReader();
    if (!reader) return;
    const decoder = new TextDecoder();
    let buffer = '';
    while (true) {
      const { done, value } = await reader.read();
      if (done) { onDone(); break; }
      buffer += decoder.decode(value, { stream: true });
      const lines = buffer.split('\n');
      buffer = lines.pop() || '';
      for (const line of lines) {
        if (line.startsWith('data: ')) {
          try { onMessage(JSON.parse(line.slice(6))); } catch {}
        }
      }
    }
  }).catch(onError);
  return controller;
}
```

- [ ] **Step 2: 创建 chatStore**

```typescript
// frontend/src/stores/chatStore.ts
import { create } from 'zustand';
import type { Session, ChatMessage } from '../types';

interface ChatState {
  sessions: Session[];
  currentSessionId: string | null;
  messages: ChatMessage[];
  streaming: boolean;
  setSessions: (s: Session[]) => void;
  addSession: (s: Session) => void;
  setCurrentSession: (id: string) => void;
  addMessage: (m: ChatMessage) => void;
  appendContent: (content: string) => void;
  setStreaming: (v: boolean) => void;
}

export const useChatStore = create<ChatState>((set) => ({
  sessions: [],
  currentSessionId: null,
  messages: [],
  streaming: false,
  setSessions: (sessions) => set({ sessions }),
  addSession: (s) => set((st) => ({ sessions: [s, ...st.sessions] })),
  setCurrentSession: (id) => set({ currentSessionId: id, messages: [] }),
  addMessage: (m) => set((st) => ({ messages: [...st.messages, m] })),
  appendContent: (content) => set((st) => {
    const msgs = [...st.messages];
    const last = msgs[msgs.length - 1];
    if (last && last.role === 'assistant') {
      msgs[msgs.length - 1] = { ...last, content: last.content + content };
    }
    return { messages: msgs };
  }),
  setStreaming: (streaming) => set({ streaming }),
}));
```

- [ ] **Step 3: 创建 useChat hook**

```typescript
// frontend/src/hooks/useChat.ts
import { useCallback } from 'react';
import { useChatStore } from '../stores/chatStore';
import { sendMessage, createSession, listSessions, getHistory } from '../api/chat';
import type { ChatMessage } from '../types';

export function useChat() {
  const store = useChatStore();

  const loadSessions = useCallback(async () => {
    const sessions = await listSessions();
    store.setSessions(sessions);
  }, []);

  const newSession = useCallback(async () => {
    const s = await createSession();
    store.addSession(s);
    store.setCurrentSession(s.id);
  }, []);

  const switchSession = useCallback(async (id: string) => {
    store.setCurrentSession(id);
    const history = await getHistory(id);
    store.setSessions(store.sessions.map(s => s)); // trigger re-render
    // messages 是 store 状态，这里直接通过 setState 设置
    useChatStore.setState({ messages: history });
  }, []);

  const send = useCallback((content: string) => {
    const sid = store.currentSessionId;
    if (!sid) return;
    const userMsg: ChatMessage = {
      id: Date.now(), session_id: sid, role: 'user',
      content, tool_calls: null, tokens: 0, created_at: new Date().toISOString()
    };
    store.addMessage(userMsg);
    store.setStreaming(true);

    const aiMsg: ChatMessage = {
      id: Date.now() + 1, session_id: sid, role: 'assistant',
      content: '', tool_calls: null, tokens: 0, created_at: new Date().toISOString()
    };
    store.addMessage(aiMsg);

    sendMessage(sid, content,
      (data) => {
        if (data.type === 'text') store.appendContent(data.content);
        else if (data.type === 'tool_calls') {
          // 更新最后一条消息的 tool_calls
        }
      },
      () => store.setStreaming(false),
      () => store.setStreaming(false),
    );
  }, [store.currentSessionId]);

  return { ...store, loadSessions, newSession, switchSession, send };
}
```

- [ ] **Step 4: 创建 Chat 页面组件**

```typescript
// frontend/src/pages/Chat/index.tsx
import { useEffect } from 'react';
import { Layout } from 'antd';
import SessionList from './SessionList';
import ChatArea from './ChatArea';
import { useChat } from '../../hooks/useChat';

const { Sider, Content } = Layout;

export default function ChatPage() {
  const { loadSessions, currentSessionId } = useChat();
  useEffect(() => { loadSessions(); }, []);

  return (
    <Layout style={{ height: '100vh' }}>
      <Sider width={260} style={{ background: '#fff', borderRight: '1px solid #f0f0f0' }}>
        <SessionList />
      </Sider>
      <Content>
        {currentSessionId ? <ChatArea /> : <div style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', height: '100%', color: '#999' }}>选择或新建一个对话</div>}
      </Content>
    </Layout>
  );
}
```

```typescript
// frontend/src/pages/Chat/SessionList.tsx
import { Button, List } from 'antd';
import { PlusOutlined } from '@ant-design/icons';
import { useChat } from '../../hooks/useChat';

export default function SessionList() {
  const { sessions, currentSessionId, newSession, switchSession } = useChat();
  return (
    <div style={{ padding: 12 }}>
      <Button type="primary" icon={<PlusOutlined />} block onClick={newSession}>新建对话</Button>
      <List style={{ marginTop: 12 }}
        dataSource={sessions}
        renderItem={(s) => (
          <List.Item onClick={() => switchSession(s.id)}
            style={{ cursor: 'pointer', padding: '8px 12px', background: s.id === currentSessionId ? '#e6f4ff' : 'transparent', borderRadius: 6 }}>
            {s.title}
          </List.Item>
        )}
      />
    </div>
  );
}
```

```typescript
// frontend/src/pages/Chat/ChatArea.tsx
import { useState, useRef, useEffect } from 'react';
import { Input, Button, Space } from 'antd';
import { SendOutlined } from '@ant-design/icons';
import { useChat } from '../../hooks/useChat';
import MessageBubble from './MessageBubble';

export default function ChatArea() {
  const { messages, streaming, send } = useChat();
  const [input, setInput] = useState('');
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => { bottomRef.current?.scrollIntoView({ behavior: 'smooth' }); }, [messages]);

  const handleSend = () => {
    if (!input.trim() || streaming) return;
    send(input.trim());
    setInput('');
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100%' }}>
      <div style={{ flex: 1, overflow: 'auto', padding: 24 }}>
        {messages.map((m) => <MessageBubble key={m.id} message={m} />)}
        <div ref={bottomRef} />
      </div>
      <div style={{ padding: '16px 24px', borderTop: '1px solid #f0f0f0' }}>
        <Space.Compact style={{ width: '100%' }}>
          <Input.TextArea value={input} onChange={(e) => setInput(e.target.value)}
            onPressEnter={(e) => { e.preventDefault(); handleSend(); }}
            placeholder="输入方案需求..." autoSize={{ minRows: 1, maxRows: 4 }} disabled={streaming} />
          <Button type="primary" icon={<SendOutlined />} onClick={handleSend} loading={streaming} />
        </Space.Compact>
      </div>
    </div>
  );
}
```

```typescript
// frontend/src/pages/Chat/MessageBubble.tsx
import { Avatar, Card, Tag } from 'antd';
import { UserOutlined, RobotOutlined, ToolOutlined } from '@ant-design/icons';
import type { ChatMessage } from '../../types';

export default function MessageBubble({ message }: { message: ChatMessage }) {
  const isUser = message.role === 'user';
  const isTool = message.role === 'tool';
  const icon = isUser ? <UserOutlined /> : isTool ? <ToolOutlined /> : <RobotOutlined />;
  const color = isUser ? '#1890ff' : isTool ? '#52c41a' : '#722ed1';

  return (
    <div style={{ display: 'flex', marginBottom: 16, flexDirection: isUser ? 'row-reverse' : 'row' }}>
      <Avatar icon={icon} style={{ backgroundColor: color, flexShrink: 0 }} />
      <div style={{ maxWidth: '70%', marginLeft: isUser ? 0 : 12, marginRight: isUser ? 12 : 0 }}>
        <Card size="small" style={{ background: isUser ? '#e6f4ff' : '#fafafa' }}>
          <div style={{ whiteSpace: 'pre-wrap' }}>{message.content || '(空)'}</div>
          {message.tool_calls && (
            <div style={{ marginTop: 8 }}>
              {message.tool_calls.map((tc, i) => (
                <Tag key={i} color="green">🔧 {tc.name}</Tag>
              ))}
            </div>
          )}
        </Card>
      </div>
    </div>
  );
}
```

- [ ] **Step 5: 更新 App.tsx 路由**

```typescript
import ChatPage from './pages/Chat';
// 替换 placeholder div:
<Route path="/chat" element={<AuthGuard><ChatPage /></AuthGuard>} />
```

- [ ] **Step 6: 提交**

```bash
git add frontend/
git commit -m "feat: add Chat page with SSE streaming, session list, and message bubbles"
```

---

## Phase 3: 工具调用 & 扩展

### Task 9: MCP Engine

**Files:**
- Create: `backend/app/models/mcp_server.py`, `backend/app/services/mcp_engine.py`, `backend/app/schemas/skill.py`（包含 MCP schemas）
- Modify: `backend/app/models/__init__.py` — 导出 MCPServer

**Interfaces:**
- Produces: `MCPEngine` (start/stop/call/list_tools), `MCPServer` model
- Consumes: `settings` from Task 1

- [ ] **Step 1: 创建 MCPServer 模型**

```python
# backend/app/models/mcp_server.py
import uuid
from datetime import datetime
from sqlalchemy import String, Boolean, DateTime, JSON, func
from sqlalchemy.orm import Mapped, mapped_column
from app.core.database import Base

class MCPServer(Base):
    __tablename__ = "mcp_servers"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    command: Mapped[str] = mapped_column(String(500), nullable=False)
    args: Mapped[dict] = mapped_column(JSON, default=list)
    env: Mapped[dict] = mapped_column(JSON, default=dict)
    tools: Mapped[dict] = mapped_column(JSON, default=list)
    status: Mapped[str] = mapped_column(String(10), default="stopped")
    auto_start: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
```

- [ ] **Step 2: 创建 MCPEngine**

```python
# backend/app/services/mcp_engine.py
import json
import asyncio
import subprocess
from pathlib import Path
from app.core.config import settings

class MCPServerInstance:
    def __init__(self, server_id: str, command: str, args: list[str], env: dict):
        self.id = server_id
        self.command = command
        self.args = args
        self.env = env
        self.process: subprocess.Popen | None = None
        self.tools: list[dict] = []

class MCPEngine:
    def __init__(self):
        self._servers: dict[str, MCPServerInstance] = {}

    async def start(self, server_id: str, command: str, args: list[str] | None = None, env: dict | None = None) -> bool:
        if server_id in self._servers:
            return True
        try:
            instance = MCPServerInstance(server_id, command, args or [], env or {})
            merged_env = {**subprocess.os.environ, **(env or {})}
            instance.process = subprocess.Popen(
                [command] + (args or []),
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                env=merged_env, text=True,
            )
            self._servers[server_id] = instance
            return True
        except Exception:
            return False

    async def stop(self, server_id: str):
        instance = self._servers.pop(server_id, None)
        if instance and instance.process:
            instance.process.terminate()
            try:
                instance.process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                instance.process.kill()

    async def list_tools(self, server_id: str) -> list[dict]:
        instance = self._servers.get(server_id)
        if not instance:
            return []
        if instance.tools:
            return instance.tools
        # 通过 stdio 请求 tools/list
        try:
            request = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}})
            if instance.process and instance.process.stdin:
                instance.process.stdin.write(request + "\n")
                instance.process.stdin.flush()
                line = instance.process.stdout.readline()
                resp = json.loads(line)
                instance.tools = resp.get("result", {}).get("tools", [])
        except Exception:
            pass
        return instance.tools

    async def call_tool(self, server_id: str, tool_name: str, args: dict) -> str:
        instance = self._servers.get(server_id)
        if not instance or not instance.process:
            return json.dumps({"error": "Server not running"})
        try:
            request = json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": tool_name, "arguments": args}})
            instance.process.stdin.write(request + "\n")
            instance.process.stdin.flush()
            line = instance.process.stdout.readline()
            return line
        except Exception as e:
            return json.dumps({"error": str(e)})

    async def health(self, server_id: str) -> bool:
        instance = self._servers.get(server_id)
        return instance is not None and instance.process is not None and instance.process.poll() is None
```

- [ ] **Step 3: 更新 models/__init__.py**

```python
from app.models.mcp_server import MCPServer
```

- [ ] **Step 4: 创建 MCP API**

```python
# backend/app/api/mcp.py
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.api.deps import get_current_user
from app.models.mcp_server import MCPServer
from app.services.mcp_engine import MCPEngine

router = APIRouter(prefix="/api/mcp", tags=["mcp"])
mcp_engine = MCPEngine()

@router.get("/servers")
async def list_servers(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(MCPServer))
    return list(result.scalars().all())

@router.post("/servers")
async def add_server(data: dict, db: AsyncSession = Depends(get_db), _=Depends(get_current_user)):
    srv = MCPServer(name=data["name"], command=data["command"],
                     args=data.get("args", []), env=data.get("env", {}))
    db.add(srv)
    await db.commit()
    if data.get("auto_start", True):
        await mcp_engine.start(srv.id, srv.command, srv.args, srv.env)
        srv.status = "running"
    await db.commit()
    return srv

@router.post("/servers/{server_id}/start")
async def start_server(server_id: str, db: AsyncSession = Depends(get_db)):
    srv = await db.get(MCPServer, server_id)
    if not srv: raise HTTPException(404, detail="MCP 服务器不存在")
    ok = await mcp_engine.start(server_id, srv.command, srv.args, srv.env)
    srv.status = "running" if ok else "error"
    await db.commit()
    return {"status": srv.status}

@router.post("/servers/{server_id}/stop")
async def stop_server(server_id: str, db: AsyncSession = Depends(get_db)):
    await mcp_engine.stop(server_id)
    srv = await db.get(MCPServer, server_id)
    if srv: srv.status = "stopped"; await db.commit()
    return {"status": "stopped"}

@router.get("/servers/{server_id}/tools")
async def list_server_tools(server_id: str):
    return await mcp_engine.list_tools(server_id)

@router.post("/servers/{server_id}/tools/{tool_name}/call")
async def call_tool(server_id: str, tool_name: str, args: dict = {}):
    return await mcp_engine.call_tool(server_id, tool_name, args)
```

```python
# 在 api/__init__.py 注册:
from app.api.mcp import router as mcp_router
api_router.include_router(mcp_router)
```

- [ ] **Step 5: 提交**

```bash
git add backend/app/models/mcp_server.py backend/app/services/mcp_engine.py backend/app/api/mcp.py
git commit -m "feat: add MCP Engine with subprocess management, tool discovery, and REST API"
```

---

### Task 10: Skill Service & API

**Files:**
- Create: `backend/app/models/skill.py`, `backend/app/services/skill.py`, `backend/app/api/skill.py`
- Modify: `backend/app/models/__init__.py`, `backend/app/api/__init__.py`

**Interfaces:**
- Produces: `SkillService` (install/uninstall/configure/enable), `Skill` model, `GET/POST/DELETE /api/skills`
- Consumes: `settings.SKILLS_DIR` from Task 1

- [ ] **Step 1: 创建 Skill 模型**

```python
# backend/app/models/skill.py
import uuid
from datetime import datetime
from sqlalchemy import String, Boolean, DateTime, JSON, Text, func
from sqlalchemy.orm import Mapped, mapped_column
from app.core.database import Base

class Skill(Base):
    __tablename__ = "skills"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    version: Mapped[str] = mapped_column(String(20), default="1.0.0")
    description: Mapped[str] = mapped_column(String(500), default="")
    author: Mapped[str] = mapped_column(String(100), default="")
    prompt_content: Mapped[str] = mapped_column(Text, default="")
    tools_config: Mapped[dict] = mapped_column(JSON, default=list)
    config_schema: Mapped[dict] = mapped_column(JSON, default=dict)
    user_config: Mapped[dict] = mapped_column(JSON, default=dict)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    installed_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
```

- [ ] **Step 2: 创建 SkillService**

```python
# backend/app/services/skill.py
import yaml
import shutil
from pathlib import Path
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.skill import Skill
from app.core.config import settings

class SkillService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def list_installed(self) -> list[Skill]:
        result = await self.db.execute(select(Skill))
        return list(result.scalars().all())

    async def install(self, package_path: str) -> Skill:
        pkg = Path(package_path)
        if not pkg.exists():
            raise ValueError("Skill 包不存在")
        # 解析 skill.yaml
        meta_file = pkg / "skill.yaml"
        if not meta_file.exists():
            raise ValueError("缺少 skill.yaml")
        with open(meta_file, encoding="utf-8") as f:
            meta = yaml.safe_load(f)

        name = meta["name"]
        existing = await self.db.execute(select(Skill).where(Skill.name == name))
        if existing.scalar_one_or_none():
            raise ValueError(f"Skill '{name}' 已安装")

        prompt = ""
        prompt_file = pkg / "prompt.md"
        if prompt_file.exists():
            prompt = prompt_file.read_text(encoding="utf-8")

        skill = Skill(
            name=name, version=meta.get("version", "1.0.0"),
            description=meta.get("description", ""), author=meta.get("author", ""),
            prompt_content=prompt, tools_config=meta.get("tools", []),
            config_schema=meta.get("config_schema", {}),
        )
        self.db.add(skill)
        await self.db.commit()

        # 复制到 skills 目录
        dest = settings.SKILLS_DIR / name
        if dest.exists():
            shutil.rmtree(dest)
        shutil.copytree(pkg, dest)
        return skill

    async def uninstall(self, skill_id: str):
        skill = await self.db.get(Skill, skill_id)
        if skill:
            dest = settings.SKILLS_DIR / skill.name
            if dest.exists():
                shutil.rmtree(dest)
            await self.db.delete(skill)
            await self.db.commit()

    async def configure(self, skill_id: str, config: dict) -> Skill:
        skill = await self.db.get(Skill, skill_id)
        if not skill:
            raise ValueError("Skill 不存在")
        skill.user_config = config
        await self.db.commit()
        return skill

    async def toggle(self, skill_id: str) -> Skill:
        skill = await self.db.get(Skill, skill_id)
        if not skill:
            raise ValueError("Skill 不存在")
        skill.enabled = not skill.enabled
        await self.db.commit()
        return skill

    async def get_active(self) -> list[Skill]:
        result = await self.db.execute(select(Skill).where(Skill.enabled == True))
        return list(result.scalars().all())
```

- [ ] **Step 3: 创建 Skill API**

```python
# backend/app/api/skill.py
from fastapi import APIRouter, Depends, HTTPException, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.api.deps import get_current_user
from app.services.skill import SkillService

router = APIRouter(prefix="/api/skills", tags=["skills"])

@router.get("")
async def list_skills(db: AsyncSession = Depends(get_db)):
    return await SkillService(db).list_installed()

@router.post("/install")
async def install_skill(package_path: str, db: AsyncSession = Depends(get_db), _=Depends(get_current_user)):
    try:
        return await SkillService(db).install(package_path)
    except ValueError as e:
        raise HTTPException(400, detail=str(e))

@router.delete("/{skill_id}")
async def uninstall_skill(skill_id: str, db: AsyncSession = Depends(get_db), _=Depends(get_current_user)):
    await SkillService(db).uninstall(skill_id)
    return {"ok": True}

@router.put("/{skill_id}/config")
async def configure_skill(skill_id: str, config: dict, db: AsyncSession = Depends(get_db), _=Depends(get_current_user)):
    return await SkillService(db).configure(skill_id, config)

@router.post("/{skill_id}/toggle")
async def toggle_skill(skill_id: str, db: AsyncSession = Depends(get_db), _=Depends(get_current_user)):
    return await SkillService(db).toggle(skill_id)
```

- [ ] **Step 4: 注册路由**

```python
# 在 api/__init__.py 中添加:
from app.api.skill import router as skill_router
api_router.include_router(skill_router)
```

- [ ] **Step 5: 提交**

```bash
git add backend/app/models/skill.py backend/app/services/skill.py backend/app/api/skill.py
git commit -m "feat: add Skill service with install/uninstall/configure and API"
```

---

## Phase 4: 文档生成

### Task 11: Template Service & API

**Files:**
- Create: `backend/app/models/template.py`, `backend/app/services/template.py`, `backend/app/schemas/template.py`, `backend/app/api/template.py`
- Modify: `backend/app/api/__init__.py` — 注册 template router

**Interfaces:**
- Produces: `TemplateService` (CRUD + docx upload/export), `Template` model

- [ ] **Step 1: 创建 Template 模型**

```python
# backend/app/models/template.py
import uuid
from datetime import datetime
from sqlalchemy import String, Integer, DateTime, JSON, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column
from app.core.database import Base

class Template(Base):
    __tablename__ = "templates"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    type: Mapped[str] = mapped_column(String(10), default="user")
    category: Mapped[str] = mapped_column(String(50), default="通用")
    version: Mapped[int] = mapped_column(Integer, default=1)
    content: Mapped[dict] = mapped_column(JSON, default=dict)
    variables: Mapped[dict] = mapped_column(JSON, default=list)
    style_config: Mapped[dict] = mapped_column(JSON, default=dict)
    file_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    created_by: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())
```

- [ ] **Step 2: 创建 template schemas**

```python
# backend/app/schemas/template.py
from pydantic import BaseModel

class VariableDef(BaseModel):
    name: str
    type: str  # user_input | ai_gen | mixed
    default_value: str | None = None
    description: str = ""

class TemplateCreate(BaseModel):
    name: str
    category: str = "通用"
    content: dict = {}

class TemplateUpdate(BaseModel):
    name: str | None = None
    content: dict | None = None
    variables: list[VariableDef] | None = None
    style_config: dict | None = None

class TemplateRead(BaseModel):
    id: str
    name: str
    type: str
    category: str
    version: int
    content: dict
    variables: list[dict]
    created_by: int
    created_at: str
    updated_at: str
    class Config: from_attributes = True
```

- [ ] **Step 3: 创建 TemplateService**

```python
# backend/app/services/template.py
import json
from docx import Document
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.template import Template

class TemplateService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def list_templates(self, type: str | None = None) -> list[Template]:
        q = select(Template)
        if type:
            q = q.where(Template.type == type)
        result = await self.db.execute(q.order_by(Template.updated_at.desc()))
        return list(result.scalars().all())

    async def get(self, template_id: str) -> Template | None:
        return await self.db.get(Template, template_id)

    async def create(self, name: str, category: str, user_id: int, content: dict | None = None) -> Template:
        tmpl = Template(name=name, category=category, created_by=user_id, content=content or {})
        self.db.add(tmpl)
        await self.db.commit()
        await self.db.refresh(tmpl)
        return tmpl

    async def update(self, template_id: str, data: dict) -> Template:
        tmpl = await self.db.get(Template, template_id)
        if not tmpl:
            raise ValueError("模板不存在")
        for k, v in data.items():
            if v is not None:
                setattr(tmpl, k, v)
        tmpl.version += 1
        await self.db.commit()
        return tmpl

    async def upload_docx(self, file_path: str, name: str, user_id: int) -> Template:
        doc = Document(file_path)
        # 提取占位符 {{variable}} 模式
        variables = []
        content_parts = []
        for para in doc.paragraphs:
            text = para.text
            content_parts.append({"type": "paragraph", "text": text, "style": para.style.name})
            import re
            for match in re.finditer(r'\{\{(\w+)\}\}', text):
                vname = match.group(1)
                if not any(v["name"] == vname for v in variables):
                    variables.append({"name": vname, "type": "ai_gen", "description": ""})

        tmpl = Template(
            name=name, type="user", category="导入模板", created_by=user_id,
            content={"parts": content_parts}, variables=variables,
            file_path=file_path,
        )
        self.db.add(tmpl)
        await self.db.commit()
        await self.db.refresh(tmpl)
        return tmpl
```

- [ ] **Step 4: 创建 template API**

```python
# backend/app/api/template.py
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.api.deps import get_current_user
from app.services.template import TemplateService
from app.schemas.template import TemplateCreate, TemplateUpdate, TemplateRead

router = APIRouter(prefix="/api/templates", tags=["templates"])

@router.get("", response_model=list[TemplateRead])
async def list_templates(type: str | None = None, db: AsyncSession = Depends(get_db)):
    return await TemplateService(db).list_templates(type)

@router.get("/{template_id}", response_model=TemplateRead)
async def get_template(template_id: str, db: AsyncSession = Depends(get_db)):
    tmpl = await TemplateService(db).get(template_id)
    if not tmpl:
        raise HTTPException(404, detail="模板不存在")
    return tmpl

@router.post("", response_model=TemplateRead)
async def create_template(data: TemplateCreate, user_id: int = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    return await TemplateService(db).create(data.name, data.category, user_id, data.content)

@router.put("/{template_id}", response_model=TemplateRead)
async def update_template(template_id: str, data: TemplateUpdate, db: AsyncSession = Depends(get_db)):
    try:
        return await TemplateService(db).update(template_id, data.model_dump(exclude_none=True))
    except ValueError as e:
        raise HTTPException(404, detail=str(e))

@router.post("/upload", response_model=TemplateRead)
async def upload_template(file: UploadFile = File(...), user_id: int = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    import tempfile, os
    from app.core.config import settings
    user_dir = settings.UPLOADS_DIR / str(user_id)
    user_dir.mkdir(parents=True, exist_ok=True)
    file_path = user_dir / file.filename
    with open(file_path, "wb") as f:
        f.write(await file.read())
    return await TemplateService(db).upload_docx(str(file_path), file.filename.replace(".docx", ""), user_id)
```

- [ ] **Step 5: 提交**

```bash
git add backend/app/models/template.py backend/app/services/template.py backend/app/schemas/template.py backend/app/api/template.py
git commit -m "feat: add Template service with CRUD and docx upload/parse"
```

---

### Task 12: Word 生成 Service

**Files:**
- Create: `backend/app/models/doc_task.py`, `backend/app/services/docgen/__init__.py`, `backend/app/services/docgen/word.py`, `backend/app/schemas/doc.py`, `backend/app/api/doc.py`
- Modify: `backend/app/api/__init__.py` — 注册 doc router

**Interfaces:**
- Produces: `WordGenerator.generate()`, DocTask 模型, `POST /api/doc/generate/word`

- [ ] **Step 1: 创建 DocTask 模型**

```python
# backend/app/models/doc_task.py
import uuid
from datetime import datetime
from sqlalchemy import String, Float, DateTime, ForeignKey, Text, func
from sqlalchemy.orm import Mapped, mapped_column
from app.core.database import Base

class DocTask(Base):
    __tablename__ = "doc_tasks"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    session_id: Mapped[str] = mapped_column(String(36), ForeignKey("sessions.id"), nullable=False)
    type: Mapped[str] = mapped_column(String(10), nullable=False)
    template_id: Mapped[str] = mapped_column(String(36), ForeignKey("templates.id"), nullable=False)
    status: Mapped[str] = mapped_column(String(10), default="pending")
    progress: Mapped[float] = mapped_column(Float, default=0.0)
    result_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    completed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
```

- [ ] **Step 2: 创建 WordGenerator**

```python
# backend/app/services/docgen/word.py
from pathlib import Path
from docx import Document
from docx.shared import Pt, Cm
from app.core.config import settings
from app.models.template import Template
from app.services.chat import session_store

class WordGenerator:
    async def generate(self, session_id: str, template: Template, project_name: str, version: int = 1,
                       llm_generator=None) -> Path:
        doc = Document()
        # 样式设置
        style = doc.styles['Normal']
        style.font.size = Pt(12)
        style.font.name = '宋体'

        ctx = session_store.get(session_id)
        messages = ctx.messages if ctx else []

        # 从模板变量和对话历史生成内容
        variables = template.variables or []
        for var in variables:
            if var["type"] == "user_input":
                content = var.get("default_value", "")
            elif var["type"] == "ai_gen":
                # 调 LLM 生成该节内容
                if llm_generator:
                    content = await llm_generator(var["name"], var.get("description", ""), messages)
                else:
                    content = f"[{var['name']} - 待 AI 生成]"
            else:
                draft = var.get("default_value", "")
                if llm_generator:
                    content = await llm_generator(var["name"], f"润色以下内容: {draft}", messages)
                else:
                    content = draft

            doc.add_heading(var["name"], level=1)
            for para_text in content.split('\n'):
                if para_text.strip():
                    doc.add_paragraph(para_text.strip())

        # 保存
        output_dir = settings.OUTPUTS_DIR / session_id
        output_dir.mkdir(parents=True, exist_ok=True)
        filename = f"{project_name}v{version}.docx"
        filepath = output_dir / filename
        doc.save(str(filepath))
        return filepath
```

- [ ] **Step 3: 创建 Doc API**

```python
# backend/app/api/doc.py
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.api.deps import get_current_user
from app.models.template import Template
from app.models.doc_task import DocTask
from app.services.docgen.word import WordGenerator
from datetime import datetime

router = APIRouter(prefix="/api/doc", tags=["doc"])

@router.post("/generate/word")
async def generate_word(session_id: str, template_id: str, project_name: str, version: int = 1,
                        user_id: int = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    template = await db.get(Template, template_id)
    if not template:
        raise HTTPException(404, detail="模板不存在")

    task = DocTask(session_id=session_id, type="word", template_id=template_id, status="running")
    db.add(task)
    await db.commit()

    try:
        gen = WordGenerator()
        filepath = await gen.generate(session_id, template, project_name, version)
        task.status = "done"
        task.progress = 1.0
        task.result_path = str(filepath)
        task.completed_at = datetime.now()
        await db.commit()
        return {"task_id": task.id, "status": "done", "result_path": str(filepath)}
    except Exception as e:
        task.status = "failed"
        task.error = str(e)
        await db.commit()
        raise HTTPException(500, detail=str(e))

@router.get("/task/{task_id}")
async def get_task(task_id: str, db: AsyncSession = Depends(get_db)):
    task = await db.get(DocTask, task_id)
    if not task:
        raise HTTPException(404, detail="任务不存在")
    return {"id": task.id, "status": task.status, "progress": task.progress, "result_path": task.result_path, "error": task.error}

@router.get("/download/{task_id}")
async def download(task_id: str, db: AsyncSession = Depends(get_db)):
    task = await db.get(DocTask, task_id)
    if not task or not task.result_path:
        raise HTTPException(404, detail="文件不存在")
    return FileResponse(task.result_path, filename=Path(task.result_path).name)
```

- [ ] **Step 4: 注册路由并提交**

```bash
git add backend/app/models/doc_task.py backend/app/services/docgen/ backend/app/schemas/doc.py backend/app/api/doc.py
git commit -m "feat: add Word generation service and API"
```

---

### Task 13: PPTX 生成 Service

**Files:**
- Create: `backend/app/services/docgen/pptx.py`
- Modify: `backend/app/api/doc.py` — 添加 POST /generate/pptx

**Interfaces:**
- Produces: `PPTXGenerator.generate()`

- [ ] **Step 1: 创建 PPTXGenerator**

```python
# backend/app/services/docgen/pptx.py
from pathlib import Path
from pptx import Presentation
from pptx.util import Inches, Pt
from app.core.config import settings

class PPTXGenerator:
    async def generate(self, session_id: str, project_name: str, version: int = 1,
                       word_content: str = "", llm_summarizer=None) -> Path:
        prs = Presentation()
        prs.slide_width = Inches(13.333)
        prs.slide_height = Inches(7.5)

        # 标题页
        slide = prs.slides.add_slide(prs.slide_layouts[0])
        if slide.shapes.title:
            slide.shapes.title.text = project_name
        if len(slide.placeholders) > 1:
            slide.placeholders[1].text = f"版本 v{version}"

        # 目录页
        slide = prs.slides.add_slide(prs.slide_layouts[1])
        if slide.shapes.title:
            slide.shapes.title.text = "目录"

        sections = ["项目概述", "需求分析", "技术方案", "实施计划", "预算与效益", "风险评估"]
        for section in sections:
            # 章节标题页
            slide = prs.slides.add_slide(prs.slide_layouts[1])
            if slide.shapes.title:
                slide.shapes.title.text = section
            if len(slide.placeholders) > 1:
                content = f"{section} 的核心内容..."
                if llm_summarizer:
                    content = await llm_summarizer(section, word_content)
                slide.placeholders[1].text = content

        # 保存
        output_dir = settings.OUTPUTS_DIR / session_id
        output_dir.mkdir(parents=True, exist_ok=True)
        filename = f"{project_name}v{version}.pptx"
        filepath = output_dir / filename
        prs.save(str(filepath))
        return filepath
```

- [ ] **Step 2: 在 doc.py 添加 PPTX 端点**

```python
@router.post("/generate/pptx")
async def generate_pptx(session_id: str, project_name: str, version: int = 1,
                        user_id: int = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    task = DocTask(session_id=session_id, type="pptx", template_id="", status="running")
    db.add(task)
    await db.commit()
    try:
        gen = PPTXGenerator()
        filepath = await gen.generate(session_id, project_name, version)
        task.status = "done"; task.progress = 1.0; task.result_path = str(filepath); task.completed_at = datetime.now()
        await db.commit()
        return {"task_id": task.id, "status": "done", "result_path": str(filepath)}
    except Exception as e:
        task.status = "failed"; task.error = str(e); await db.commit()
        raise HTTPException(500, detail=str(e))
```

- [ ] **Step 3: 提交**

```bash
git add backend/app/services/docgen/pptx.py backend/app/api/doc.py
git commit -m "feat: add PPTX generation service and API endpoint"
```

---

## Phase 5: 前端完善 & 测试

### Task 14: 前端模板管理页

**Files:**
- Create: `frontend/src/pages/Template/index.tsx`, `frontend/src/pages/Template/TemplateList.tsx`, `frontend/src/pages/Template/VariablePanel.tsx`, `frontend/src/api/template.ts`
- Modify: `frontend/src/App.tsx` — 添加路由

- [ ] **Step 1: 创建 template API**

```typescript
// frontend/src/api/template.ts
import client from './client';
import type { Template } from '../types';

export async function listTemplates(type?: string): Promise<Template[]> {
  const res = await client.get('/api/templates', { params: { type } });
  return res.data;
}

export async function getTemplate(id: string): Promise<Template> {
  const res = await client.get(`/api/templates/${id}`);
  return res.data;
}

export async function createTemplate(name: string, category?: string): Promise<Template> {
  const res = await client.post('/api/templates', { name, category });
  return res.data;
}

export async function updateTemplate(id: string, data: Partial<Template>): Promise<Template> {
  const res = await client.put(`/api/templates/${id}`, data);
  return res.data;
}

export async function uploadTemplate(file: File): Promise<Template> {
  const form = new FormData();
  form.append('file', file);
  const res = await client.post('/api/templates/upload', form);
  return res.data;
}
```

- [ ] **Step 2: 创建 Template 管理页（简化版布局）**

```typescript
// frontend/src/pages/Template/index.tsx
import { useState, useEffect } from 'react';
import { Layout, Button, Upload, message } from 'antd';
import { PlusOutlined, UploadOutlined } from '@ant-design/icons';
import TemplateList from './TemplateList';
import VariablePanel from './VariablePanel';
import { listTemplates, createTemplate, uploadTemplate } from '../../api/template';
import type { Template } from '../../types';

const { Sider, Content } = Layout;

export default function TemplatePage() {
  const [templates, setTemplates] = useState<Template[]>([]);
  const [selected, setSelected] = useState<Template | null>(null);

  useEffect(() => { listTemplates().then(setTemplates); }, []);

  const handleCreate = async () => {
    const t = await createTemplate('新模板');
    setTemplates([t, ...templates]);
    setSelected(t);
    message.success('模板已创建');
  };

  const handleUpload = async (file: File) => {
    const t = await uploadTemplate(file);
    setTemplates([t, ...templates]);
    message.success('模板上传成功');
    return false; // 阻止默认上传行为
  };

  return (
    <Layout style={{ height: '100vh' }}>
      <Sider width={240} style={{ background: '#fff', borderRight: '1px solid #f0f0f0', padding: 12 }}>
        <Button type="primary" icon={<PlusOutlined />} block onClick={handleCreate}>新建模板</Button>
        <Upload beforeUpload={handleUpload} showUploadList={false}>
          <Button icon={<UploadOutlined />} block style={{ marginTop: 8 }}>上传 .docx</Button>
        </Upload>
        <TemplateList templates={templates} selectedId={selected?.id} onSelect={setSelected} />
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
```

- [ ] **Step 3: 创建子组件**

```typescript
// frontend/src/pages/Template/TemplateList.tsx
import { List, Tag } from 'antd';
import { FileTextOutlined } from '@ant-design/icons';
import type { Template } from '../../types';

export default function TemplateList({ templates, selectedId, onSelect }: {
  templates: Template[]; selectedId?: string; onSelect: (t: Template) => void;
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
          <span>{t.name}</span>
          <Tag color={t.type === 'preset' ? 'blue' : 'green'}>{t.type === 'preset' ? '预设' : '自定义'}</Tag>
        </List.Item>
      )}
    />
  );
}
```

```typescript
// frontend/src/pages/Template/VariablePanel.tsx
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
```

- [ ] **Step 4: 更新路由**

```typescript
// 在 App.tsx 添加:
import TemplatePage from './pages/Template';
<Route path="/templates" element={<AuthGuard><TemplatePage /></AuthGuard>} />
```

- [ ] **Step 5: 提交**

```bash
git add frontend/
git commit -m "feat: add Template management page with list and variable panel"
```

---

### Task 15: 前端 Skill/MCP 市场 & 设置页

**Files:**
- Create: `frontend/src/pages/SkillMarket/index.tsx`, `frontend/src/pages/SkillMarket/SkillCard.tsx`, `frontend/src/pages/SkillMarket/MCPServerPanel.tsx`, `frontend/src/pages/Settings/index.tsx`, `frontend/src/api/skill.ts`, `frontend/src/api/doc.ts`
- Modify: `frontend/src/App.tsx` — 添加路由

**Interfaces:**
- Produces: SkillMarket 页、Settings 页
- Consumes: `/api/skills`, `/api/mcp`

- [ ] **Step 1: 创建 skill API**

```typescript
// frontend/src/api/skill.ts
import client from './client';
import type { Skill, MCPServer } from '../types';

export async function listSkills(): Promise<Skill[]> {
  return (await client.get('/api/skills')).data;
}

export async function installSkill(packagePath: string): Promise<Skill> {
  return (await client.post('/api/skills/install', null, { params: { package_path: packagePath } })).data;
}

export async function uninstallSkill(id: string) {
  await client.delete(`/api/skills/${id}`);
}

export async function toggleSkill(id: string): Promise<Skill> {
  return (await client.post(`/api/skills/${id}/toggle`)).data;
}

export async function configureSkill(id: string, config: Record<string, unknown>): Promise<Skill> {
  return (await client.put(`/api/skills/${id}/config`, config)).data;
}
```

- [ ] **Step 2: 创建 Skill/MCP 市场页**

```typescript
// frontend/src/pages/SkillMarket/index.tsx
import { useState, useEffect } from 'react';
import { Card, Row, Col, Button, Input, message, Tabs } from 'antd';
import SkillCard from './SkillCard';
import MCPServerPanel from './MCPServerPanel';
import { listSkills, installSkill, uninstallSkill, toggleSkill } from '../../api/skill';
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

  return (
    <div style={{ padding: 24 }}>
      <h2>Skill & MCP 市场</h2>
      <Tabs items={[
        { key: 'skills', label: 'Skills',
          children: (
            <>
              <div style={{ marginBottom: 16 }}>
                <Input.Search value={installPath} onChange={(e) => setInstallPath(e.target.value)}
                  placeholder="输入 Skill 包路径..." enterButton="安装" onSearch={handleInstall} style={{ maxWidth: 500 }} />
              </div>
              <Row gutter={[16, 16]}>
                {skills.map((s) => (
                  <Col span={8} key={s.id}>
                    <SkillCard skill={s} onToggle={() => toggleSkill(s.id).then(() => listSkills().then(setSkills))}
                      onUninstall={() => uninstallSkill(s.id).then(() => setSkills(skills.filter(x => x.id !== s.id)))} />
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
```

```typescript
// frontend/src/pages/SkillMarket/SkillCard.tsx
import { Card, Tag, Button, Space, Popconfirm } from 'antd';
import type { Skill } from '../../types';

export default function SkillCard({ skill, onToggle, onUninstall }: {
  skill: Skill; onToggle: () => void; onUninstall: () => void;
}) {
  return (
    <Card title={skill.name} size="small" extra={<Tag color={skill.enabled ? 'green' : 'default'}>{skill.enabled ? '已启用' : '已禁用'}</Tag>}>
      <p>{skill.description}</p>
      <p style={{ color: '#999' }}>v{skill.version} by {skill.author}</p>
      <Space>
        <Button size="small" onClick={onToggle}>{skill.enabled ? '禁用' : '启用'}</Button>
        <Popconfirm title="确定卸载?" onConfirm={onUninstall}>
          <Button size="small" danger>卸载</Button>
        </Popconfirm>
      </Space>
    </Card>
  );
}
```

```typescript
// frontend/src/pages/SkillMarket/MCPServerPanel.tsx
import { useState } from 'react';
import { Table, Button, Tag, Input, Space, message } from 'antd';
import type { MCPServer } from '../../types';

export default function MCPServerPanel() {
  const [servers] = useState<MCPServer[]>([]);
  const [name, setName] = useState('');
  const [command, setCommand] = useState('');

  const handleAdd = async () => {
    try {
      await client.post('/api/mcp/servers', { name, command });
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
```

- [ ] **Step 3: 创建设置页**

```typescript
// frontend/src/pages/Settings/index.tsx
import { Tabs, Form, Input, Select, Button, Table, Popconfirm, message } from 'antd';
import { useAuthStore } from '../../stores/authStore';
import { useNavigate } from 'react-router-dom';

export default function SettingsPage() {
  const { logout } = useAuthStore();
  const navigate = useNavigate();

  const handleLogout = () => { logout(); navigate('/login'); };

  return (
    <div style={{ padding: 24 }}>
      <h2>系统设置</h2>
      <Tabs items={[
        { key: 'models', label: '模型配置',
          children: (
            <div>
              <Form layout="inline" style={{ marginBottom: 16 }}>
                <Form.Item label="名称"><Input placeholder="配置名称" /></Form.Item>
                <Form.Item label="Provider">
                  <Select options={[{ label: '百炼', value: 'bailian' }, { label: 'OpenAI', value: 'openai' }, { label: 'DeepSeek', value: 'deepseek' }, { label: 'Ollama', value: 'ollama' }]} style={{ width: 120 }} />
                </Form.Item>
                <Form.Item label="Model ID"><Input placeholder="qwen-max" /></Form.Item>
                <Form.Item label="API Key"><Input.Password /></Form.Item>
                <Form.Item label="优先级"><Input type="number" style={{ width: 80 }} /></Form.Item>
                <Button type="primary">添加</Button>
              </Form>
              <Table pagination={false} />
            </div>
          ),
        },
        { key: 'account', label: '账户',
          children: (
            <div>
              <p>当前用户: {useAuthStore.getState().user?.display_name}</p>
              <Button danger onClick={handleLogout}>退出登录</Button>
            </div>
          ),
        },
      ]} />
    </div>
  );
}
```

- [ ] **Step 4: 更新路由**

```typescript
import SkillMarketPage from './pages/SkillMarket';
import SettingsPage from './pages/Settings';
<Route path="/skills" element={<AuthGuard><SkillMarketPage /></AuthGuard>} />
<Route path="/settings" element={<AuthGuard><SettingsPage /></AuthGuard>} />
```

- [ ] **Step 5: 添加侧边栏导航**

修改 `ChatPage` 或创建独立布局组件，在侧边栏顶部添加导航链接到各页面。

- [ ] **Step 6: 提交**

```bash
git add frontend/
git commit -m "feat: add Skill marketplace, MCP panel, and settings pages"
```

---

### Task 16: ErrorBoundary、全局错误处理 & 端到端验证

**Files:**
- Create: `frontend/src/components/shared/ErrorBoundary.tsx`, `frontend/src/components/shared/Loading.tsx`, `backend/app/api/error_handler.py`
- Modify: `frontend/src/App.tsx` — 包裹 ErrorBoundary, `backend/app/main.py` — 注册异常处理

- [ ] **Step 1: 后端全局异常处理**

```python
# backend/app/api/error_handler.py
from fastapi import Request
from fastapi.responses import JSONResponse

async def global_exception_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content={"error": {"code": "INTERNAL_ERROR", "message": "服务器内部错误", "detail": str(exc), "recoverable": False}},
    )

# 在 main.py 注册:
from app.api.error_handler import global_exception_handler
app.add_exception_handler(Exception, global_exception_handler)
```

- [ ] **Step 2: 前端 ErrorBoundary**

```typescript
// frontend/src/components/shared/ErrorBoundary.tsx
import { Component, type ReactNode } from 'react';
import { Result, Button } from 'antd';

interface State { hasError: boolean; error: Error | null; }

export default class ErrorBoundary extends Component<{ children: ReactNode }, State> {
  state: State = { hasError: false, error: null };
  static getDerivedStateFromError(error: Error) { return { hasError: true, error }; }
  render() {
    if (this.state.hasError) {
      return <Result status="error" title="页面出错了" subTitle={this.state.error?.message}
        extra={<Button type="primary" onClick={() => window.location.reload()}>刷新页面</Button>} />;
    }
    return this.props.children;
  }
}
```

```typescript
// frontend/src/components/shared/Loading.tsx
import { Spin } from 'antd';
export default function Loading() {
  return <div style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', height: '100%' }}>
    <Spin size="large" tip="加载中..." />
  </div>;
}
```

- [ ] **Step 3: 包裹 App 并提交**

```bash
git add frontend/src/components/ backend/app/api/error_handler.py
git commit -m "feat: add global error handling, ErrorBoundary, and Loading component"
```

- [ ] **Step 4: 验证清单**

启动后端:
```bash
cd backend && uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

启动前端:
```bash
cd frontend && npm run dev
```

验证流程:
1. 访问 http://localhost:5173 → 跳转登录页
2. 注册新用户 → 进入对话页
3. 新建对话 → 发送消息 → 观察 SSE 流式回复
4. 上传模板 → 查看变量列表
5. Skill 市场页 → 安装/卸载
6. 生成文档 → 下载 .docx

---

## 验证计划

### 后端验证
```bash
# 运行所有测试
cd backend && python -m pytest tests/ -v

# 检查 API 文档
curl http://localhost:8000/docs  # FastAPI 自动生成的 Swagger UI

# 验证关键端点
curl -X POST http://localhost:8000/api/auth/register -H "Content-Type: application/json" -d '{"username":"test","password":"123456","display_name":"测试"}'
```

### 前端验证
```bash
cd frontend && npm run dev
# 访问 http://localhost:5173
# 1. 登录/注册
# 2. 新建对话 → 发送消息 → 观察 SSE 流
# 3. 模板管理 → 上传 .docx → 查看变量
# 4. Skill 市场 → 功能浏览
# 5. 生成文档 → 下载验证
```

### 集成验证
- 完整登录 → 对话 → 工具调用 → 文档生成 → 下载流程
- 多用户并发：两个不同浏览器登录不同账户，验证会话隔离
- LLM fallback：停用主模型，验证自动降级
- MCP 异常：配置错误 MCP 命令，验证错误处理
- 会话过期：等待/修改 JWT 过期时间，验证 401 拦截

---

> **下一阶段:** 执行本计划时，使用 superpowers:subagent-driven-development 或 superpowers:executing-plans 技能逐任务实施。
