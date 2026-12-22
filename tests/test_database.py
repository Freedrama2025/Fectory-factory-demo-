import pytest
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text, select
from src.database import get_session, init_db
from src.models import User, RefreshToken
from src.auth import hash_password, verify_password

@pytest.mark.asyncio
async def test_database_initialization():
    await init_db()
    async with get_session() as session:
        assert isinstance(session, AsyncSession)
        result = await session.execute(text("SELECT name FROM sqlite_master WHERE type='table'"))
        tables = {row[0] for row in result}
        assert "users" in tables
        assert "refresh_tokens" in tables

@pytest.mark.asyncio
async def test_user_crud():
    await init_db()
    async with get_session() as session:
        user = User(email="test@example.com", password_hash=hash_password("password123"))
        session.add(user)
        await session.commit()
        await session.refresh(user)
        assert user.id is not None
        assert user.email == "test@example.com"
        assert verify_password("password123", user.password_hash)
        
        result = await session.execute(select(User).where(User.email == "test@example.com"))
        found = result.scalar_one()
        assert found.id == user.id
        
        assert not verify_password("wrong", user.password_hash)
