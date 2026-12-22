# Progress Log — cc-work

## Current State (2026-12-22)

### Environment
- **Termux Android** (aarch64)
- Python 3.13.13, Node.js 24.17.0/26.3.1
- 71 Termux packages installed
- proot-distro Debian container (ffmpeg 8.1.2 works inside)

### Skills (21 installed)
- **Voice**: speech-to-text, transcription-automation (Whisper, no API keys)
- **Web Scraping**: requests + beautifulsoup4 (pure Python, no native deps)
- **Superpowers Suite** (15): brainstorming, writing-plans, executing-plans, TDD, debugging, git-worktrees, code-review, grill-me/grilling, research
- **Prompt**: enhance-prompt, prompt-engineering-patterns

### MCP Servers
- **Context7**: Live documentation for any library ✅ Connected
- **Filesystem**: Advanced file operations ✅ Connected

### CLAUDE.md Hierarchy
- **Global** (`~/.claude/CLAUDE.md`): Security gatekeeper — NEVER rules for secrets
- **Project** (`~/cc-work/CLAUDE.md`): Architecture + Termux-specific rules

### Hooks (deterministic enforcement)
- **PreToolUse**: Block secrets access (.env, secrets.json, SSH keys)
- **PostToolUse**: Run linters/formatters after edits
- **Stop**: Quality gates before turn ends

### Development Workflow
1. One task per chat — `/clear` between tasks
2. Use skills for reusable expertise (<20% of conversations)
3. Use hooks for deterministic enforcement (never rely on suggestions alone)
4. LSP for semantic code navigation (v2.0.74+)
5. Single-purpose chats only — avoid mixing topics

### Pending
- Set up full voice conversation loop (currently blocked: no mic capture, no TTS playback on Termux)
- Complete web scraping pipeline automation