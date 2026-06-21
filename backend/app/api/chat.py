from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.api.deps import get_current_user
from app.services.chat import ChatService
from app.services.llm.router import LLMRouter
from app.services.llm.bailian import BaiLianProvider
from app.schemas.chat import SessionCreate, SessionUpdate, SessionRead, ChatRequest, MessageRead

router = APIRouter(prefix="/api/chat", tags=["chat"])

llm_router = LLMRouter()
llm_router.register("bailian", BaiLianProvider())

@router.post("/sessions", response_model=SessionRead)
async def create_session(data: SessionCreate, user_id: int = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    svc = ChatService(db, llm_router)
    return await svc.create_session(user_id, data.title)

@router.get("/sessions", response_model=list[SessionRead])
async def list_sessions(user_id: int = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    svc = ChatService(db, llm_router)
    return await svc.list_sessions(user_id)

@router.delete("/sessions/{session_id}")
async def delete_session(session_id: str, user_id: int = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    svc = ChatService(db, llm_router)
    ok = await svc.delete_session(session_id, user_id)
    if not ok:
        raise HTTPException(404, detail="会话不存在")
    return {"ok": True}

@router.patch("/sessions/{session_id}", response_model=SessionRead)
async def update_session(session_id: str, data: SessionUpdate, user_id: int = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    svc = ChatService(db, llm_router)
    sess = await svc.update_session(session_id, user_id, data)
    if not sess:
        raise HTTPException(404, detail="会话不存在")
    return sess

@router.post("/sessions/{session_id}/send")
async def send_message(session_id: str, data: ChatRequest, user_id: int = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    svc = ChatService(db, llm_router)
    return StreamingResponse(
        svc.send_message(session_id, data.content, user_id),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "Connection": "keep-alive", "X-Accel-Buffering": "no"},
    )

@router.get("/sessions/{session_id}/history", response_model=list[MessageRead])
async def get_history(session_id: str, user_id: int = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    svc = ChatService(db, llm_router)
    return await svc.get_history(session_id, user_id)
