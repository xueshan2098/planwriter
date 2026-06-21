from fastapi import APIRouter
from app.api.admin import router as admin_router
from app.api.auth import router as auth_router
from app.api.chat import router as chat_router
from app.api.mcp import router as mcp_router
from app.api.skill import router as skill_router
from app.api.settings import router as settings_router
from app.api.template import router as template_router
from app.api.doc import router as doc_router

api_router = APIRouter()
api_router.include_router(admin_router)
api_router.include_router(auth_router)
api_router.include_router(chat_router)
api_router.include_router(mcp_router)
api_router.include_router(skill_router)
api_router.include_router(settings_router)
api_router.include_router(template_router)
api_router.include_router(doc_router)
