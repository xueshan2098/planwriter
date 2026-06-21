from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.config import settings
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

@router.delete("/{template_id}")
async def delete_template(template_id: str, db: AsyncSession = Depends(get_db)):
    try:
        await TemplateService(db).delete(template_id)
        return {"ok": True}
    except ValueError as e:
        raise HTTPException(404, detail=str(e))

@router.post("/upload", response_model=TemplateRead)
async def upload_template(file: UploadFile = File(...), user_id: int = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    user_dir = settings.UPLOADS_DIR / str(user_id)
    user_dir.mkdir(parents=True, exist_ok=True)
    file_path = user_dir / file.filename
    with open(file_path, "wb") as f:
        f.write(await file.read())
    return await TemplateService(db).upload_docx(str(file_path), file.filename.replace(".docx", ""), user_id)
