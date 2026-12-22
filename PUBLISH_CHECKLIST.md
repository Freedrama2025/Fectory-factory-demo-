# Feature Factory Demo — Publishing Checklist

> **Instructions:** Check off each item as completed. Save after every step.

---

## Pre-Publish Verification

- [ ] All 25 tests pass: `pytest tests/ -v`
- [ ] Coverage ≥70%: `pytest tests/ --cov=src --cov-report=term-missing`
- [ ] Code review completed and saved: `docs/superpowers/reviews/2026-12-22-auth-feature-review.md`
- [ ] Grill review completed and saved: `docs/superpowers/grill/2026-12-22-auth-feature-grill.md`
- [ ] Demo walkthrough script reviewed: `DEMO_WALKTHROUGH.md`
- [ ] Pitch deck reviewed: `pitch_deck.md`
- [ ] Recording script tested: `scripts/record_demo.sh` (dry run)
- [ ] Publishing script tested: `scripts/publish_demo.sh` (dry run)

---

## Recording

- [ ] Terminal configured (120x40, readable font)
- [ ] Audio input working (separate mic recommended)
- [ ] `scripts/record_demo.sh` executed
- [ ] Recording saved to `demo-recordings/feature_factory_demo_YYYYMMDD_HHMMSS.mp4`
- [ ] Recording reviewed — key segments visible and audible
- [ ] Trimmed if needed (remove dead air, mistakes)
- [ ] Final video <50MB for Twitter (compress if needed):
  ```bash
  ffmpeg -i input.mp4 -vcodec libx264 -crf 28 -preset fast output_compressed.mp4
  ```

---

## GitHub Release

- [ ] GitHub CLI authenticated: `gh auth status`
- [ ] Release created with video asset: `scripts/publish_demo.sh <video_file>`
- [ ] Release URL noted: `https://github.com/yourname/demo-feature-factory/releases/tag/demo-YYYYMMDD-HHMMSS`
- [ ] Release description includes: demo summary, repo link, video link, skills list
- [ ] Tagged as "Latest release"

---

## Repository

- [ ] All changes committed and pushed to `demo/feature-factory` branch
- [ ] Branch pushed to origin: `git push origin demo/feature-factory`
- [ ] README_DEMO.md updated with demo links
- [ ] `.gitignore` verified (no secrets, no video files)
- [ ] License file present (MIT recommended)

---

## Social Media — Primary Channels (Required)

### Twitter/X
- [ ] Post created from `scripts/publish_demo.sh` output (twitter.txt)
- [ ] Character count ≤280
- [ ] Hashtags: #buildinpublic #freelance #python #fastapi #superpowers
- [ ] Video attached (or link to GitHub release)
- [ ] Repo link included
- [ ] Posted
- [ ] Tweet URL saved: _______________

### LinkedIn
- [ ] Post created from `scripts/publish_demo.sh` output (linkedin.txt)
- [ ] Professional tone, first-person
- [ ] Video uploaded natively (or link)
- [ ] Repo link included
- [ ] Skills tags added: Python, FastAPI, Freelance, Software Development
- [ ] Posted
- [ ] Post URL saved: _______________

### IndieHackers
- [ ] Post created from `scripts/publish_demo.sh` output (indiehackers.txt)
- [ ] Formatted for IndieHackers (markdown supported)
- [ ] "Product" or "Journey" category selected
- [ ] Video link included
- [ ] Repo link included
- [ ] Posted
- [ ] Post URL saved: _______________

---

## Social Media — Secondary Channels (Recommended)

### Reddit
- [ ] r/sideproject — Title: "Feature Factory Demo: JWT Auth in <4 Hours with Automated Skill Chain"
- [ ] r/Python — Title: "Built a complete auth feature with TDD + automated reviews in 4 hours"
- [ ] r/freelance — Title: "How I deliver features 3-5x faster using CLI skills"
- [ ] Each post links to GitHub release + repo
- [ ] Post URLs saved: _______________

### Hacker News
- [ ] Submitted: `https://github.com/yourname/demo-feature-factory`
- [ ] Title: "Feature Factory Demo: JWT Auth with Automated Skill Chain"
- [ ] Submitted during US business hours (optimal)
- [ ] Submission URL saved: _______________

### YouTube (Optional but Recommended)
- [ ] Video uploaded (unlisted or public)
- [ ] Title: "Feature Factory Demo: JWT Auth in <4 Hours with Superpowers Suite"
- [ ] Description includes: repo link, release link, pitch deck link, timestamps
- [ ] Tags: freelance, python, fastapi, tdd, code-review, buildinpublic
- [ ] Video URL saved: _______________

---

## Outreach (Post-Publish)

- [ ] 5 qualified prospects identified (from post engagement, network, etc.)
- [ ] Personalized outreach sent to each:
  - [ ] Prospect 1: _______________ — Sent: ☐ Response: ☐
  - [ ] Prospect 2: _______________ — Sent: ☐ Response: ☐
  - [ ] Prospect 3: _______________ — Sent: ☐ Response: ☐
  - [ ] Prospect 4: _______________ — Sent: ☐ Response: ☐
  - [ ] Prospect 5: _______________ — Sent: ☐ Response: ☐
- [ ] Follow-up scheduled for non-responders (3 days)

---

## Metrics Tracking (First Week)

| Metric | Target | Actual | Date |
|--------|--------|--------|------|
| GitHub stars | 10+ | | |
| GitHub forks | 5+ | | |
| Twitter impressions | 500+ | | |
| LinkedIn views | 200+ | | |
| IndieHackers upvotes | 20+ | | |
| Demo video views | 100+ | | |
| Qualified leads | 5+ | | |
| Discovery calls booked | 2+ | | |

---

## Completion

- [ ] All primary channels posted
- [ ] At least 2 secondary channels posted
- [ ] 5 prospects contacted
- [ ] Metrics baseline recorded
- [ ] Next demo iteration planned (if applicable)

---

**Completed by:** _______________  
**Date:** _______________  
**Video:** _______________  
**Release:** _______________