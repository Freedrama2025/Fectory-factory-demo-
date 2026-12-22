from fastapi import APIRouter, Depends, HTTPException, Response, status, Cookie
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
from datetime import datetime, timedelta, timezone

from src.database import get_session
from src.models import User, RefreshToken
from src.schemas import RegisterRequest, LoginRequest, AuthResponse
from src.auth import (
    hash_password, verify_password, 
    create_access_token, create_refresh_token, hash_refresh_token,
    SECRET_KEY, ALGORITHM, ACCESS_TOKEN_EXPIRE_MINUTES, REFRESH_TOKEN_EXPIRE_DAYS
)

router = APIRouter(prefix="/auth", tags=["auth"])

def set_auth_cookies(response: Response, access_token: str, refresh_token: str):
    response.set_cookie(
        key="access_token",
        value=access_token,
        httponly=True,
        secure=False,
        samesite="lax",
        max_age=ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        path="/"
    )
    response.set_cookie(
        key="refresh_token",
        value=refresh_token,
        httponly=True,
        secure=False,
        samesite="lax",
        max_age=REFRESH_TOKEN_EXPIRE_DAYS * 24 * 60 * 60,
        path="/"
    )

def clear_auth_cookies(response: Response):
    response.delete_cookie("access_token", path="/")
    response.delete_cookie("refresh_token", path="/")

@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
async def register(
    request: RegisterRequest,
    response: Response,
    session: AsyncSession = Depends(get_session)
):
    result = await session.execute(select(User).where(User.email == request.email))
    existing = result.scalar_one_or_none()
    if existing:
        raise HTTPException(status_code=409, detail="Email already registered")
    
    user = User(
        email=request.email,
        password_hash=hash_password(request.password)
    )
    session.add(user)
    await session.flush()
    
    raw_refresh = create_refresh_token()
    refresh_token = RefreshToken(
        user_id=user.id,
        token_hash=hash_refresh_token(raw_refresh),
        expires_at=datetime.now(timezone.utc) + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS)
    )
    session.add(refresh_token)
    await session.commit()
    
    access_token = create_access_token(user.id)
    set_auth_cookies(response, access_token, raw_refresh)
    
    return AuthResponse(user_id=user.id, email=user.email)

@router.post("/login", response_model=AuthResponse)
async def login(
    request: LoginRequest,
    response: Response,
    session: AsyncSession = Depends(get_session)
):
    result = await session.execute(select(User).where(User.email == request.email))
    user = result.scalar_one_or_none()
    
    if not user or not verify_password(request.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    
    # Revoke old refresh tokens
    await session.execute(
        update(RefreshToken)
        .where(RefreshToken.user_id == user.id)
        .values(revoked=True)
    )
    
    raw_refresh = create_refresh_token()
    refresh_token = RefreshToken(
        user_id=user.id,
        token_hash=hash_refresh_token(raw_refresh),
        expires_at=datetime.now(timezone.utc) + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS)
    )
    session.add(refresh_token)
    await session.commit()
    
    access_token = create_access_token(user.id)
    set_auth_cookies(response, access_token, raw_refresh)
    
    return AuthResponse(user_id=user.id, email=user.email)

@router.post("/refresh", response_model=AuthResponse)
async def refresh(
    response: Response,
    session: AsyncSession = Depends(get_session),
    refresh_token: str = Cookie(default=None, alias="refresh_token")
):
    if not refresh_token:
        raise HTTPException(status_code=401, detail="Refresh token required")
    
    token_hash = hash_refresh_token(refresh_token)
    
    result = await session.execute(
        select(RefreshToken).where(RefreshToken.token_hash == token_hash)
    )
    rt = result.scalar_one_or_none()
    
    if not rt or rt.revoked or rt.expires_at < datetime.now(timezone.utc):
        raise HTTPException(status_code=401, detail="Invalid or expired refresh token")
    
    # Revoke old token
    rt.revoked = True
    
    # Issue new tokens
    raw_refresh = create_refresh_token()
    new_rt = RefreshToken(
        user_id=rt.user_id,
        token_hash=hash_refresh_token(raw_refresh),
        expires_at=datetime.now(timezone.utc) + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS)
    )
    session.add(new_rt)
    await session.commit()
    
    access_token = create_access_token(rt.user_id)
    set_auth_cookies(response, access_token, raw_refresh)
    
    user_result = await session.execute(select(User).where(User.id == rt.user_id))
    user = user_result.scalar_one()
    
    return AuthResponse(user_id=user.id, email=user.email)

@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(
    response: Response,
    session: AsyncSession = Depends(get_session),
    refresh_token: str = Cookie(default=None, alias="refresh_token")
):
    if refresh_token:
        token_hash = hash_refresh_token(refresh_token)
        result = await session.execute(
            select(RefreshToken).where(RefreshToken.token_hash == token_hash)
        )
        rt = result.scalar_one_or_none()
        if rt:
            rt.revoked = True
            await session.commit()
    
    clear_auth_cookies(response)
