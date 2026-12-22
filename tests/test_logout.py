import pytest
from httpx import ASGITransport, AsyncClient
from src.main import app
from src.auth import hash_password, create_refresh_token, hash_refresh_token
from src.database import engine
from src.models import User, RefreshToken
from datetime import datetime, timedelta, timezone
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

@pytest.mark.asyncio
async def test_logout_success():
    async with engine.begin() as conn:
        from src.database import Base
        await conn.run_sync(Base.metadata.create_all)
    
    async with AsyncSession(bind=engine) as session:
        user = User(email="logout@example.com", password_hash=hash_password("pass"))
        session.add(user)
        await session.flush()
        
        raw_refresh = create_refresh_token()
        rt = RefreshToken(
            user_id=user.id,
            token_hash=hash_refresh_token(raw_refresh),
            expires_at=datetime.now(timezone.utc) + timedelta(days=7)
        )
        session.add(rt)
        await session.commit()
        refresh_cookie = raw_refresh
    
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        ac.cookies.set("refresh_token", refresh_cookie)
        resp = await ac.post("/auth/logout")
    
    assert resp.status_code == 204
    assert "access_token" not in resp.cookies or resp.cookies.get("access_token") == ""
    assert "refresh_token" not in resp.cookies or resp.cookies.get("refresh_token") == ""
    
    async with AsyncSession(bind=engine) as session:
        result = await session.execute(
            select(RefreshToken).where(RefreshToken.token_hash == hash_refresh_token(refresh_cookie))
        )
        old_rt = result.scalar_one()
        assert old_rt.revoked is True

@pytest.mark.asyncio
async def test_logout_no_token():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        resp = await ac.post("/auth/logout")
    assert resp.status_code == 204

@pytest.mark.asyncio
async def test_logout_invalid_token():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        ac.cookies.set("refresh_token", "invalid")
        resp = await ac.post("/auth/logout")
    assert resp.status_code == 204
