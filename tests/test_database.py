import pytest
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text, select
from src.database import engine, Base
from src.models import User
from src.auth import hash_password, verify_password

@pytest.mark.asyncio
async def test_database_initialization():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    async with engine.connect() as conn:
        result = await conn.execute(text("SELECT name FROM sqlite_master WHERE type='table'"))
        tables = {row[0] for row in result}
        assert "users" in tables
        assert "refresh_tokens" in tables

@pytest.mark.asyncio
async def test_user_crud():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    async with engine.connect() as conn:
        session_factory = AsyncSession
        async with AsyncSession(bind=conn) as session:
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
