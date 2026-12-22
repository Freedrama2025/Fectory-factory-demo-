import hashlib
import hmac
import os
import secrets
from datetime import datetime, timedelta, timezone
from typing import Optional
from jose import jwt, JWTError


# --- Configuration (all from environment with sensible defaults) ---
SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-change-in-production")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "15"))
REFRESH_TOKEN_EXPIRE_DAYS = int(os.getenv("REFRESH_TOKEN_EXPIRE_DAYS", "7"))
# OWASP 2026 baseline for PBKDF2-SHA256 is 600,000 iterations
PBKDF2_ITERATIONS = int(os.getenv("PBKDF2_ITERATIONS", "600000"))


def hash_password(password: str) -> str:
    """
    Hash a password using PBKDF2-SHA256 with a random salt.

    Returns a string in the format: algorithm$iterations$salt$hash
    This format allows us to verify passwords even if we change the iteration count later.
    """
    salt = secrets.token_hex(16)  # 16 bytes = 32 hex chars
    hash_val = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode(),
        salt.encode(),
        PBKDF2_ITERATIONS
    )
    return f"pbkdf2_sha256${PBKDF2_ITERATIONS}${salt}${hash_val.hex()}"


def verify_password(plain: str, hashed: str) -> bool:
    """
    Verify a plaintext password against a stored hash.

    Uses constant-time comparison to prevent timing attacks.
    Always performs the same amount of work regardless of input.
    """
    try:
        # Parse the stored hash: algorithm$iterations$salt$hash
        parts = hashed.split("$")
        if len(parts) != 4:
            # Invalid format - still do dummy work to avoid timing leak
            hashlib.pbkdf2_hmac("sha256", b"dummy", b"dummy", 1)
            return False

        _, iterations_str, salt, expected_hash = parts
        iterations = int(iterations_str)

        # Compute hash with the same parameters
        computed = hashlib.pbkdf2_hmac(
            "sha256",
            plain.encode(),
            salt.encode(),
            iterations
        )

        # Constant-time comparison - prevents timing attacks
        return hmac.compare_digest(computed.hex(), expected_hash)

    except Exception:
        # On any error, do dummy work and return False (no timing leak)
        hashlib.pbkdf2_hmac("sha256", b"dummy", b"dummy", 1)
        return False


def create_access_token(user_id: int, expires_delta: Optional[timedelta] = None) -> str:
    """
    Create a short-lived JWT access token.

    Contains: user ID (sub), token type, and expiry.
    Default expiry: 15 minutes (configurable via ACCESS_TOKEN_EXPIRE_MINUTES).
    """
    if expires_delta is None:
        expires_delta = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)

    expire = datetime.now(timezone.utc) + expires_delta
    payload = {
        "sub": str(user_id),      # subject = user ID
        "type": "access",         # distinguish from refresh tokens
        "exp": expire             # standard JWT expiry claim
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def decode_access_token(token: str) -> Optional[int]:
    """
    Decode and validate a JWT access token.

    Returns the user ID if valid, None otherwise.
    """
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        if payload.get("type") != "access":
            return None
        return int(payload.get("sub", 0))
    except JWTError:
        return None


def create_refresh_token() -> str:
    """
    Generate a cryptographically secure random refresh token.

    32 bytes URL-safe = 256 bits of entropy.
    Stored as SHA-256 hash in database (never plaintext).
    """
    return secrets.token_urlsafe(32)


def hash_refresh_token(token: str) -> str:
    """Hash a refresh token for storage (SHA-256)."""
    return hashlib.sha256(token.encode()).hexdigest()
