from pathlib import Path
from datetime import datetime
import re
from docx import Document
from docx.shared import Pt
from app.core.config import settings
from app.models.template import Template


def extract_sections_from_messages(messages: list[dict]) -> list[tuple[str, str]]:
    """Parse all assistant messages into sections, keeping full conversation content."""
    sections = []
    current_section = None
    section_content = []

    for m in messages:
        if m.get('role') != 'assistant':
            # User message acts as a section break
            if current_section and section_content:
                body = '\n\n'.join(section_content)
                sections.append((current_section, body))
            current_section = None
            section_content = []
            continue

        content = m.get('content', '').strip()
        if not content:
            continue

        # Try to find markdown headings as section titles
        parts = re.split(r'(?=^#{2,3}\s)', content, flags=re.MULTILINE)
        for part in parts:
            part = part.strip()
            if not part:
                continue
            heading_match = re.match(r'^#{2,3}\s+(.+)', part)
            if heading_match:
                # Save previous section
                if current_section and section_content:
                    body = '\n\n'.join(section_content)
                    sections.append((current_section, body))
                current_section = heading_match.group(1).strip()
                body = part[heading_match.end():].strip()
                section_content = [body] if body else []
            else:
                if current_section:
                    section_content.append(part)
                else:
                    # Content before any heading — use user's last input as title
                    current_section = '方案内容'
                    section_content.append(part)

    # Save last section
    if current_section and section_content:
        body = '\n\n'.join(section_content)
        sections.append((current_section, body))

    # If still empty, collect all assistant content as one section
    if not sections:
        all_content = []
        for m in messages:
            if m.get('role') == 'assistant' and m.get('content', '').strip():
                all_content.append(m['content'].strip())
        if all_content:
            sections.append(('方案内容', '\n\n---\n\n'.join(all_content)))

    return sections


class WordGenerator:
    async def generate(self, session_id: str, template: Template, project_name: str,
                       version: int = 1, llm_generator=None, messages: list[dict] | None = None) -> Path:
        doc = Document()
        style = doc.styles['Normal']
        style.font.size = Pt(12)
        style.font.name = '宋体'

        # Use passed messages (full DB history), fallback to session_store
        if messages is None:
            from app.services.chat import session_store
            ctx = session_store.get(session_id)
            messages = ctx.messages if ctx else []

        # --- Strategy 1: Extract AI-generated sections from conversation ---
        sections = extract_sections_from_messages(messages)

        # --- Strategy 2: If no sections found, use template-driven approach ---
        if not sections:
            variables = template.variables or []
            if variables:
                for var in variables:
                    vtype = var.get("type", "ai_gen")
                    vname = var.get("name", "章节")
                    vdesc = var.get("description", "")
                    default = var.get("default_value", "")

                    if vtype == "user_input":
                        content = default or ""
                    elif llm_generator:
                        prompt = f"请撰写「{vname}」章节的详细内容。要求：{vdesc or '专业详实，结合项目背景'}。项目名：{project_name}。不少于300字。"
                        content = await llm_generator(prompt, vname, messages)
                    else:
                        content = default or f"[{vname}]"

                    sections.append((vname, content))

        # --- Strategy 3: Fallback ---
        if not sections:
            conv_short = "\n".join(
                f"{'用户' if m['role'] == 'user' else '专家'}: {m['content'][:300]}"
                for m in messages[-10:] if m.get('content')
            )
            sections = [
                ("项目概述", f"项目名称：{project_name}\n生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M')}"),
                ("对话摘要", conv_short or "暂无对话内容"),
            ]

        # --- Build document ---
        doc.add_heading(project_name, level=0)
        doc.add_paragraph(f"版本 v{version}  |  生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M')}")

        for title, body in sections:
            doc.add_heading(title, level=1)
            for line in body.split('\n'):
                line = line.strip()
                if not line:
                    continue
                # Render markdown bold
                line = re.sub(r'\*\*(.+?)\*\*', r'\1', line)
                # Remove list markers for clean paragraphs
                doc.add_paragraph(line)

        # --- Appendix: conversation summary ---
        conv_short = "\n".join(
            f"{'用户' if m['role'] == 'user' else '专家'}: {m['content'][:200]}"
            for m in messages[-6:] if m.get('content')
        )
        if conv_short:
            doc.add_page_break()
            doc.add_heading("需求对话摘要", level=1)
            doc.add_paragraph(conv_short)

        output_dir = settings.OUTPUTS_DIR / session_id
        output_dir.mkdir(parents=True, exist_ok=True)
        filename = f"{project_name}v{version}.docx"
        filepath = output_dir / filename
        doc.save(str(filepath))
        return filepath
