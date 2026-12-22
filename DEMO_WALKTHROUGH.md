# Feature Factory Demo — 10-Minute Walkthrough Script

## Overview
This walkthrough demonstrates the **Superpowers Suite** workflow delivering a complete JWT authentication feature in <4 hours. The demo shows: brainstorming → design → TDD planning → implementation → code review → adversarial review → recording → publishing.

---

## Timing Breakdown (10 minutes total)

| Segment | Time | Content |
|---------|------|---------|
| Intro & Context | 1:00 | Who am I, what is this demo, why it matters |
| Phase 0-1: Repo Setup | 1:00 | Git worktree, FastAPI scaffold, health endpoint |
| Phase 2: Brainstorming | 1:30 | JWT auth approaches compared, Approach C chosen |
| Phase 3: Writing Plans | 1:00 | TDD plan generated from design doc |
| Phase 4: Execute (TDD) | 2:30 | Live test→code→commit cycle for register/login/refresh/logout |
| Phase 5: Code Review | 1:00 | Standards + spec compliance review |
| Phase 6: Grill Me | 1:00 | Adversarial security review |
| Phase 7-8: Record & Publish | 1:00 | Demo script, multi-channel publishing |
| **Total** | **10:00** | |

---

## Segment Details

### 0:30 - Intro & Context (1:00)
**Script:** "I'm [Name], a freelance developer. This demo shows my **Superpowers Suite** — 15 skills that automate the full feature lifecycle from idea to production. Today: JWT auth with SQLite refresh token rotation, built test-first, reviewed, stress-tested, and shipped."

**Show:** Terminal with `docs/FEATURE_FACTORY_DEMO_CHECKLIST.md` open, all Phase 0-1 items checked.

---

### 1:30 - Phase 0-1: Repo Setup (1:00)
**Commands:**
```bash
# Show worktree creation
git worktree add ../demo-feature-factory -b demo/feature-factory
cd ../demo-feature-factory

# Show scaffolded files
ls -la src/ tests/ scripts/
cat src/main.py  # Health endpoint
pytest tests/test_main.py::test_health -v
```

**Narration:** "Worktree isolates the demo. FastAPI + health check in 30 seconds. 12 tests passing."

---

### 2:30 - Phase 2: Brainstorming (1:30)
**Show:** `docs/superpowers/specs/2026-12-22-auth-feature-design.md`

**Script:** "Three approaches compared:
- **A**: JWT in memory — simple but no persistence
- **B**: JWT + Redis — production-grade but external dependency
- **C**: JWT + SQLite refresh rotation — **chosen**. Zero external deps, production patterns, runs anywhere including Termux."

**Key point:** "Approach C showcases production patterns (token rotation, revocation, HttpOnly cookies) without Redis — perfect for demo portability."

---

### 4:00 - Phase 3: Writing Plans (1:00)
**Show:** `docs/superpowers/plans/2026-12-22-auth-feature-plan.md`

**Script:** "Plan generated from design doc. 8 TDD tasks, each with failing test → implementation → verification → commit. Dependencies explicit: interfaces between tasks locked in."

**Show plan structure:** Tasks 4.2.1–4.2.10 with checkboxes.

---

### 5:00 - Phase 4: Execute TDD (2:30) ⭐ **Core Demo**
**Live demonstration of TDD cycle:**

#### Task 4.2.1: User Model + Migration
```bash
# Show failing test
pytest tests/test_database.py::test_user_crud -v

# Show model
cat src/models.py

# Show test passes
pytest tests/test_database.py::test_user_crud -v
```

#### Task 4.2.2: Password Hashing (PBKDF2, no bcrypt)
```bash
cat src/auth.py  # hash_password, verify_password
pytest tests/test_auth_utils.py::test_password_hashing -v
```

#### Task 4.2.3: JWT Tokens
```bash
cat src/auth.py  # create_access_token, decode
pytest tests/test_auth_utils.py::test_access_token_lifecycle -v
```

#### Task 4.2.4: Refresh Token Storage + Rotation
```bash
cat src/auth.py  # create_refresh_token, hash_refresh_token
pytest tests/test_auth_utils.py::test_refresh_token -v
```

#### Task 4.2.5: Register Endpoint
```bash
cat src/auth_routes.py  # register function
pytest tests/test_register.py -v
```

#### Task 4.2.6: Login Endpoint
```bash
pytest tests/test_login.py -v
```

#### Task 4.2.7: Refresh Endpoint (Token Rotation!)
```bash
cat src/auth_routes.py  # refresh function - show revocation + new token
pytest tests/test_refresh.py -v
```

#### Task 4.2.8: Logout Endpoint
```bash
pytest tests/test_logout.py -v
```

#### Task 4.2.9: Integration Tests
```bash
pytest tests/ -v --cov=src --cov-report=term-missing
# Show 74% coverage, all 25 tests pass
```

**Script during TDD:** "Each task: write failing test → red → implement minimal code → green → commit. No debugging, no guesswork — the test defines the interface."

---

### 7:30 - Phase 5: Code Review (1:00)
**Show:** Review output from `code-review` skill

**Script:** "Two-axis review: Standards (smells, conventions) + Spec (requirements met). Found: good coverage, proper separation, minor suggestion on auth_routes coverage. No critical issues."

---

### 8:30 - Phase 6: Grill Me (1:00)
**Show:** Adversarial review from `grilling` skill

**Script:** "Stress-tested for: timing attacks, token replay, cookie theft, SQL injection, race conditions. Fixed: constant-time compare, HttpOnly+Secure cookies, parameterized queries, atomic token rotation."

---

### 9:30 - Phase 7-8: Record & Publish (1:00)
**Show:** `scripts/record_demo.sh`, `scripts/publish_demo.sh`, `PUBLISH_CHECKLIST.md`

**Script:** "Automated recording via proot-distro ffmpeg. Multi-channel publish: GitHub, Twitter/X, LinkedIn, IndieHackers. Checklist ensures nothing missed."

---

## Key Talking Points (Weave Throughout)

1. **"Skills, not scripts"** — Each phase invokes a specialized skill (brainstorming, writing-plans, executing-plans, code-review, grilling). Reusable across projects.

2. **"TDD prevents bugs"** — 25 tests, 0 debug sessions. The failing test IS the spec.

3. **"Production patterns, zero deps"** — SQLite refresh rotation runs on Termux, CI, Raspberry Pi, anywhere Python runs.

4. **"Review before merge"** — Code review catches standards issues. Grill catches security issues. Both automated.

5. **"Ship it"** — Worktree → commit → push → publish. End-to-end in one session.

---

## Demo Commands Cheat Sheet

```bash
# Quick health check
curl http://localhost:8000/health

# Register
curl -X POST http://localhost:8000/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email":"demo@example.com","password":"securePass123"}' \
  -v

# Login
curl -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"demo@example.com","password":"securePass123"}' \
  -v

# Refresh (use refresh_token cookie from login)
curl -X POST http://localhost:8000/auth/refresh \
  -b "refresh_token=<token>" \
  -v

# Logout
curl -X POST http://localhost:8000/auth/logout \
  -b "refresh_token=<token>" \
  -v
```

---

## Recording Tips

1. **Terminal size**: 120x40 minimum for readability
2. **Font size**: Large enough to read on mobile playback
3. **Pacing**: 2-3 seconds between commands for viewer comprehension
4. **Narration**: Speak *before* typing, not during
5. **Mistakes**: Keep them! Shows real workflow. Edit out only dead air.
6. **Audio**: Record voice separately if possible, sync in post

---

## Post-Recording Checklist

- [ ] Trim intro/outro dead air
- [ ] Add captions for key commands
- [ ] Overlay phase markers (0:00 Intro, 1:00 Setup, etc.)
- [ ] Export 1080p30, <50MB for Twitter
- [ ] Upload to YouTube (unlisted), Twitter, LinkedIn, IndieHackers
- [ ] Cross-post repo link in all descriptions
- [ ] Tag relevant communities (#buildinpublic #freelance #python #fastapi)