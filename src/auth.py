import hashlib
import hmac
import os
import secrets
from datetime import datetime, timedelta, timezone
from typing import Optional
from jose import jwt, JWTError

# Settings from environment
SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-change-in-production")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "15"))
REFRESH_TOKEN_EXPIRE_DAYS = int(os.getenv("REFRESH_TOKEN_EXPIRE_DAYS", "7"))
PBKDF2_ITERATIONS = int(os.getenv("PBKDF2_ITERATIONS", "600000"))  # OWASP 2026 baseline

def hash_password(password: str) -> str:
    """Hash password using PBKDF2-SHA256"""
    salt = secrets.token_hex(16)
    hash_val = hashlib.pbkdf2_hmac('sha256', password.encode(), salt.encode(), PBKDF2_ITERATIONS)
    return f"pbkdf2_sha256${PBKDF2_ITERATIONS}${salt}${hash_val.hex()}"

def verify_password(plain: str, hashed: str) -> bool:
    """Verify password against hash (constant-time)"""
    try:
        parts = hashed.split('$')
        if len(parts) != 4:
            # Use dummy computation to prevent timing leaks on format
            hashlib.pbkdf2_hmac('sha256', b'dummy', b'dummy', 1)
            return False
        _, iterations, salt, hash_val = parts
        iterations = int(iterations)
        computed = hashlib.pbkdf2_hmac('sha256', plain.encode(), salt.encode(), iterations)
        return hmac.compare_digest(computed.hex(), hash_val)
    except Exception:
        # Dummy computation to prevent timing leaks on error
        hashlib.pbkdf2_hmac('sha256', b'dummy', b'dummy', 1)
        return False

def create_access_token(user_id: int, expires_delta: Optional[timedelta] = None) -> str:
    if expires_delta is None:
        expires_delta = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    expire = datetime.now(timezone.utc) + expires_delta
    to_encode = {"sub": str(user_id), "type": "access", "exp": expire}
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

def decode_access_token(token: str) -> Optional[int]:
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        if payload.get("type") != "access":
            return None
        return int(payload.get("sub"))
    except JWTError:
        return None

def create_refresh_token() -> str:
    return secrets.token_urlsafe(32)

def hash_refresh_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()
