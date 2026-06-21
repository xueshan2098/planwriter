import re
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

    async def delete(self, template_id: str) -> None:
        tmpl = await self.db.get(Template, template_id)
        if not tmpl:
            raise ValueError("模板不存在")
        await self.db.delete(tmpl)
        await self.db.commit()

    async def upload_docx(self, file_path: str, name: str, user_id: int) -> Template:
        doc = Document(file_path)
        variables = []
        content_parts = []
        for para in doc.paragraphs:
            text = para.text
            content_parts.append({"type": "paragraph", "text": text, "style": para.style.name if para.style else "Normal"})
            for match in re.finditer(r'\{\{(\w+)\}\}', text):
                vname = match.group(1)
                if not any(v["name"] == vname for v in variables):
                    variables.append({"name": vname, "type": "ai_gen", "description": ""})

        tmpl = Template(
            name=name, type="user", category="导入模板", created_by=user_id,
            content={"parts": content_parts}, variables=variables, file_path=file_path,
        )
        self.db.add(tmpl)
        await self.db.commit()
        await self.db.refresh(tmpl)
        return tmpl
