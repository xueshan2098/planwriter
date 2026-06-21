from pathlib import Path
import re
from pptx import Presentation
from pptx.util import Inches, Pt
from app.core.config import settings

# Max characters per slide (fits ~10-12 lines at Pt 16 on widescreen)
CHARS_PER_SLIDE = 500


def extract_sections_for_pptx(messages: list[dict]) -> list[tuple[str, str]]:
    """Extract all conversation content as sections for PPTX slides."""
    sections = []
    current_section = None
    section_content = []

    for m in messages:
        if m.get('role') != 'assistant':
            if current_section and section_content:
                body = '\n\n'.join(section_content)
                sections.append((current_section, body))
            current_section = None
            section_content = []
            continue

        content = m.get('content', '').strip()
        if not content:
            continue

        parts = re.split(r'(?=^#{2,3}\s)', content, flags=re.MULTILINE)
        for part in parts:
            part = part.strip()
            if not part:
                continue
            heading_match = re.match(r'^#{2,3}\s+(.+)', part)
            if heading_match:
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
                    current_section = '方案概述'
                    section_content.append(part)

    if current_section and section_content:
        body = '\n\n'.join(section_content)
        sections.append((current_section, body))

    if not sections:
        all_content = []
        for m in messages:
            if m.get('role') == 'assistant' and m.get('content', '').strip():
                all_content.append(m['content'].strip())
        if all_content:
            sections.append(('方案概述', '\n\n---\n\n'.join(all_content)))

    return sections


def _split_body_into_chunks(body: str, max_chars: int) -> list[str]:
    """Split long body text into slide-sized chunks at natural break points."""
    if len(body) <= max_chars:
        return [body]

    chunks = []
    remaining = body
    while len(remaining) > max_chars:
        # Try to break at paragraph, then sentence, then word boundary
        cut = remaining.rfind('\n\n', 0, max_chars)
        if cut < max_chars // 2:
            cut = remaining.rfind('\n', 0, max_chars)
        if cut < max_chars // 2:
            cut = remaining.rfind('。', 0, max_chars)
        if cut < max_chars // 2:
            cut = remaining.rfind('. ', 0, max_chars)
        if cut < max_chars // 2:
            cut = remaining.rfind(' ', 0, max_chars)
        if cut < max_chars // 2:
            cut = max_chars

        chunks.append(remaining[:cut + 1].strip())
        remaining = remaining[cut + 1:].strip()

    if remaining:
        chunks.append(remaining)

    return chunks


def _add_content_slide(prs: Presentation, title: str, body: str):
    """Add a single content slide with title and body."""
    slide = prs.slides.add_slide(prs.slide_layouts[1])
    if slide.shapes.title:
        slide.shapes.title.text = title
    if len(slide.placeholders) > 1:
        clean = re.sub(r'\*\*|__', '', body)
        slide.placeholders[1].text = clean
        for paragraph in slide.placeholders[1].text_frame.paragraphs:
            paragraph.font.size = Pt(16)


class PPTXGenerator:
    async def generate(self, session_id: str, project_name: str, version: int = 1,
                       word_content: str = "", llm_summarizer=None, messages: list[dict] | None = None) -> Path:
        prs = Presentation()
        prs.slide_width = Inches(13.333)
        prs.slide_height = Inches(7.5)

        if messages is None:
            from app.services.chat import session_store
            ctx = session_store.get(session_id)
            messages = ctx.messages if ctx else []

        # --- Extract sections from conversation ---
        sections = extract_sections_for_pptx(messages)

        # --- Title slide ---
        slide = prs.slides.add_slide(prs.slide_layouts[0])
        if slide.shapes.title:
            slide.shapes.title.text = project_name
        if len(slide.placeholders) > 1:
            slide.placeholders[1].text = f"版本 v{version}  |  PlanWriter 方案编制专家"

        # --- Section slides (multi-slide per chapter) ---
        if sections:
            for title, body in sections:
                chunks = _split_body_into_chunks(body, CHARS_PER_SLIDE)
                for i, chunk in enumerate(chunks):
                    slide_title = title if i == 0 else f"{title}（续{i + 1}）"
                    _add_content_slide(prs, slide_title, chunk)
        else:
            # --- Fallback: generic slides ---
            fallback_sections = [
                ("项目概述", f"项目名称：{project_name}"),
                ("需求分析", "基于对话内容提取的核心需求..."),
                ("技术方案", "推荐采用成熟稳定的技术架构..."),
                ("实施计划", "分阶段实施，确保按期交付..."),
                ("预算与效益", "合理控制成本，确保投资回报..."),
                ("风险评估", "识别潜在风险，制定应对措施..."),
            ]
            for section_title, fallback in fallback_sections:
                content = fallback
                if llm_summarizer:
                    try:
                        summary = await llm_summarizer(
                            f"请用3-5个要点总结项目内容，每个要点一句话。项目名：{project_name}",
                            section_title, messages,
                        )
                        content = summary
                    except Exception:
                        pass
                _add_content_slide(prs, section_title, content)

        output_dir = settings.OUTPUTS_DIR / session_id
        output_dir.mkdir(parents=True, exist_ok=True)
        filename = f"{project_name}v{version}.pptx"
        filepath = output_dir / filename
        prs.save(str(filepath))
        return filepath
