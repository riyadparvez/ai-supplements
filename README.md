# ai-supplements

Personal Claude Code plugin, specialist agents, reusable skills, and sync/utility scripts.

## Layout

- `skills/` — Modular skill guides (`SKILL.md` directories + standalone rules)
- `agents/` — Specialist agent prompts (`code-reviewer`, `self-reviewer`, `python-pro`, `database-optimizer`, `docker-expert`)
- `claude/` — Version-controlled backup of `~/.claude` managed by [claude-sync.py](claude-sync.py) (see [CLAUDE_SYNC_README.md](CLAUDE_SYNC_README.md))
- `src/ai_supplements/` — Package copies of root utility scripts (see [src/ai_supplements/README.md](src/ai_supplements/README.md))
- `CLAUDE.md` — Shared coding behavior guidelines
- `Taskfile.yml` — `task` shortcuts for sync and validation

## External Tools

- https://github.com/jarrodwatts/claude-hud
- https://github.com/sirmalloc/ccstatusline
- https://github.com/ryoppippi/ccusage
