from pathlib import Path
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.api.deps import get_current_user
from app.models.session import Session, Message
from app.models.template import Template
from app.models.doc_task import DocTask
from app.services.docgen.word import WordGenerator
from app.services.docgen.pptx import PPTXGenerator
from app.services.llm.router import LLMRouter
from app.services.llm.bailian import BaiLianProvider

router = APIRouter(prefix="/api/doc", tags=["doc"])

_llm = LLMRouter()
_llm.register("bailian", BaiLianProvider())


async def load_full_history(session_id: str, db: AsyncSession) -> list[dict]:
    """Load complete message history from database."""
    result = await db.execute(
        select(Message)
        .where(Message.session_id == session_id)
        .order_by(Message.created_at)
    )
    msgs = result.scalars().all()
    return [{"role": m.role, "content": m.content or ""} for m in msgs]


async def llm_generate(prompt: str, context: str, messages: list[dict]) -> str:
    # Use full history for context, truncate individual messages for token budget
    lines = []
    for m in messages:
        if m.get('content'):
            role = '用户' if m['role'] == 'user' else '专家'
            content = m['content'][:500]  # Keep more content per message
            lines.append(f"{role}: {content}")
    full = f"{prompt}\n\n参考对话:\n" + "\n".join(lines[-20:])  # Last 20 for good context
    result = ""
    try:
        async for chunk in _llm.chat("bailian", "qwen-max", [
            {"role": "system", "content": "你是方案编制专家，请写出专业详实的方案内容。"},
            {"role": "user", "content": full}
        ]):
            if chunk.content:
                result += chunk.content
    except Exception as e:
        print(f"[docgen] LLM error: {e}", flush=True)
    return result or f"[{context} - 待生成]"


@router.post("/generate/word")
async def generate_word(session_id: str, template_id: str, project_name: str, version: int = 1,
                        user_id: int = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    # Verify session ownership
    sess = await db.get(Session, session_id)
    if not sess or sess.user_id != user_id:
        raise HTTPException(403, detail="无权访问该会话")

    template = await db.get(Template, template_id)
    if not template:
        raise HTTPException(404, detail="模板不存在")

    # Load full conversation history from DB
    messages = await load_full_history(session_id, db)

    task = DocTask(session_id=session_id, type="word", template_id=template_id, status="running")
    db.add(task)
    await db.commit()

    try:
        gen = WordGenerator()
        filepath = await gen.generate(session_id, template, project_name, version,
                                       llm_generator=llm_generate, messages=messages)
        task.status = "done"
        task.progress = 1.0
        task.result_path = str(filepath)
        task.completed_at = datetime.now()
        await db.commit()
        return {"id": task.id, "status": "done", "result_path": str(filepath)}
    except Exception as e:
        task.status = "failed"
        task.error = str(e)
        await db.commit()
        raise HTTPException(500, detail=str(e))


@router.post("/generate/pptx")
async def generate_pptx(session_id: str, project_name: str, version: int = 1,
                        user_id: int = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    # Verify session ownership
    sess = await db.get(Session, session_id)
    if not sess or sess.user_id != user_id:
        raise HTTPException(403, detail="无权访问该会话")

    # Load full conversation history from DB
    messages = await load_full_history(session_id, db)

    task = DocTask(session_id=session_id, type="pptx", template_id="", status="running")
    db.add(task)
    await db.commit()
    try:
        gen = PPTXGenerator()
        filepath = await gen.generate(session_id, project_name, version,
                                       llm_summarizer=llm_generate, messages=messages)
        task.status = "done"; task.progress = 1.0; task.result_path = str(filepath); task.completed_at = datetime.now()
        await db.commit()
        return {"id": task.id, "status": "done", "result_path": str(filepath)}
    except Exception as e:
        task.status = "failed"; task.error = str(e); await db.commit()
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
