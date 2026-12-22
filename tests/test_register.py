import pytest
from httpx import ASGITransport, AsyncClient
from src.main import app
from src.database import init_db

@pytest.fixture(scope="module", autouse=True)
def setup_db():
    import asyncio
    asyncio.run(init_db())

@pytest.mark.asyncio
async def test_register_success():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        resp = await ac.post("/auth/register", json={
            "email": "newuser@example.com",
            "password": "securePass123"
        })
    assert resp.status_code == 201
    data = resp.json()
    assert data["email"] == "newuser@example.com"
    assert "user_id" in data
    
    assert "access_token" in resp.cookies
    assert "refresh_token" in resp.cookies
    access_cookie = resp.cookies["access_token"]
    refresh_cookie = resp.cookies["refresh_token"]
    assert access_cookie.startswith("eyJ")
    assert len(refresh_cookie) >= 32

@pytest.mark.asyncio
async def test_register_duplicate_email():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        await ac.post("/auth/register", json={
            "email": "dup@example.com",
            "password": "pass1234"
        })
        resp = await ac.post("/auth/register", json={
            "email": "dup@example.com",
            "password": "pass1234"
        })
    assert resp.status_code == 409
    # Should not reveal email existence (anti-enumeration)
    assert "confirmation" in resp.json()["detail"].lower() or "already" in resp.json()["detail"].lower()

@pytest.mark.asyncio
async def test_register_invalid_email():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        resp = await ac.post("/auth/register", json={
            "email": "not-an-email",
            "password": "pass1234"
        })
    assert resp.status_code == 422

@pytest.mark.asyncio
async def test_register_short_password():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        resp = await ac.post("/auth/register", json={
            "email": "test@example.com",
            "password": "short"
        })
    assert resp.status_code == 422
