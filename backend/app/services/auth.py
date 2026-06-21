from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.user import User
from app.core.security import hash_password, verify_password, create_token
from app.schemas.user import UserCreate, UserRead

class AuthService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def register(self, data: UserCreate) -> UserRead:
        result = await self.db.execute(select(User).where(User.username == data.username))
        if result.scalar_one_or_none():
            raise ValueError("用户名已存在")
        # Check if this is the first user — make them admin
        count_result = await self.db.execute(select(User))
        is_first = len(count_result.scalars().all()) == 0
        user = User(
            username=data.username,
            password_hash=hash_password(data.password),
            display_name=data.display_name or data.username,
            role="admin" if is_first else "user",
            is_approved=is_first,  # First user (admin) auto-approved
        )
        self.db.add(user)
        await self.db.commit()
        await self.db.refresh(user)
        return UserRead.model_validate(user)

    async def login(self, username: str, password: str) -> tuple[str, UserRead]:
        result = await self.db.execute(select(User).where(User.username == username))
        user = result.scalar_one_or_none()
        if not user or not verify_password(password, user.password_hash):
            raise ValueError("用户名或密码错误")
        if not user.is_approved:
            raise ValueError("账户尚未通过管理员审批，请等待审批后再登录")
        return create_token(user.id), UserRead.model_validate(user)

    async def get_user(self, user_id: int) -> UserRead | None:
        result = await self.db.execute(select(User).where(User.id == user_id))
        user = result.scalar_one_or_none()
        return UserRead.model_validate(user) if user else None
