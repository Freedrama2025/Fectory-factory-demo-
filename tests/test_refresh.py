import pytest
from httpx import ASGITransport, AsyncClient
from src.main import app
from src.auth import hash_password, create_refresh_token, hash_refresh_token
from src.database import engine, Base
from src.models import User, RefreshToken
from datetime import datetime, timedelta, timezone
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

@pytest.mark.asyncio
async def test_refresh_success():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)

    # Register user via API
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        resp = await ac.post("/auth/register", json={
            "email": "refresh@example.com",
            "password": "securePass123"
        })
    assert resp.status_code == 201
    refresh_cookie = resp.cookies["refresh_token"]

    # Call refresh
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        ac.cookies.set("refresh_token", refresh_cookie)
        resp = await ac.post("/auth/refresh")

    assert resp.status_code == 200
    data = resp.json()
    assert data["email"] == "refresh@example.com"
    assert "access_token" in resp.cookies
    assert "refresh_token" in resp.cookies

    # Verify old token revoked
    async with AsyncSession(bind=engine) as session:
        result = await session.execute(
            select(RefreshToken).where(RefreshToken.token_hash == hash_refresh_token(refresh_cookie))
        )
        old_rt = result.scalar_one()
        assert old_rt.revoked is True

@pytest.mark.asyncio
async def test_refresh_invalid_token():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        ac.cookies.set("refresh_token", "invalid-token")
        resp = await ac.post("/auth/refresh")
    assert resp.status_code == 401

@pytest.mark.asyncio
async def test_refresh_revoked_token():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    
    async with AsyncSession(bind=engine) as session:
        user = User(email="revoked@example.com", password_hash=hash_password("pass"))
        session.add(user)
        await session.flush()
        
        raw_refresh = create_refresh_token()
        rt = RefreshToken(
            user_id=user.id,
            token_hash=hash_refresh_token(raw_refresh),
            expires_at=datetime.now(timezone.utc) + timedelta(days=7),
            revoked=True
        )
        session.add(rt)
        await session.commit()
        refresh_cookie = raw_refresh
    
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        ac.cookies.set("refresh_token", refresh_cookie)
        resp = await ac.post("/auth/refresh")
    assert resp.status_code == 401

@pytest.mark.asyncio
async def test_refresh_expired_token():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    
    async with AsyncSession(bind=engine) as session:
        user = User(email="expired@example.com", password_hash=hash_password("pass"))
        session.add(user)
        await session.flush()
        
        raw_refresh = create_refresh_token()
        rt = RefreshToken(
            user_id=user.id,
            token_hash=hash_refresh_token(raw_refresh),
            expires_at=datetime.now(timezone.utc) - timedelta(days=1)
        )
        session.add(rt)
        await session.commit()
        refresh_cookie = raw_refresh
    
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        ac.cookies.set("refresh_token", refresh_cookie)
        resp = await ac.post("/auth/refresh")
    assert resp.status_code == 401
