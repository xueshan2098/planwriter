from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.services.auth import AuthService
from app.schemas.user import UserCreate
from app.schemas.auth import LoginRequest, TokenResponse
from app.api.deps import get_current_user

router = APIRouter(prefix="/api/auth", tags=["auth"])

@router.post("/register", response_model=TokenResponse)
async def register(data: UserCreate, db: AsyncSession = Depends(get_db)):
    svc = AuthService(db)
    try:
        user = await svc.register(data)
        token, _ = await svc.login(data.username, data.password)
        return TokenResponse(access_token=token, user_id=user.id, display_name=user.display_name)
    except ValueError as e:
        raise HTTPException(400, detail=str(e))

@router.post("/login", response_model=TokenResponse)
async def login(data: LoginRequest, db: AsyncSession = Depends(get_db)):
    svc = AuthService(db)
    try:
        token, user = await svc.login(data.username, data.password)
        return TokenResponse(access_token=token, user_id=user.id, display_name=user.display_name)
    except ValueError as e:
        raise HTTPException(401, detail=str(e))

@router.get("/me")
async def me(user_id: int = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    svc = AuthService(db)
    user = await svc.get_user(user_id)
    return user
