# Auth Feature Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Implement complete JWT authentication feature (register, login, refresh, logout) with SQLite refresh token rotation, following TDD cycle for each endpoint.

**Architecture:** FastAPI app with SQLAlchemy (async) + SQLite, Pydantic schemas, bcrypt hashing, python-jose for JWT. Each endpoint implemented via strict TDD: failing test → minimal implementation → pass → commit.

**Tech Stack:** Python 3.13, FastAPI, SQLAlchemy 2.0 (async), SQLite (aiosqlite), pytest, pytest-asyncio, python-jose, passlib[bcrypt], httpx.

**Spec:** `docs/superpowers/specs/2026-12-22-auth-feature-design.md`

## Global Constraints

- All code must pass hooks: ruff format/check, pytest, quality-gate
- TDD mandatory: failing test before any implementation
- Each task ends with independently testable deliverable
- Conventional commits per task
- Coverage >90% on new auth code

## Review Focus

1. **TDD violations** — Implementation before failing test; each endpoint must have test written first
2. **Token security** — Access tokens in localStorage, refresh tokens not rotated, weak crypto
3. **SQL injection** — Raw SQL instead of ORM; all queries must use SQLAlchemy
4. **Cookie misconfiguration** — Missing HttpOnly, Secure, SameSite flags
5. **Error handling gaps** — 500s on validation errors, missing 401/404/409 responses

---

### Task 1: Database Layer & Models

**Files:**
- Create: `src/database.py`
- Create: `src/models.py`
- Create: `tests/test_database.py`

**Interfaces:**
- Consumes: Design doc data models
- Produces: Async SQLAlchemy engine, session factory, User/RefreshToken models, migration helper

- [ ] **Step 1: Write failing test for database setup**

```python
# tests/test_database.py
import pytest
from sqlalchemy.ext.asyncio import AsyncSession
from src.database import get_session, init_db
from src.models import User, RefreshToken

@pytest.mark.asyncio
async def test_database_initialization():
    await init_db()
    async with get_session() as session:
        assert isinstance(session, AsyncSession)
        # Verify tables exist by querying
        from sqlalchemy import text
        result = await session.execute(text("SELECT name FROM sqlite_master WHERE type='table'"))
        tables = {row[0] for row in result}
        assert "users" in tables
        assert "refresh_tokens" in tables
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=. pytest tests/test_database.py::test_database_initialization -v`
Expected: FAIL (module/database not exist)

- [ ] **Step 3: Implement database.py**

Create `src/database.py`:
```python
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase
import os

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///./auth.db")

engine = create_async_engine(DATABASE_URL, echo=False)
async_session_maker = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

class Base(DeclarativeBase):
    pass

async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

async def get_session() -> AsyncSession:
    async with async_session_maker() as session:
        yield session
```

- [ ] **Step 4: Implement models.py**

Create `src/models.py`:
```python
from sqlalchemy import Column, Integer, String, DateTime, Boolean, ForeignKey, Index
from sqlalchemy.orm import relationship
from datetime import datetime
from src.database import Base

class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    
    refresh_tokens = relationship("RefreshToken", back_populates="user")

class RefreshToken(Base):
    __tablename__ = "refresh_tokens"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    token_hash = Column(String(64), unique=True, nullable=False, index=True)  # SHA256 hex
    expires_at = Column(DateTime, nullable=False)
    revoked = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    
    user = relationship("User", back_populates="refresh_tokens")
    
    __table_args__ = (
        Index("ix_refresh_tokens_user_expires", "user_id", "expires_at"),
    )
```

- [ ] **Step 5: Run test to verify it passes**

Run: `PYTHONPATH=. pytest tests/test_database.py::test_database_initialization -v`
Expected: PASS

- [ ] **Step 6: Add test for User model CRUD**

```python
# tests/test_database.py (append)
@pytest.mark.asyncio
async def test_user_crud():
    await init_db()
    from src.auth import hash_password, verify_password
    async with get_session() as session:
        # Create
        user = User(email="test@example.com", password_hash=hash_password("password123"))
        session.add(user)
        await session.commit()
        await session.refresh(user)
        assert user.id is not None
        assert user.email == "test@example.com"
        assert verify_password("password123", user.password_hash)
        
        # Read
        from sqlalchemy import select
        result = await session.execute(select(User).where(User.email == "test@example.com"))
        found = result.scalar_one()
        assert found.id == user.id
        
        # Verify wrong password fails
        assert not verify_password("wrong", user.password_hash)
```

- [ ] **Step 7: Run test to verify it passes**

Run: `PYTHONPATH=. pytest tests/test_database.py::test_user_crud -v`
Expected: PASS (will fail until auth.py implemented — that's Task 2)

- [ ] **Step 8: Commit**

```bash
git add src/database.py src/models.py tests/test_database.py
git commit -m "feat: database layer with User and RefreshToken models"
```

---

### Task 2: Password Hashing & JWT Utilities

**Files:**
- Create: `src/auth.py`
- Create: `tests/test_auth_utils.py`

**Interfaces:**
- Consumes: User model from Task 1
- Produces: `hash_password`, `verify_password`, `create_access_token`, `decode_access_token`, `create_refresh_token`, `hash_refresh_token`

- [ ] **Step 1: Write failing test for password hashing**

```python
# tests/test_auth_utils.py
import pytest
from src.auth import hash_password, verify_password

def test_password_hashing():
    password = "securePass123!@#"
    hash1 = hash_password(password)
    hash2 = hash_password(password)
    
    # Different hashes each time (bcrypt salt)
    assert hash1 != hash2
    assert hash1.startswith("$2b$")  # bcrypt identifier
    
    # Verification works
    assert verify_password(password, hash1)
    assert verify_password(password, hash2)
    
    # Wrong password fails
    assert not verify_password("wrong", hash1)
    assert not verify_password("", hash1)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=. pytest tests/test_auth_utils.py::test_password_hashing -v`
Expected: FAIL (auth module not exist)

- [ ] **Step 3: Implement auth.py — password functions**

Create `src/auth.py`:
```python
import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from typing import Optional
from passlib.context import CryptContext
from jose import jwt, JWTError
from src.config import settings

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def hash_password(password: str) -> str:
    return pwd_context.hash(password)

def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)

def create_access_token(user_id: int, expires_delta: Optional[timedelta] = None) -> str:
    if expires_delta is None:
        expires_delta = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    expire = datetime.now(timezone.utc) + expires_delta
    to_encode = {"sub": str(user_id), "type": "access", "exp": expire}
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)

def decode_access_token(token: str) -> Optional[int]:
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        if payload.get("type") != "access":
            return None
        return int(payload.get("sub"))
    except JWTError:
        return None

def create_refresh_token() -> str:
    return secrets.token_urlsafe(32)

def hash_refresh_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()
```

- [ ] **Step 4: Create config.py for settings**

Create `src/config.py`:
```python
from pydantic_settings import BaseSettings
from functools import lru_cache

class Settings(BaseSettings):
    SECRET_KEY: str = "demo-secret-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    
    class Config:
        env_file = ".env"

@lru_cache
def get_settings() -> Settings:
    return Settings()

settings = get_settings()
```

- [ ] **Step 5: Add config to requirements and run password test**

Add `pydantic-settings==2.5.0` to requirements.txt

Run: `PYTHONPATH=. pytest tests/test_auth_utils.py::test_password_hashing -v`
Expected: PASS

- [ ] **Step 6: Write failing test for JWT tokens**

```python
# tests/test_auth_utils.py (append)
import time
from src.auth import create_access_token, decode_access_token, create_refresh_token, hash_refresh_token

def test_access_token_lifecycle():
    user_id = 42
    token = create_access_token(user_id)
    assert isinstance(token, str)
    assert len(token) > 100  # JWT is long
    
    # Decode works
    decoded = decode_access_token(token)
    assert decoded == user_id
    
    # Wrong type returns None
    from jose import jwt
    wrong_type = jwt.encode({"sub": "42", "type": "refresh"}, "secret", algorithm="HS256")
    assert decode_access_token(wrong_type) is None
    
    # Tampered token returns None
    assert decode_access_token(token[:-5] + "xxxxx") is None

def test_refresh_token():
    token = create_refresh_token()
    assert len(token) >= 32
    hashed = hash_refresh_token(token)
    assert len(hashed) == 64  # SHA256 hex
    # Deterministic
    assert hash_refresh_token(token) == hashed
    # Different token = different hash
    assert hash_refresh_token(token + "x") != hashed
```

- [ ] **Step 7: Run JWT tests**

Run: `PYTHONPATH=. pytest tests/test_auth_utils.py -v`
Expected: PASS

- [ ] **Step 8: Commit**

```bash
git add src/auth.py src/config.py tests/test_auth_utils.py requirements.txt
git commit -m "feat: password hashing and JWT token utilities"
```

---

### Task 3: Schemas (Pydantic Models)

**Files:**
- Create: `src/schemas.py`
- Create: `tests/test_schemas.py`

**Interfaces:**
- Consumes: None (independent)
- Produces: Request/response models for all auth endpoints

- [ ] **Step 1: Write failing test for schemas**

```python
# tests/test_schemas.py
from src.schemas import RegisterRequest, LoginRequest, AuthResponse, TokenRefreshResponse

def test_register_schema():
    req = RegisterRequest(email="user@example.com", password="pass123")
    assert req.email == "user@example.com"
    assert req.password == "pass123"
    
    # Email validation
    from pydantic import ValidationError
    try:
        RegisterRequest(email="invalid", password="pass")
        assert False, "Should have raised"
    except ValidationError:
        pass

def test_login_schema():
    req = LoginRequest(email="user@example.com", password="pass123")
    assert req.email == "user@example.com"

def test_auth_response():
    resp = AuthResponse(user_id=1, email="user@example.com")
    assert resp.user_id == 1
    assert resp.email == "user@example.com"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=. pytest tests/test_schemas.py -v`
Expected: FAIL (schemas not exist)

- [ ] **Step 3: Implement schemas.py**

Create `src/schemas.py`:
```python
from pydantic import BaseModel, EmailStr, Field

class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)

class LoginRequest(BaseModel):
    email: EmailStr
    password: str

class AuthResponse(BaseModel):
    user_id: int
    email: EmailStr

class TokenRefreshResponse(BaseModel):
    user_id: int
    email: EmailStr

class UserResponse(BaseModel):
    id: int
    email: EmailStr
    
    class Config:
        from_attributes = True
```

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=. pytest tests/test_schemas.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/schemas.py tests/test_schemas.py
git commit -m "feat: Pydantic schemas for auth endpoints"
```

---

### Task 4: Register Endpoint (TDD)

**Files:**
- Create: `src/auth_routes.py` (or add to main.py)
- Modify: `src/main.py` (include router)
- Create: `tests/test_register.py`

**Interfaces:**
- Consumes: Database, auth utils, schemas
- Produces: POST /auth/register endpoint with cookies

- [ ] **Step 1: Write failing test for register**

```python
# tests/test_register.py
import pytest
from httpx import ASGITransport, AsyncClient
from src.main import app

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
    
    # Check cookies set
    assert "access_token" in resp.cookies
    assert "refresh_token" in resp.cookies
    access_cookie = resp.cookies["access_token"]
    refresh_cookie = resp.cookies["refresh_token"]
    assert access_cookie.startswith("eyJ")  # JWT prefix
    assert len(refresh_cookie) >= 32

@pytest.mark.asyncio
async def test_register_duplicate_email():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        # First registration
        await ac.post("/auth/register", json={
            "email": "dup@example.com",
            "password": "pass1234"
        })
        # Second registration
        resp = await ac.post("/auth/register", json={
            "email": "dup@example.com",
            "password": "pass1234"
        })
    assert resp.status_code == 409
    assert "already exists" in resp.json()["detail"].lower()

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
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=. pytest tests/test_register.py -v`
Expected: FAIL (endpoint not exist)

- [ ] **Step 3: Implement auth_routes.py with register**

Create `src/auth_routes.py`:
```python
from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import datetime, timedelta, timezone

from src.database import get_session
from src.models import User, RefreshToken
from src.schemas import RegisterRequest, LoginRequest, AuthResponse
from src.auth import (
    hash_password, verify_password, 
    create_access_token, create_refresh_token, hash_refresh_token,
    settings
)

router = APIRouter(prefix="/auth", tags=["auth"])

def set_auth_cookies(response: Response, access_token: str, refresh_token: str):
    response.set_cookie(
        key="access_token",
        value=access_token,
        httponly=True,
        secure=False,  # True in production with HTTPS
        samesite="lax",
        max_age=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        path="/"
    )
    response.set_cookie(
        key="refresh_token",
        value=refresh_token,
        httponly=True,
        secure=False,
        samesite="lax",
        max_age=settings.REFRESH_TOKEN_EXPIRE_DAYS * 24 * 60 * 60,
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
    # Check existing user
    result = await session.execute(select(User).where(User.email == request.email))
    existing = result.scalar_one_or_none()
    if existing:
        raise HTTPException(status_code=409, detail="Email already registered")
    
    # Create user
    user = User(
        email=request.email,
        password_hash=hash_password(request.password)
    )
    session.add(user)
    await session.flush()  # Get user.id
    
    # Create refresh token
    raw_refresh = create_refresh_token()
    refresh_token = RefreshToken(
        user_id=user.id,
        token_hash=hash_refresh_token(raw_refresh),
        expires_at=datetime.now(timezone.utc) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    )
    session.add(refresh_token)
    await session.commit()
    
    # Create access token
    access_token = create_access_token(user.id)
    
    # Set cookies
    set_auth_cookies(response, access_token, raw_refresh)
    
    return AuthResponse(user_id=user.id, email=user.email)
```

- [ ] **Step 4: Update main.py to include router**

Modify `src/main.py`:
```python
from fastapi import FastAPI
from src.auth_routes import router as auth_router

app = FastAPI(title="Feature Factory Demo")
app.include_router(auth_router)

@app.get("/health")
async def health():
    return {"status": "ok"}
```

- [ ] **Step 5: Run register tests**

Run: `PYTHONPATH=. pytest tests/test_register.py -v`
Expected: PASS

- [ ] **Step 6: Commit**

```bash
git add src/auth_routes.py src/main.py tests/test_register.py
git commit -m "feat: register endpoint with JWT + refresh token cookies"
```

---

### Task 5: Login Endpoint (TDD)

**Files:**
- Modify: `src/auth_routes.py`
- Create: `tests/test_login.py`

**Interfaces:**
- Consumes: Register endpoint components
- Produces: POST /auth/login endpoint

- [ ] **Step 1: Write failing test for login**

```python
# tests/test_login.py
import pytest
from httpx import ASGITransport, AsyncClient
from src.main import app
from src.auth import hash_password
from src.database import get_session
from src.models import User

@pytest.mark.asyncio
async def test_login_success():
    # Setup: create user directly in DB
    async with get_session() as session:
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
    async with get_session() as session:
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
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=. pytest tests/test_login.py -v`
Expected: FAIL (endpoint not exist)

- [ ] **Step 3: Add login endpoint to auth_routes.py**

Add to `src/auth_routes.py`:
```python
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
    
    # Create new refresh token (rotation not needed for login, but clean old ones)
    await session.execute(
        RefreshToken.__table__.update()
        .where(RefreshToken.user_id == user.id)
        .values(revoked=True)
    )
    
    raw_refresh = create_refresh_token()
    refresh_token = RefreshToken(
        user_id=user.id,
        token_hash=hash_refresh_token(raw_refresh),
        expires_at=datetime.now(timezone.utc) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    )
    session.add(refresh_token)
    await session.commit()
    
    access_token = create_access_token(user.id)
    set_auth_cookies(response, access_token, raw_refresh)
    
    return AuthResponse(user_id=user.id, email=user.email)
```

- [ ] **Step 4: Run login tests**

Run: `PYTHONPATH=. pytest tests/test_login.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/auth_routes.py tests/test_login.py
git commit -m "feat: login endpoint with credential verification"
```

---

### Task 6: Refresh Endpoint (TDD)

**Files:**
- Modify: `src/auth_routes.py`
- Create: `tests/test_refresh.py`

**Interfaces:**
- Consumes: Login/register, refresh token storage
- Produces: POST /auth/refresh with token rotation

- [ ] **Step 1: Write failing test for refresh**

```python
# tests/test_refresh.py
import pytest
from httpx import ASGITransport, AsyncClient
from src.main import app
from src.auth import hash_password, create_refresh_token, hash_refresh_token
from src.database import get_session
from src.models import User, RefreshToken
from datetime import datetime, timedelta, timezone

@pytest.mark.asyncio
async def test_refresh_success():
    # Setup: user with valid refresh token
    async with get_session() as session:
        user = User(email="refresh@example.com", password_hash=hash_password("pass"))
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
        user_id = user.id
        refresh_cookie = raw_refresh
    
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        ac.cookies.set("refresh_token", refresh_cookie)
        resp = await ac.post("/auth/refresh")
    
    assert resp.status_code == 200
    data = resp.json()
    assert data["user_id"] == user_id
    assert "access_token" in resp.cookies
    assert "refresh_token" in resp.cookies
    
    # Old refresh token should be revoked
    async with get_session() as session:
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
    async with get_session() as session:
        user = User(email="revoked@example.com", password_hash=hash_password("pass"))
        session.add(user)
        await session.flush()
        
        raw_refresh = create_refresh_token()
        rt = RefreshToken(
            user_id=user.id,
            token_hash=hash_refresh_token(raw_refresh),
            expires_at=datetime.now(timezone.utc) + timedelta(days=7),
            revoked=True  # Already revoked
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
    async with get_session() as session:
        user = User(email="expired@example.com", password_hash=hash_password("pass"))
        session.add(user)
        await session.flush()
        
        raw_refresh = create_refresh_token()
        rt = RefreshToken(
            user_id=user.id,
            token_hash=hash_refresh_token(raw_refresh),
            expires_at=datetime.now(timezone.utc) - timedelta(days=1)  # Expired
        )
        session.add(rt)
        await session.commit()
        refresh_cookie = raw_refresh
    
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        ac.cookies.set("refresh_token", refresh_cookie)
        resp = await ac.post("/auth/refresh")
    assert resp.status_code == 401
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=. pytest tests/test_refresh.py -v`
Expected: FAIL (endpoint not exist)

- [ ] **Step 3: Add refresh endpoint to auth_routes.py**

Add to `src/auth_routes.py`:
```python
@router.post("/refresh", response_model=AuthResponse)
async def refresh(
    response: Response,
    session: AsyncSession = Depends(get_session),
    refresh_token: str = None
):
    # Read refresh token from cookie
    from fastapi import Cookie
    refresh_token = Cookie(default=None, alias="refresh_token")
    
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
        expires_at=datetime.now(timezone.utc) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    )
    session.add(new_rt)
    await session.commit()
    
    access_token = create_access_token(rt.user_id)
    set_auth_cookies(response, access_token, raw_refresh)
    
    # Get user email for response
    user_result = await session.execute(select(User).where(User.id == rt.user_id))
    user = user_result.scalar_one()
    
    return AuthResponse(user_id=user.id, email=user.email)
```

- [ ] **Step 4: Run refresh tests**

Run: `PYTHONPATH=. pytest tests/test_refresh.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/auth_routes.py tests/test_refresh.py
git commit -m "feat: refresh endpoint with token rotation"
```

---

### Task 7: Logout Endpoint (TDD)

**Files:**
- Modify: `src/auth_routes.py`
- Create: `tests/test_logout.py`

**Interfaces:**
- Consumes: Refresh token storage
- Produces: POST /auth/logout clearing cookies and revoking token

- [ ] **Step 1: Write failing test for logout**

```python
# tests/test_logout.py
import pytest
from httpx import ASGITransport, AsyncClient
from src.main import app
from src.auth import hash_password, create_refresh_token, hash_refresh_token
from src.database import get_session
from src.models import User, RefreshToken
from datetime import datetime, timedelta, timezone

@pytest.mark.asyncio
async def test_logout_success():
    async with get_session() as session:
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
    
    # Token should be revoked
    async with get_session() as session:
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
    # Should still succeed (idempotent)
    assert resp.status_code == 204

@pytest.mark.asyncio
async def test_logout_invalid_token():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        ac.cookies.set("refresh_token", "invalid")
        resp = await ac.post("/auth/logout")
    # Idempotent - still 204
    assert resp.status_code == 204
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=. pytest tests/test_logout.py -v`
Expected: FAIL (endpoint not exist)

- [ ] **Step 3: Add logout endpoint to auth_routes.py**

Add to `src/auth_routes.py`:
```python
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
```

- [ ] **Step 4: Run logout tests**

Run: `PYTHONPATH=. pytest tests/test_logout.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/auth_routes.py tests/test_logout.py
git commit -m "feat: logout endpoint with token revocation"
```

---

### Task 8: Integration Tests & Full Suite

**Files:**
- Create: `tests/test_integration.py`

**Interfaces:**
- Consumes: All endpoints
- Produces: End-to-end flow tests

- [ ] **Step 1: Write integration tests**

```python
# tests/test_integration.py
import pytest
from httpx import ASGITransport, AsyncClient
from src.main import app

@pytest.mark.asyncio
async def test_full_auth_flow():
    """Register → Login → Refresh → Logout → Access denied"""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        # 1. Register
        resp = await ac.post("/auth/register", json={
            "email": "flow@example.com",
            "password": "password123"
        })
        assert resp.status_code == 201
        assert "access_token" in resp.cookies
        assert "refresh_token" in resp.cookies
        
        # 2. Login (should work, creates new refresh token)
        resp = await ac.post("/auth/login", json={
            "email": "flow@example.com",
            "password": "password123"
        })
        assert resp.status_code == 200
        assert "access_token" in resp.cookies
        assert "refresh_token" in resp.cookies
        
        # 3. Refresh (rotates tokens)
        resp = await ac.post("/auth/refresh")
        assert resp.status_code == 200
        assert "access_token" in resp.cookies
        assert "refresh_token" in resp.cookies
        
        # 4. Logout
        resp = await ac.post("/auth/logout")
        assert resp.status_code == 204
        
        # 5. Refresh after logout should fail
        resp = await ac.post("/auth/refresh")
        assert resp.status_code == 401

@pytest.mark.asyncio
async def test_concurrent_refresh_rotation():
    """Two rapid refreshes - second should fail (token rotated)"""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        await ac.post("/auth/register", json={
            "email": "concurrent@example.com",
            "password": "password123"
        })
        
        # First refresh
        resp1 = await ac.post("/auth/refresh")
        assert resp1.status_code == 200
        
        # Second immediate refresh should fail (old token revoked)
        resp2 = await ac.post("/auth/refresh")
        assert resp2.status_code == 401

@pytest.mark.asyncio
async def test_access_token_expiry_not_tested():
    """Note: access token expiry testing requires time manipulation - skip in demo"""
    pass
```

- [ ] **Step 2: Run integration tests**

Run: `PYTHONPATH=. pytest tests/test_integration.py -v`
Expected: PASS

- [ ] **Step 3: Run full test suite**

Run: `PYTHONPATH=. pytest -v --cov=src --cov-report=term-missing`
Expected: All tests pass, coverage >90% on auth code

- [ ] **Step 4: Run hooks**

Run: `ruff format . && ruff check . && PYTHONPATH=. pytest`
Expected: No errors

- [ ] **Step 5: Commit**

```bash
git add tests/test_integration.py
git commit -m "test: integration tests for full auth flow"
```

---

## Execution Handoff

Plan complete and saved to `docs/superpowers/plans/2026-12-22-auth-feature-plan.md`.

**Please review the plan. Which execution approach would you prefer?**

- **Subagent-driven** — A fresh subagent implements each task and a fresh reviewer checks it before the next one starts, then a whole-branch review at the end. Most thorough; costs a fresh context per task and per review.
- **Native** — I implement every task myself in this session, the way this harness runs work, then one fresh reviewer on the most capable model checks the whole branch. Cheapest and fastest; no independent review until the end.

**For this plan I recommend Native, because** the tasks are tightly coupled (each produces interfaces the next consumes), there are 8 tasks total, and a shipped mistake costs only demo credibility — not production downtime. The plan carries the design decisions; independent review at the end is sufficient.

**Does the plan capture what you want, and which approach should we use?**
