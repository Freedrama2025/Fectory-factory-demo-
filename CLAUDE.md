# Project CLAUDE.md — Architecture & Team Rules

## Project Identity
- Name: cc-work (Termux Android development workspace)
- Type: Python/Node.js project with skills.sh ecosystem
- Platform: Termux Android (aarch64), proot-distro Debian container

## Required Files (Scaffolding)
- `.env` (never commit)
- `.env.example` (template)
- `.gitignore` (must include: .env*, node_modules/, dist/, __pycache__/, *.pyc)
- `CLAUDE.md` (this file)
- `pyproject.toml` / `package.json` as appropriate

## Required Structure
```
cc-work/
├── src/
├── tests/
├── docs/
├── .claude/
│   ├── skills/
│   └── settings.local.json
├── scripts/
└── scrape.py (web scraping pipeline)
```

## Architecture Rules
- Python: Use `requests` + `beautifulsoup4` for scraping (pure Python, no native deps)
- Node: Use `npx skills` for skill management
- Audio: Use `proot-distro login debian -- ffmpeg` (ffmpeg not in Termux PATH)
- Transcription: Use `transcription-automation` skill (local Whisper, no API keys)
- Voice input: Wispr Flow app → text in Termux
- No live microphone capture, no TTS playback on Termux

## MCP Servers Configured
- Context7: Live documentation for any library
- GitHub: PRs, issues, CI/CD (with 18 skills via --features=skills)
- Filesystem: Advanced file operations

## Skills Installed (21)
- Voice: speech-to-text, transcription-automation, elevenlabs-tts
- Web: freeunlimited-websearch (blocked deps)
- Superpowers (15): brainstorming, writing-plans, executing-plans, TDD, debugging, git-worktrees, code-review, grill-me, grilling, research, etc.
- Prompt: enhance-prompt, prompt-engineering-patterns

## Hooks Configured
- PreToolUse: Block secrets access (.env, secrets.json, SSH keys)
- PostToolUse: Run linters/formatters after edits
- Stop: Quality gates before turn ends

## Development Workflow
1. One task per chat — `/clear` between tasks
2. Use skills for reusable expertise (<20% conversations)
3. Use hooks for deterministic enforcement (never suggestions)
4. LSP for semantic code navigation (v2.0.74+)