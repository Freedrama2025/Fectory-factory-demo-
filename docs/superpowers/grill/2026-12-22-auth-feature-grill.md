# Auth Feature Adversarial Review (Grill)

> **Review Date:** 2026-12-22
> **Branch:** demo/feature-factory
> **Reviewer:** grilling skill (adversarial)

---

## Summary

| Severity | Count | Status |
|----------|-------|--------|
| **Critical** | 4 | Exploitable now |
| **High** | 3 | Exploitable with conditions |
| **Medium** | 5 | Defense-in-depth gaps |
| **Low** | 4 | Hardening opportunities |

---

## Critical Findings (Exploitable Now)

### 1. Hardcoded JWT Secret Key — `auth.py:8`
```python
SECRET_KEY = "demo-secret-change-in-production"
```
**Attack**: Anyone with source access forges valid access tokens for any user ID.
**Exploit**: `jwt.encode({"sub": "1", "type": "access", ...}, "demo-secret-change-in-production", algorithm="HS256")` → impersonates user_id=1

### 2. Cookies Sent Over HTTP (MITM) — `auth_routes.py:22,31`
```python
secure=False  # Both access_token and refresh_token
```
**Attack**: On any non-HTTPS connection, cookies transmitted in cleartext. Attacker captures refresh_token → full account takeover.

### 3. Timing Attack on Password Verification — `auth.py:19-30`
```python
if len(parts) != 4:  # Early return — leaks format validity
    return False
...
return computed.hex() == hash_val  # String compare — NOT constant-time
```
**Attack**: Response time distinguishes invalid format vs wrong password vs correct password.
**Fix**: Use `hmac.compare_digest(computed.hex(), hash_val)`

### 4. Email Enumeration via Register — `auth_routes.py:55-58`
```python
if existing:
    raise HTTPException(status_code=409, detail="Email already registered")
```
**Attack**: `POST /auth/register` → 409 = email exists, 201 = available. Enables targeted phishing.

---

## High Severity (Exploitable With Conditions)

### 5. TOCTOU Race Condition in Refresh Token Rotation — `auth_routes.py:113-149`
**Attack**: Two concurrent `/refresh` requests with same token → both succeed → two valid refresh tokens simultaneously.
**Root cause**: SELECT → check → UPDATE revoked → INSERT new → COMMIT is not atomic.
**Fix**: `SELECT ... FOR UPDATE` row lock, or single atomic UPSERT.

### 6. Concurrent Login Race — Unbounded Token Creation — `auth_routes.py:81-111`
**Attack**: Burst 1000 concurrent `/login` → 1000 refresh tokens created (revoked but not deleted). Fills DB → DoS.

### 7. No Rate Limiting on Any Auth Endpoint
All endpoints vulnerable to credential stuffing, enumeration, DoS.

---

## Medium Severity (Defense-in-Depth Gaps)

8. **Weak CSRF — `samesite="lax"`** — doesn't block subdomain attacks, no CSP headers
9. **Cookie Path="/" Overbroad** — sent to all endpoints including static files
10. **No Token Cleanup Job** — revoked/expired tokens accumulate forever → eventual DoS
11. **JWT Algorithm Hardcoded** — no RS256 option for key rotation
12. **Refresh Token Lookup by Hash Only** — no user_id binding in query

---

## Low Severity (Hardening)

13. **PBKDF2 Iterations Too Low (100k vs 600k+ OWASP 2026)**
14. **No Secure Flag Detection for Production** — hardcoded `secure=False`
15. **JWT Claims Minimal** — no `iat`, `jti`, `aud`, `iss`
16. **Exception Swallows All JWT Errors** — no audit trail for failed auth

---

## Exploit Scenarios (Concrete Chains)

### Chain 1: MITM + Token Replay → Full Account Takeover
1. Victim on public WiFi (HTTP, `secure=False`)
2. Attacker captures `refresh_token` cookie
3. Attacker calls `/refresh` → gets new token pair
4. Victim's token revoked on next refresh
5. **Impact**: Complete persistent compromise

### Chain 2: Refresh Race → Access After Logout
1. Attacker steals refresh_token
2. Victim clicks Logout → `/logout` revokes token
3. Attacker calls `/refresh` concurrently → both get new valid tokens
4. **Impact**: Attacker maintains access after victim "logs out"

### Chain 3: Email Enumeration → Spear Phishing
1. Iterate corporate emails via `/register`
2. 409 = valid employee
3. **Impact**: Verified target list for credential stuffing

### Chain 4: Concurrent Login DoS
1. 10,000 concurrent `/login` for same user
2. DB fills with revoked tokens
3. **Impact**: Service unavailable

---

## Remediation Steps (Priority Ordered)

| Priority | Issue | Fix |
|----------|-------|-----|
| **P0** | Hardcoded SECRET_KEY | Move to env var; generate 256-bit random; add rotation |
| **P0** | `secure=False` on cookies | `secure=os.getenv("ENV") == "production"`; enforce HTTPS |
| **P0** | Timing attack on verify | `hmac.compare_digest(computed.hex(), hash_val)` |
| **P0** | Email enumeration | Generic response on register; add rate limiting |
| **P1** | Refresh token TOCTOU | `SELECT ... FOR UPDATE` or atomic UPSERT |
| **P1** | No rate limiting | `slowapi` + 5-10 req/min on auth endpoints |
| **P1** | Concurrent login DoS | Rate limit + cap active refresh tokens per user (max 5) |
| **P2** | CSRF: `samesite="lax"` | Use `strict` or add CSRF token header |
| **P2** | No CSP headers | Middleware: `Content-Security-Policy: default-src 'self'` |
| **P2** | Cookie path="/" | Restrict to `/auth/` or API prefix |
| **P2** | No token cleanup | APScheduler daily job to delete revoked/expired |
| **P3** | PBKDF2 iterations low | Migrate to `bcrypt` (passlib) or `argon2`; 12+ rounds |
| **P3** | JWT claims minimal | Add `iat`, `jti`, `aud`, `iss`; store `jti` for revocation |
| **P3** | Refresh token lookup | Add `user_id` to query for defense-in-depth |

---

## Quick Wins (Implement Today)

1. **Fix timing attack** — 2 lines in `auth.py:28`
2. **Fix email enumeration** — Generic register response
3. **Add rate limiting** — `pip install slowapi` + 10 lines middleware
4. **Fix cookie secure flag** — Read from env
5. **Add CSP header** — FastAPI middleware, 5 lines

---

## Recommendation

**For demo purposes**: Fix P0 items (secret, secure cookies, timing, enumeration) to show security awareness. Document remaining as "production hardening" in pitch deck.

**For production**: All P0-P2 required before any real deployment.