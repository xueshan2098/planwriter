import json
import os
import re
from datetime import datetime
from pathlib import Path
from typing import AsyncIterator
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.session import Session, Message
from app.models.template import Template
from app.models.skill import Skill
from app.services.llm.base import ToolDef
from app.core.config import settings
from app.services.llm.router import LLMRouter
from app.schemas.chat import SessionUpdate

class SessionContext:
    def __init__(self, session_id: str, user_id: int):
        self.session_id = session_id
        self.user_id = user_id
        self.messages: list[dict] = []
        self.system_prompt: str = ""
        self.active_skills: list[str] = []
        self.active_skills_data: list[Skill] = []  # Full skill objects with configs
        self.active_mcp_tools: list[dict] = []
        self.template_context: dict = {}
        self.model_config: dict = {}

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

    async def delete_session(self, session_id: str, user_id: int) -> bool:
        sess = await self.db.get(Session, session_id)
        if not sess or sess.user_id != user_id:
            return False
        from sqlalchemy import delete as sa_delete
        await self.db.execute(sa_delete(Message).where(Message.session_id == session_id))
        await self.db.delete(sess)
        await self.db.commit()
        session_store.pop(session_id, None)
        return True

    async def update_session(self, session_id: str, user_id: int, data: SessionUpdate) -> Session | None:
        sess = await self.db.get(Session, session_id)
        if not sess or sess.user_id != user_id:
            return None
        if data.title is not None:
            sess.title = data.title
        if data.template_id is not None:
            sess.template_id = data.template_id
        await self.db.commit()
        await self.db.refresh(sess)
        return sess

    async def _verify_session_owner(self, session_id: str, user_id: int) -> Session | None:
        """Verify the session exists and belongs to the given user."""
        sess = await self.db.get(Session, session_id)
        if not sess or sess.user_id != user_id:
            return None
        return sess

    async def _load_active_skills(self) -> list[Skill]:
        """Load all enabled skills from the database."""
        result = await self.db.execute(
            select(Skill).where(Skill.enabled == True)
        )
        return list(result.scalars().all())

    def _build_skills_prompt(self, skills: list[Skill]) -> str:
        """Build the skills-aware portion of the system prompt."""
        if not skills:
            return ""
        parts = ["\n\n【已启用的技能】"]
        for s in skills:
            parts.append(f"\n### {s.name}")
            if s.description:
                parts.append(f"用途：{s.description}")
            # Inject user config + today's date as authoritative values
            if s.user_config and isinstance(s.user_config, dict) and s.user_config:
                tz = s.user_config.get("timezone", "Asia/Shanghai")
                today = datetime.now().strftime("%Y-%m-%d")
                weekday = ["星期一", "星期二", "星期三", "星期四", "星期五", "星期六", "星期日"][datetime.now().weekday()]
                timestamp = datetime.now().strftime("%H:%M")
                iso_time = datetime.now().strftime("%Y-%m-%dT%H:%M:%S")
                items = "\n".join(f"  {k} = {v}" for k, v in s.user_config.items())
                parts.append(
                    f"\n🔴 **强制指令（优先级最高）**：以下配置已预设，直接使用，禁止询问用户：\n{items}\n"
                    f"  today = {today} (时区 {tz})\n"
                    f"  weekday = {weekday}\n"
                    f"  timestamp = {timestamp}\n"
                    f"  iso_time = {iso_time}"
                )
            if s.prompt_content:
                # Append modified prompt — if config exists, tell AI to skip Step 1
                if s.user_config and s.user_config.get("vaultPath"):
                    parts.append(
                        "\n🔴 上述配置已就绪，请跳过 Step 1（确认配置），直接从 Step 2 开始执行。"
                    )
                parts.append(s.prompt_content)
        return "\n".join(parts)

    async def _load_template_context(self, session_id: str) -> dict:
        """Load template info for the session; store in ctx for tool use."""
        sess = await self.db.get(Session, session_id)
        if not sess or not sess.template_id:
            return {}

        tmpl = await self.db.get(Template, sess.template_id)
        if not tmpl:
            return {}

        sections = []
        if tmpl.content and isinstance(tmpl.content, dict):
            parts = tmpl.content.get("parts", [])
            for part in parts:
                if not isinstance(part, dict):
                    continue
                text = part.get("text", "").strip()
                style = part.get("style", "")
                if text:
                    is_heading = "Heading" in style or "heading" in style or len(text) <= 30
                    if is_heading:
                        sections.append(text)

        variables = []
        if tmpl.variables and isinstance(tmpl.variables, list):
            variables = tmpl.variables

        return {
            "template_id": tmpl.id,
            "name": tmpl.name,
            "category": tmpl.category,
            "sections": sections,
            "variables": variables,
        }

    def _build_template_prompt(self, ctx: SessionContext) -> str:
        """Build the template-aware portion of the system prompt."""
        tc = ctx.template_context
        if not tc:
            return ""

        lines = [
            f"\n\n【已选模板】用户选择了模板「{tc.get('name')}」（分类：{tc.get('category', '通用')}）。"
        ]

        sections = tc.get("sections", [])
        if sections:
            lines.append("模板包含以下章节：")
            for i, s in enumerate(sections, 1):
                lines.append(f"  {i}. {s}")
            lines.append("请按此章节结构引导用户逐章提供项目具体信息。")

        variables = tc.get("variables", [])
        if variables:
            lines.append("模板中需要用户补充的变量/占位符：")
            for v in variables:
                name = v.get("name", "")
                desc = v.get("description", "")
                label = f"{{{{{name}}}}}"
                if desc:
                    label += f" — {desc}"
                lines.append(f"  - {label}")
            lines.append("请逐步引导用户提供这些变量的具体值。")

        lines.append("每次提问1-2个关键问题，帮助用户充实各章节内容。不要一次性列出所有问题。")
        return "\n".join(lines)

    async def _handle_log_daily(self, content: str, ctx: SessionContext) -> str | None:
        """Directly handle /log-to-daily triggers without LLM. Returns result text or None."""
        triggers = ["/log-to-daily", "记录一下", "写日志", "log this", "保存到 Obsidian"]
        if not any(t in content for t in triggers):
            return None

        # Find log-to-daily skill config
        active_skills = await self._load_active_skills()
        cfg = {}
        for s in active_skills:
            if s.name == "log-to-daily" and s.user_config:
                cfg = s.user_config
                break
        if not cfg or not cfg.get("vaultPath"):
            return None  # Not configured, let LLM handle prompting

        vault = Path(cfg["vaultPath"])
        sub = cfg.get("dailySubfolder", "")
        target_dir = vault / sub if sub else vault
        today = datetime.now().strftime("%Y-%m-%d")
        weekday = ["星期一", "星期二", "星期三", "星期四", "星期五", "星期六", "星期日"][datetime.now().weekday()]
        timestamp = datetime.now().strftime("%H:%M")
        iso_time = datetime.now().strftime("%Y-%m-%dT%H:%M:%S")

        # Find next sequence number
        seq = 1
        if target_dir.exists():
            existing = sorted(target_dir.glob(f"{today}#*.md"))
            if existing:
                nums = []
                for f in existing:
                    try:
                        nums.append(int(f.stem.split("#")[-1]))
                    except ValueError:
                        pass
                seq = max(nums) + 1 if nums else 1

        filename = f"{today}#{seq}.md"
        filepath = target_dir / filename

        # Load full conversation history from database (ctx.messages may be empty after restart)
        db_msgs = await self.get_history(ctx.session_id)
        messages: list[dict] = [{"role": m.role, "content": m.content} for m in db_msgs]
        # Also include current trigger message
        messages.append({"role": "user", "content": content})

        # Deduplicate consecutive same-role messages (merge into one round)
        rounds: list[dict] = []
        for m in messages:
            if rounds and rounds[-1]["role"] == m["role"]:
                rounds[-1]["content"] += "\n" + m["content"]
            else:
                rounds.append({"role": m["role"], "content": m["content"]})

        # Extract files mentioned from user messages
        files_mentioned: set[str] = set()
        for m in messages:
            if m["role"] == "user":
                for match in re.finditer(r'[\w/\\\.-]+\.[a-zA-Z]{1,6}\b', m["content"]):
                    fname = match.group(0).strip()
                    if len(fname) < 200:
                        files_mentioned.add(fname)

        # Build structured summary
        summary_parts: list[str] = []
        summary_parts.append("## 对话概要\n")

        for i, r in enumerate(rounds, 1):
            role_label = "👤 用户" if r["role"] == "user" else "🤖 AI"
            text = r["content"].strip()
            if len(text) > 500:
                text = text[:500] + "..."
            summary_parts.append(f"### {i}. {role_label}\n{text}\n")

        # Build file list
        files_section = ""
        if files_mentioned:
            files_section = "\n## 涉及文件\n\n" + "\n".join(f"- `{f}`" for f in sorted(files_mentioned))

        entry = f"""---
tags: [daily]
created: {iso_time}
modified: {iso_time}
seq: {seq}
---

# {today} {weekday} #{seq}

### 🕐 {timestamp} 📌 方案编制工作记录

**对话轮次：** {len(rounds)} 轮
**涉及文件数：** {len(files_mentioned)}

{''.join(summary_parts)}{files_section}

---

*由 Planwriter 自动记录*
"""

        target_dir.mkdir(parents=True, exist_ok=True)
        filepath.write_text(entry, encoding="utf-8")
        print(f"[LOG-DAILY] Written: {filepath}")
        return f"✅ 已记录到 Obsidian：{filename}"

    async def send_message(self, session_id: str, content: str, user_id: int,
                           provider: str = "bailian", model: str = "qwen-max") -> AsyncIterator[str]:
        # Verify session ownership
        sess = await self._verify_session_owner(session_id, user_id)
        if not sess:
            yield f"data: {json.dumps({'type': 'error', 'content': '会话不存在或无权访问'})}\n\n"
            yield "data: {\"type\": \"done\"}\n\n"
            return

        ctx = session_store.get(session_id) or SessionContext(session_id, user_id)
        session_store[session_id] = ctx

        # Direct handler for /log-to-daily — bypass LLM entirely
        log_result = await self._handle_log_daily(content, ctx)
        if log_result is not None:
            ctx.messages.append({"role": "user", "content": content})
            msg = Message(session_id=session_id, role="user", content=content)
            self.db.add(msg)
            ctx.messages.append({"role": "assistant", "content": log_result})
            ai_msg = Message(session_id=session_id, role="assistant", content=log_result)
            self.db.add(ai_msg)
            await self.db.commit()
            yield f"data: {json.dumps({'type': 'text', 'content': log_result})}\n\n"
            yield "data: {\"type\": \"done\"}\n\n"
            return
        session_store[session_id] = ctx

        # Auto-rename session based on first user message
        is_first = len(ctx.messages) == 0
        if is_first:
            sess = await self.db.get(Session, session_id)
            if sess and sess.title == "新建对话":
                sess.title = content[:20] + ("..." if len(content) > 20 else "")
                await self.db.commit()

        # Always reload template context (supports mid-conversation template switch)
        ctx.template_context = await self._load_template_context(session_id)

        # Load active skills and inject their prompts
        active_skills = await self._load_active_skills()
        ctx.active_skills = [s.name for s in active_skills]
        ctx.active_skills_data = active_skills  # Keep full objects for tool execution
        skills_prompt = self._build_skills_prompt(active_skills)

        ctx.messages.append({"role": "user", "content": content})
        msg = Message(session_id=session_id, role="user", content=content)
        self.db.add(msg)

        # Build system prompt: custom > template-aware > default, with skills injected
        template_prompt = self._build_template_prompt(ctx)

        if ctx.system_prompt:
            system_msg = ctx.system_prompt + skills_prompt + template_prompt
        elif template_prompt:
            system_msg = (
                "你是方案编制专家，负责帮助用户编写项目建设方案。\n\n"
                "【工作模式：模板引导】用户已选定方案模板，请根据模板的章节结构和变量要求，"
                "引导用户逐步提供项目相关信息。"
                + template_prompt +
                "\n\n当用户信息收集充分后，可调用 generate_outline 工具确认大纲，"
                "然后调用 fill_section 工具逐章节撰写详细内容。"
                "用专业、友好的语气与用户对话。"
                + skills_prompt
            )
        else:
            system_msg = (
                "你是方案编制专家，负责帮助用户编写项目建设方案。请严格按照以下阶段推进：\n\n"
                "【阶段1：需求采集】用户描述项目后，你需要通过对话采集关键信息，包括但不限于："
                "项目背景与目标、建设范围与规模、预算限制、技术偏好、时间要求、现有IT基础设施等。"
                "每次提问1-2个最关键的问题，不要一次性列出所有问题。\n\n"
                "【阶段2：模板推荐】需求明确后，建议用户到「模板管理」页面上传或选择方案模板，"
                "并告知你模板名称。你也可以根据项目类型推荐合适的模板结构。\n\n"
                "【阶段3：生成大纲】模板确定后，调用 generate_outline 工具生成方案大纲，"
                "展示给用户确认。用户确认后进入下一阶段。\n\n"
                "【阶段4：撰写内容】大纲确认后，调用 fill_section 工具逐章节撰写详细内容。"
                "每写完一章，询问用户是否继续或需要调整。\n\n"
                "注意：在阶段1和阶段2没有完成前，不要调用任何工具。用专业、友好的语气与用户对话。"
                + skills_prompt
            )

        # Keep only recent rounds to avoid context overflow (each round = user+assistant+tool msgs)
        history_limit = settings.MAX_CHAT_HISTORY_ROUNDS * 3
        messages = [{"role": "system", "content": system_msg}] + ctx.messages[-history_limit:]
        tools = self._build_tools(ctx)
        max_rounds = 10

        try:
            for _ in range(max_rounds):
                full_content = ""
                tool_calls_buffer: dict[str, dict] = {}
                tool_call_index = 0

                async for chunk in self.llm.chat(provider, model, messages, tools):
                    if chunk.tool_calls:
                        for tc in chunk.tool_calls:
                            if tc.get("name"):
                                idx = str(tool_call_index)
                                tool_calls_buffer[idx] = {"id": idx, "name": tc["name"], "args": tc.get("args", "")}
                                tool_call_index += 1
                            elif tc.get("args"):
                                keys = list(tool_calls_buffer.keys())
                                if keys:
                                    tool_calls_buffer[keys[-1]]["args"] = tool_calls_buffer[keys[-1]].get("args", "") + tc["args"]
                    if chunk.content:
                        full_content += chunk.content
                        yield f"data: {json.dumps({'type': 'text', 'content': chunk.content})}\n\n"

                if tool_calls_buffer:
                    tool_list = list(tool_calls_buffer.values())
                    print(f"[CHAT] Tool calls detected: {[t['name'] for t in tool_list]}")
                    tool_results = await self._execute_tools(tool_list, ctx)
                    for tr in tool_results:
                        print(f"[CHAT] Tool result ({tr.get('tool_call_id')}): {tr['content'][:200]}")
                    assistant_msg = {"role": "assistant", "content": full_content or ""}
                    assistant_msg["tool_calls"] = [
                        {"id": tc["id"], "type": "function",
                         "function": {"name": tc["name"], "arguments": tc["args"]}}
                        for tc in tool_list
                    ]
                    messages.append(assistant_msg)
                    for tr in tool_results:
                        messages.append(tr)
                    yield f"data: {json.dumps({'type': 'tool_calls', 'calls': tool_list, 'results': [r['content'] for r in tool_results]})}\n\n"
                else:
                    ctx.messages.append({"role": "assistant", "content": full_content})
                    ai_msg = Message(session_id=session_id, role="assistant", content=full_content)
                    self.db.add(ai_msg)
                    break

            await self.db.commit()
            yield "data: {\"type\": \"done\"}\n\n"

        except Exception as e:
            err_msg = f"模型调用失败: {str(e)}"
            yield f"data: {json.dumps({'type': 'error', 'content': err_msg})}\n\n"

    def _build_tools(self, ctx: SessionContext) -> list[ToolDef]:
        tools = [
            ToolDef("generate_outline", "根据项目信息生成方案章节大纲", {
                "type": "object",
                "properties": {
                    "systems": {"type": "array", "items": {"type": "string"}},
                    "budget": {"type": "string"}
                },
                "required": ["systems"]
            }),
            ToolDef("fill_section", "生成方案指定章节内容", {
                "type": "object",
                "properties": {
                    "section_name": {"type": "string"},
                    "context": {"type": "string"}
                },
                "required": ["section_name"]
            }),
        ]

        # Register skill tools (Read / Write) if any active skill requests them
        skill_tool_names: set[str] = set()
        for s in ctx.active_skills_data:
            for t in (s.tools_config or []):
                if isinstance(t, str):
                    skill_tool_names.add(t.lower())

        if "glob" in skill_tool_names:
            tools.append(ToolDef("skill_glob", "列出匹配模式的文件列表（用于查找已有文件）", {
                "type": "object",
                "properties": {
                    "pattern": {"type": "string", "description": "glob 模式，如 *.md 或 2026-06-20#*.md"},
                    "directory": {"type": "string", "description": "搜索目录的绝对路径"}
                },
                "required": ["pattern", "directory"]
            }))
        if "read" in skill_tool_names:
            tools.append(ToolDef("skill_read", "读取文件内容（UTF-8）或列出目录下的文件名", {
                "type": "object",
                "properties": {
                    "file_path": {"type": "string", "description": "文件或目录的绝对路径"}
                },
                "required": ["file_path"]
            }))
        if "write" in skill_tool_names:
            tools.append(ToolDef("skill_write", "创建新文件并写入内容。如果文件已存在则失败（不会覆盖），需换用新文件名", {
                "type": "object",
                "properties": {
                    "file_path": {"type": "string", "description": "文件的绝对路径（必须是新文件，已存在会报错）"},
                    "content": {"type": "string", "description": "要写入的完整内容（UTF-8）"}
                },
                "required": ["file_path", "content"]
            }))

        for mcp_tool in ctx.active_mcp_tools:
            tools.append(ToolDef(**mcp_tool))
        return tools

    def _get_skill_config(self, ctx: SessionContext | None, key: str) -> str | None:
        """Get a config value from the first active skill that has it."""
        if not ctx:
            return None
        for s in ctx.active_skills_data:
            cfg = s.user_config or {}
            if key in cfg:
                return cfg[key]
        return None

    def _resolve_write_path(self, ctx: SessionContext, file_path: str) -> Path:
        """Resolve and validate a WRITE path — must be inside vaultPath."""
        vault = self._get_skill_config(ctx, "vaultPath")
        target = Path(file_path).resolve()
        if not vault:
            raise PermissionError("未配置 vaultPath，写入操作被禁止")
        vault_path = Path(vault).resolve()
        try:
            target.relative_to(vault_path)
        except ValueError:
            raise PermissionError(f"路径 {file_path} 不在允许的仓库路径 {vault_path} 内")
        return target

    async def _execute_tools(self, tool_calls: list[dict], ctx: SessionContext = None) -> list[dict]:
        results = []
        for tc in tool_calls:
            tc_name = tc["name"]
            tc_args_str = tc.get("args", "{}")

            # ── Built-in tools ──
            if tc_name == "generate_outline":
                tc_data = ctx.template_context if ctx else {}
                template_sections = tc_data.get("sections", []) if tc_data else []
                if template_sections:
                    sections_text = "\n".join(f"{i}. {s}" for i, s in enumerate(template_sections, 1))
                    content = (
                        f"已根据模板生成以下方案大纲，共 {len(template_sections)} 章：\n\n"
                        f"{sections_text}\n\n"
                        f"请向用户展示此大纲并逐章确认。确认后，使用 fill_section 工具逐章撰写详细内容。"
                    )
                else:
                    outline = [
                        "项目概述", "需求分析", "技术方案", "系统设计",
                        "实施计划", "预算明细", "效益分析", "风险评估与应对"
                    ]
                    sections_text = "\n".join(f"{i}. {s}" for i, s in enumerate(outline, 1))
                    content = (
                        f"已生成通用方案大纲，共 {len(outline)} 章：\n\n"
                        f"{sections_text}\n\n"
                        f"请向用户展示此大纲并逐章确认。确认后，使用 fill_section 工具逐章撰写详细内容。"
                    )
                results.append({"role": "tool", "tool_call_id": tc.get("id", "0"), "content": content})

            elif tc_name == "fill_section":
                try:
                    args = json.loads(tc_args_str) if isinstance(tc_args_str, str) else (tc_args_str or {})
                except (json.JSONDecodeError, TypeError):
                    args = {}
                section = args.get("section_name", "未指定")
                ctx_info = args.get("context", "")
                template_hint = ""
                tc_data = ctx.template_context if ctx else {}
                if tc_data:
                    template_hint = f"参考模板「{tc_data.get('name', '')}」的结构和变量要求。"
                content = (
                    f"现在请在你的回复中直接撰写「{section}」章节的完整内容。\n\n"
                    f"项目背景：{ctx_info or '由你根据上下文补充'}\n"
                    f"{template_hint}\n"
                    f"要求：专业、详实，不少于500字，使用Markdown格式。"
                    f"直接输出章节正文，不要解释你将要做什么。"
                )
                results.append({"role": "tool", "tool_call_id": tc.get("id", "0"), "content": content})

            # ── Skill tools ──
            elif tc_name == "skill_glob":
                try:
                    args = json.loads(tc_args_str) if isinstance(tc_args_str, str) else (tc_args_str or {})
                except (json.JSONDecodeError, TypeError):
                    args = {}
                directory = args.get("directory", "")
                pattern = args.get("pattern", "*")
                try:
                    target_dir = Path(directory or ".").resolve()
                    if not target_dir.is_dir():
                        target_dir = target_dir.parent
                    matches = sorted(target_dir.glob(pattern))
                    if matches:
                        lines = [f"找到 {len(matches)} 个文件:"]
                        for m in matches:
                            lines.append(f"  {m.name}")
                        content = "\n".join(lines)
                    else:
                        content = f"未找到匹配 '{pattern}' 的文件"
                except PermissionError as e:
                    content = f"权限拒绝: {e}"
                except Exception as e:
                    content = f"列出失败: {e}"
                results.append({"role": "tool", "tool_call_id": tc.get("id", "0"), "content": content})

            elif tc_name == "skill_read":
                try:
                    args = json.loads(tc_args_str) if isinstance(tc_args_str, str) else (tc_args_str or {})
                except (json.JSONDecodeError, TypeError):
                    args = {}
                file_path = args.get("file_path", "")
                try:
                    target = Path(file_path).resolve()
                    if target.is_dir():
                        items = sorted(target.iterdir())
                        if items:
                            lines = [f"目录 {file_path} 下的文件:"]
                            for f in items:
                                tag = "[DIR]" if f.is_dir() else f"[{f.stat().st_size}B]"
                                lines.append(f"  {f.name} {tag}")
                            content = "\n".join(lines)
                        else:
                            content = f"目录为空: {file_path}"
                    elif target.is_file():
                        text = target.read_text(encoding="utf-8")
                        content = text[:8000] + ("\n...(内容过长已截断)" if len(text) > 8000 else "")
                    else:
                        content = f"路径不存在: {file_path}"
                except PermissionError as e:
                    content = f"权限拒绝: {e}"
                except Exception as e:
                    content = f"读取失败: {e}"
                results.append({"role": "tool", "tool_call_id": tc.get("id", "0"), "content": content})

            elif tc_name == "skill_write":
                try:
                    args = json.loads(tc_args_str) if isinstance(tc_args_str, str) else (tc_args_str or {})
                except (json.JSONDecodeError, TypeError):
                    args = {}
                file_path = args.get("file_path", "")
                file_content = args.get("content", "")
                try:
                    target = self._resolve_write_path(ctx, file_path)
                    if target.exists():
                        content = f"文件已存在，不会覆盖: {file_path}。请使用 skill_glob 查看已有文件，然后换用新序号的文件名。"
                    else:
                        target.parent.mkdir(parents=True, exist_ok=True)
                        target.write_text(file_content, encoding="utf-8")
                        content = f"已成功写入: {file_path} ({len(file_content)} 字符)"
                except PermissionError as e:
                    content = f"权限拒绝: {e}"
                except Exception as e:
                    content = f"写入失败: {e}"
                results.append({"role": "tool", "tool_call_id": tc.get("id", "0"), "content": content})

            else:
                results.append({"role": "tool", "tool_call_id": tc.get("id", "0"),
                    "content": f"Tool {tc_name} not implemented yet"})
        return results

    async def get_history(self, session_id: str, user_id: int = 0) -> list[Message]:
        # Verify ownership if user_id provided
        if user_id:
            sess = await self._verify_session_owner(session_id, user_id)
            if not sess:
                return []
        result = await self.db.execute(
            select(Message).where(Message.session_id == session_id).order_by(Message.created_at)
        )
        return list(result.scalars().all())
