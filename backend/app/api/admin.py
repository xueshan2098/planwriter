from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.api.deps import get_current_user
from app.models.user import User

router = APIRouter(prefix="/api/admin", tags=["admin"])


def require_admin(user_id: int, db: AsyncSession):
    """Dependency: only admin can access."""
    async def checker(db: AsyncSession = Depends(get_db), user_id: int = Depends(get_current_user)):
        user = await db.get(User, user_id)
        if not user or user.role != "admin":
            raise HTTPException(403, detail="需要管理员权限")
        return user
    return checker


@router.get("/users")
async def list_users(user_id: int = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    """List all users (admin only)."""
    user = await db.get(User, user_id)
    if not user or user.role != "admin":
        raise HTTPException(403, detail="需要管理员权限")

    result = await db.execute(select(User).order_by(User.created_at.desc()))
    users = result.scalars().all()
    return [
        {
            "id": u.id,
            "username": u.username,
            "display_name": u.display_name,
            "role": u.role,
            "is_approved": u.is_approved,
            "created_at": u.created_at.isoformat() if u.created_at else "",
        }
        for u in users
    ]


@router.post("/users/{user_id}/approve")
async def approve_user(user_id: int, _user_id: int = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    """Approve a pending user (admin only)."""
    admin = await db.get(User, _user_id)
    if not admin or admin.role != "admin":
        raise HTTPException(403, detail="需要管理员权限")

    target = await db.get(User, user_id)
    if not target:
        raise HTTPException(404, detail="用户不存在")

    target.is_approved = True
    await db.commit()
    return {"ok": True, "username": target.username}


@router.delete("/users/{user_id}")
async def delete_user(user_id: int, _user_id: int = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    """Delete a user (admin only). Cannot delete self."""
    admin = await db.get(User, _user_id)
    if not admin or admin.role != "admin":
        raise HTTPException(403, detail="需要管理员权限")

    if user_id == _user_id:
        raise HTTPException(400, detail="不能删除自己")

    target = await db.get(User, user_id)
    if not target:
        raise HTTPException(404, detail="用户不存在")

    # Also delete related data
    from sqlalchemy import delete as sa_delete
    from app.models.session import Session, Message
    from app.models.template import Template
    from app.models.doc_task import DocTask

    # Delete messages for all sessions of this user
    sessions = (await db.execute(select(Session.id).where(Session.user_id == user_id))).scalars().all()
    for sid in sessions:
        await db.execute(sa_delete(Message).where(Message.session_id == sid))
    await db.execute(sa_delete(Session).where(Session.user_id == user_id))
    await db.execute(sa_delete(DocTask).where(DocTask.session_id.in_(
        select(Session.id).where(Session.user_id == user_id)
    )))
    await db.execute(sa_delete(Template).where(Template.created_by == user_id))

    username = target.username
    await db.delete(target)
    await db.commit()
    return {"ok": True, "username": username}
