# Auth Feature Design

> **Approved:** 2026-12-22 — proceed to plan

## Intent

Demonstrate a complete JWT authentication feature via the superpowers chain (brainstorming → writing-plans → executing-plans/TDD → code-review → grill-me). The feature must be realistic enough to showcase production-grade patterns but scoped to complete in ~2 hours of implementation.

## Goals

- JWT access tokens (short-lived, 15 min)
- Refresh tokens stored in SQLite with rotation (long-lived, 7 days)
- Register, login, refresh, logout endpoints
- bcrypt password hashing
- Secure cookie-based token delivery
- Token rotation on refresh (old refresh token invalidated)
- 100% test coverage on new code

## Non-Goals

- OAuth2/OIDC integration
- Social login (Google, GitHub, etc.)
- MFA/2FA
- Role-based access control (RBAC)
- Email verification
- Password reset flow

## Anti-Goals

- In-memory token storage (not production-realistic)
- No token rotation (security vulnerability)
- Plaintext password storage
- Access tokens in localStorage (XSS vulnerable)

## Constraints

- Python 3.13, FastAPI, SQLite (no external DB)
- Must pass existing hooks: ruff, pytest, quality-gate
- Single worktree, clean git history
- Demo completable in 4-hour session

## Approaches Considered

### (a) Simple JWT in Memory
- Access tokens only, stored in memory dict
- No refresh tokens, user logs in again on expiry
- **Tradeoffs:** Simplest to implement, but not production-realistic; fails demo goal of showing refresh rotation

### (b) JWT + Redis Refresh Tokens
- Access tokens (JWT) + refresh tokens in Redis with TTL
- **Tradeoffs:** Production-grade, but requires Redis dependency; adds infrastructure complexity for demo

### (c) JWT + SQLite Refresh Tokens with Rotation (CHOSEN)
- Access tokens (JWT, 15 min) + refresh tokens in SQLite (7 days)
- On refresh: invalidate old refresh token, issue new pair
- **Tradeoffs:** Zero external dependencies, demonstrates DB integration, token rotation, and security patterns; slightly more code but fully self-contained

**Decision:** Approach (c) — showcases the most skills (DB, security, rotation) with zero external deps.

## API Contracts

### POST /auth/register
**Request:**
```json
{"email": "user@example.com", "password": "securepass123"}
```
**Response (201):**
```json
{"user_id": 1, "email": "user@example.com"}
```
**Cookies:** `access_token` (HttpOnly, Secure, SameSite=Lax, max-age=900), `refresh_token` (HttpOnly, Secure, SameSite=Lax, max-age=604800)

### POST /auth/login
**Request:**
```json
{"email": "user@example.com", "password": "securepass123"}
```
**Response (200):**
```json
{"user_id": 1, "email": "user@example.com"}
```
**Cookies:** Same as register

### POST /auth/refresh
**Request:** No body (reads refresh_token from cookie)
**Response (200):**
```json
{"user_id": 1, "email": "user@example.com"}
```
**Cookies:** New access_token + new refresh_token (old refresh token invalidated)

### POST /auth/logout
**Request:** No body (reads refresh_token from cookie)
**Response (204):** No content
**Cookies:** Both tokens cleared (expired)

## Data Models

### User
```python
class User(BaseModel):
    id: int
    email: str
    password_hash: str  # bcrypt
    created_at: datetime
```

### RefreshToken
```python
class RefreshToken(BaseModel):
    id: int
    user_id: int
    token_hash: str  # SHA256 of raw token
    expires_at: datetime
    revoked: bool
    created_at: datetime
```

## Security Considerations

- Passwords: bcrypt with cost factor 12
- Access tokens: HS256 JWT, 15-min expiry, contains `sub` (user_id), `type: "access"`
- Refresh tokens: Cryptographically random 32-byte, SHA256 stored, 7-day expiry
- Token rotation: On refresh, old token marked `revoked=True`, new token issued
- Cookies: HttpOnly, Secure (in production), SameSite=Lax
- Logout: Revokes refresh token, clears cookies
- Rate limiting: Not in demo scope (would be middleware in production)
