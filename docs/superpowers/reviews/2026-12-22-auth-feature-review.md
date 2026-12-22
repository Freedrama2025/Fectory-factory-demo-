# Auth Feature Code Review

> **Review Date:** 2026-12-22
> **Branch:** demo/feature-factory
> **Fixed Point:** master (commit 2d64af2)
> **Spec:** docs/superpowers/specs/2026-12-22-auth-feature-design.md
> **Standards Source:** CLAUDE.md (project standards)

---

## Summary

| Axis | Findings | Critical |
|------|----------|----------|
| **Standards** | 8 hard violations, 7 judgement calls | Hardcoded SECRET_KEY, missing required files, spec deviations |
| **Spec** | 2 missing requirements, 2 scope creep items, 2 implementation deviations | bcrypt→PBKDF2, secure cookies disabled, 74% vs 100% coverage |

---

## Standards Axis

### Hard Violations (must fix)

1. **Missing required file `.env.example`** — CLAUDE.md line 10 requires "`.env.example` (template)" as required scaffolding
2. **Missing required file `pyproject.toml`** — CLAUDE.md line 13 requires "`pyproject.toml` / `package.json` as appropriate"; only `requirements.txt` exists
3. **Missing required directory `.claude/skills/` and `.claude/settings.local.json`** — CLAUDE.md lines 21-23 require this structure
4. **Missing required file `scrape.py`** — CLAUDE.md line 25 requires "`scrape.py` (web scraping pipeline)" in required structure
5. **Hardcoded `SECRET_KEY` in `src/auth.py:8`** — CLAUDE.md hook "PreToolUse: Block secrets access"; secret should be in `.env` not source code
6. **`DATABASE_URL` default in `src/database.py:5` has no `.env` fallback** — CLAUDE.md requires `.env` for config; no `.env.example` template
7. **Spec compliance: bcrypt not implemented** — Design doc line 121 specifies "bcrypt with cost factor 12" but `src/auth.py:13-17` implements PBKDF2-SHA256
8. **Cookie `secure=False` hardcoded** — Design doc line 125 says "Secure (in production)"; hardcoded False limits production readiness

### Judgement Calls (smells to consider)

1. **Primitive Obsession** — `src/auth.py:8-11` module-level constants should be a Settings/config object; cookie params duplicated in `set_auth_cookies`
2. **Duplicated Code** — `src/auth_routes.py` register/login/refresh repeat cookie logic despite `set_auth_cookies` helper; helper still hardcodes attributes
3. **Mysterious Name** — `src/auth_routes.py:41-47` `make_aware` doesn't reveal intent; should be `ensure_timezone_aware`
4. **Feature Envy** — `src/auth_routes.py` routes directly manipulate DB across 167 lines; should delegate to repository/service layer
5. **Data Clumps** — `user_id` + `email` travel together in `AuthResponse`, `TokenRefreshResponse`, `UserResponse` (`schemas.py:11-22`); bundle into `UserInfo` type
6. **Speculative Generality** — `src/schemas.py:15-17` `TokenRefreshResponse` mirrors `AuthResponse`; consolidate or remove
7. **Cookie secure flag not production-ready** — Design doc line 125 "Secure (in production)" but `secure=False` hardcoded

---

## Spec Axis

### Missing/Partial Requirements

1. **bcrypt with cost factor 12 not implemented** — Spec line 121: "Passwords: bcrypt with cost factor 12" — Actual: `auth.py:13-17` uses PBKDF2-SHA256 with 100,000 iterations
2. **Secure cookie flag not enabled for production** — Spec line 125: "Cookies: HttpOnly, Secure (in production), SameSite=Lax" — Actual: `auth_routes.py:22,31` hardcodes `secure=False`
3. **100% test coverage on new code not achieved** — Spec line 17: "100% test coverage on new code" — Actual: 74% total, `auth_routes.py` only 46% (missing error paths on lines 56-79, 88-111, 120, 127-149, 162-165)

### Scope Creep (not in spec)

1. **PBKDF2 password hashing introduced** — Spec mandates bcrypt only; `auth.py:13-17` implements custom PBKDF2 scheme
2. **Unused response schemas** — `schemas.py:15-24` defines `TokenRefreshResponse` and `UserResponse` beyond specified `AuthResponse`
3. **Composite database index** — `models.py:28-30` adds `ix_refresh_tokens_user_expires` not specified in data model

### Implemented but Wrong

1. **Cookie secure flag behavior contradicts spec** — Spec line 71 requires `Secure` cookies; Actual: `auth_routes.py:22,31` sets `secure=False`
2. **Password hashing algorithm deviation** — Spec line 121: "bcrypt with cost factor 12" — Actual: `auth.py:13-17` uses PBKDF2-SHA256

---

## Critical Issues (Security Priority)

| Issue | Severity | Fix |
|-------|----------|-----|
| Hardcoded SECRET_KEY in source | CRITICAL | Move to `.env`, add `.env.example` |
| bcrypt → PBKDF2 deviation | HIGH | Install bcrypt or document rationale |
| secure=False on auth cookies | HIGH | Make configurable via env, default True |
| 74% vs 100% coverage requirement | MEDIUM | Add tests for uncovered error paths |

---

## Positive Feedback

- **Clean TDD workflow**: All 25 tests passing, clear test→implement→commit cycle visible in git history
- **Proper token rotation**: Refresh endpoint correctly invalidates old token and issues new pair (spec line 124)
- **Timezone-aware datetimes**: `models.py` uses `DateTime(timezone=True)` with UTC defaults, `make_aware` helper ensures consistency
- **Sqlite foreign keys + indexes**: `RefreshToken.user_id` FK with index, composite index for expiry queries
- **HttpOnly + SameSite=Lax cookies**: CSRF/XSS mitigations in place (just missing `Secure` flag)
- **Separation of concerns**: Distinct modules for auth utils, routes, models, schemas, database

---

## Recommended Next Steps (Priority Order)

1. **Fix SECRET_KEY**: Create `.env.example` with `SECRET_KEY=`, `DATABASE_URL=`, move secret to `.env`
2. **Implement bcrypt**: Add bcrypt dependency (or document PBKDF2 rationale in spec if intentional)
3. **Enable secure cookies**: Add `COOKIE_SECURE` env var, default `True`, use in `set_auth_cookies`
4. **Add missing tests**: Cover error paths in `auth_routes.py` (401/409/422 branches) to reach 100%
5. **Address smells**: Extract config class, repository layer, consolidate response schemas
6. **Add required scaffolding**: `.env.example`, `pyproject.toml`, `.claude/` structure