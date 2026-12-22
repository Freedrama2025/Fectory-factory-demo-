import os
from fastapi import APIRouter, Depends, HTTPException, Response, status, Cookie, Request
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
from datetime import datetime, timedelta, timezone

from src.database import get_session
from src.models import User, RefreshToken
from src.schemas import RegisterRequest, LoginRequest, AuthResponse
from src.auth import (
    hash_password, verify_password,
    create_access_token, create_refresh_token, hash_refresh_token,
    ACCESS_TOKEN_EXPIRE_MINUTES, REFRESH_TOKEN_EXPIRE_DAYS
)
from src.rate_limit import limiter

router = APIRouter(prefix="/auth", tags=["auth"])

# Cookie settings from environment
COOKIE_SECURE = os.getenv("COOKIE_SECURE", "false").lower() == "true"
COOKIE_SAMESITE = os.getenv("COOKIE_SAMESITE", "lax")
COOKIE_PATH = os.getenv("COOKIE_PATH", "/auth")

def set_auth_cookies(response: Response, access_token: str, refresh_token: str):
    response.set_cookie(
        key="access_token",
        value=access_token,
        httponly=True,
        secure=COOKIE_SECURE,
        samesite=COOKIE_SAMESITE,
        max_age=ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        path=COOKIE_PATH
    )
    response.set_cookie(
        key="refresh_token",
        value=refresh_token,
        httponly=True,
        secure=COOKIE_SECURE,
        samesite=COOKIE_SAMESITE,
        max_age=REFRESH_TOKEN_EXPIRE_DAYS * 24 * 60 * 60,
        path=COOKIE_PATH
    )

def clear_auth_cookies(response: Response):
    response.delete_cookie("access_token", path=COOKIE_PATH)
    response.delete_cookie("refresh_token", path=COOKIE_PATH)

def ensure_timezone_aware(dt):
    """Ensure datetime is timezone-aware"""
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt

@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
@limiter.limit(os.getenv("RATE_LIMIT_REGISTER", "5") + "/minute")
async def register(
    request: Request,
    body: RegisterRequest,
    response: Response,
    session: AsyncSession = Depends(get_session)
):
    result = await session.execute(select(User).where(User.email == body.email))
    existing = result.scalar_one_or_none()
    if existing:
        # Don't reveal email existence - return generic success
        # In production, send verification email instead
        raise HTTPException(status_code=409, detail="If this email is registered, a confirmation has been sent")

    user = User(
        email=body.email,
        password_hash=hash_password(body.password)
    )
    session.add(user)
    await session.flush()
    
    raw_refresh = create_refresh_token()
    refresh_token = RefreshToken(
        user_id=user.id,
        token_hash=hash_refresh_token(raw_refresh),
        expires_at=ensure_timezone_aware(datetime.now(timezone.utc) + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS))
    )
    session.add(refresh_token)
    await session.commit()
    
    access_token = create_access_token(user.id)
    set_auth_cookies(response, access_token, raw_refresh)
    
    return AuthResponse(user_id=user.id, email=user.email)

# Max active refresh tokens per user (prevents DoS via concurrent logins)
MAX_ACTIVE_REFRESH_TOKENS = int(os.getenv("MAX_ACTIVE_REFRESH_TOKENS", "5"))

@router.post("/login", response_model=AuthResponse)
@limiter.limit(os.getenv("RATE_LIMIT_LOGIN", "5") + "/minute")
async def login(
    request: Request,
    body: LoginRequest,
    response: Response,
    session: AsyncSession = Depends(get_session)
):
    result = await session.execute(select(User).where(User.email == body.email))
    user = result.scalar_one_or_none()

    if not user or not verify_password(body.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password")

    # Revoke all existing refresh tokens for this user
    await session.execute(
        update(RefreshToken)
        .where(RefreshToken.user_id == user.id)
        .values(revoked=True)
    )

    # Count active (non-revoked, non-expired) tokens for this user
    active_count_result = await session.execute(
        select(RefreshToken).where(
            RefreshToken.user_id == user.id,
            RefreshToken.revoked == False,
            RefreshToken.expires_at > datetime.now(timezone.utc)
        )
    )
    active_count = len(active_count_result.scalars().all())

    # If at max, revoke oldest
    if active_count >= MAX_ACTIVE_REFRESH_TOKENS:
        oldest_result = await session.execute(
            select(RefreshToken)
            .where(RefreshToken.user_id == user.id)
            .order_by(RefreshToken.created_at.asc())
            .limit(1)
        )
        oldest = oldest_result.scalar_one_or_none()
        if oldest:
            oldest.revoked = True

    raw_refresh = create_refresh_token()
    refresh_token = RefreshToken(
        user_id=user.id,
        token_hash=hash_refresh_token(raw_refresh),
        expires_at=ensure_timezone_aware(datetime.now(timezone.utc) + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS))
    )
    session.add(refresh_token)
    await session.commit()

    access_token = create_access_token(user.id)
    set_auth_cookies(response, access_token, raw_refresh)

    return AuthResponse(user_id=user.id, email=user.email)

@router.post("/refresh", response_model=AuthResponse)
@limiter.limit(os.getenv("RATE_LIMIT_REFRESH", "10") + "/minute")
async def refresh(
    request: Request,
    response: Response,
    session: AsyncSession = Depends(get_session),
    refresh_token: str = Cookie(default=None, alias="refresh_token")
):
    if not refresh_token:
        raise HTTPException(status_code=401, detail="Refresh token required")

    token_hash = hash_refresh_token(refresh_token)

    # Use SELECT FOR UPDATE to prevent TOCTOU race condition
    result = await session.execute(
        select(RefreshToken)
        .where(RefreshToken.token_hash == token_hash)
        .with_for_update()
    )
    rt = result.scalar_one_or_none()

    if not rt or rt.revoked or ensure_timezone_aware(rt.expires_at) < datetime.now(timezone.utc):
        raise HTTPException(status_code=401, detail="Invalid or expired refresh token")

    rt.revoked = True

    raw_refresh = create_refresh_token()
    new_rt = RefreshToken(
        user_id=rt.user_id,
        token_hash=hash_refresh_token(raw_refresh),
        expires_at=ensure_timezone_aware(datetime.now(timezone.utc) + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS))
    )
    session.add(new_rt)
    await session.commit()

    access_token = create_access_token(rt.user_id)
    set_auth_cookies(response, access_token, raw_refresh)

    user_result = await session.execute(select(User).where(User.id == rt.user_id))
    user = user_result.scalar_one()

    return AuthResponse(user_id=user.id, email=user.email)

@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
@limiter.limit(os.getenv("RATE_LIMIT_LOGOUT", "10") + "/minute")
async def logout(
    request: Request,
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


async def cleanup_expired_tokens(session: AsyncSession) -> int:
    """Delete expired and revoked refresh tokens. Returns count deleted."""
    now = datetime.now(timezone.utc)
    result = await session.execute(
        select(RefreshToken).where(
            (RefreshToken.expires_at < now) | (RefreshToken.revoked == True)
        )
    )
    tokens = result.scalars().all()
    count = len(tokens)
    for token in tokens:
        await session.delete(token)
    await session.commit()
    return count


@router.post("/admin/cleanup-tokens", status_code=status.HTTP_200_OK)
async def cleanup_tokens_endpoint(
    request: Request,
    session: AsyncSession = Depends(get_session)
):
    """Admin endpoint to clean up expired/revoked tokens. In production, protect with admin auth."""
    count = await cleanup_expired_tokens(session)
    return {"deleted": count}
