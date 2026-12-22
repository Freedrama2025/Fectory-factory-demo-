import pytest
from httpx import ASGITransport, AsyncClient
from src.main import app
from src.auth import hash_password
from src.database import engine
from src.models import User

@pytest.mark.asyncio
async def test_login_success():
    async with engine.begin() as conn:
        await conn.run_sync(__import__('src.database', fromlist=['Base']).Base.metadata.create_all)
    
    from sqlalchemy.ext.asyncio import AsyncSession
    async with AsyncSession(bind=engine) as session:
        user = User(email="login@example.com", password_hash=hash_password("password123"))
        session.add(user)
        await session.commit()
    
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        resp = await ac.post("/auth/login", json={
            "email": "login@example.com",
            "password": "password123"
        })
    assert resp.status_code == 200
    data = resp.json()
    assert data["email"] == "login@example.com"
    assert "user_id" in data
    assert "access_token" in resp.cookies
    assert "refresh_token" in resp.cookies

@pytest.mark.asyncio
async def test_login_wrong_password():
    async with engine.begin() as conn:
        from sqlalchemy import text
        await conn.execute(text("DELETE FROM users WHERE email='wrongpass@example.com'"))
    
    from sqlalchemy.ext.asyncio import AsyncSession
    async with AsyncSession(bind=engine) as session:
        user = User(email="wrongpass@example.com", password_hash=hash_password("correct"))
        session.add(user)
        await session.commit()
    
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        resp = await ac.post("/auth/login", json={
            "email": "wrongpass@example.com",
            "password": "wrong"
        })
    assert resp.status_code == 401
    assert "invalid" in resp.json()["detail"].lower()

@pytest.mark.asyncio
async def test_login_nonexistent_user():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        resp = await ac.post("/auth/login", json={
            "email": "nonexistent@example.com",
            "password": "password123"
        })
    assert resp.status_code == 401

@pytest.mark.asyncio
async def test_login_invalid_email():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        resp = await ac.post("/auth/login", json={
            "email": "invalid",
            "password": "password123"
        })
    assert resp.status_code == 422
