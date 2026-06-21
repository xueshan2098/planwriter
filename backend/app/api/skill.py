from fastapi import APIRouter, Depends, HTTPException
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
