# Claude Configuration Backup & Sync

`claude-sync.py` syncs `~/.claude` to/from `claude/` in this repo (kept separate from the repo's own `CLAUDE.md`, `skills/`, and `agents/`), and can push `~/.claude` to a remote host over SSH.

**Overwrite-only:** never deletes files on either side. Requires Python 3.13+ (`uv run` installs `rich` automatically); `remote-push` also requires `rsync` and `ssh`.

## Synced Paths

- **Files:** `keybindings.json`, `settings.json`, `settings.local.json`, `CLAUDE.md`, `AGENTS.md`, `hooks.json`, `launch.json`
- **Directories:** `agents/`, `rules/`, `skills/`, `commands/`, `workflows/` (created under `claude/` automatically; `~/.claude/hooks/` is not synced)
- **Excluded inside synced dirs:** `.git`, `.DS_Store`, `__pycache__`, `.ruff_cache`, `.mypy_cache`, `.pytest_cache`, `node_modules`, `*.pyc`, `*.pyo`, `*.swp`, `*.swo`, `*.orig`, `*.bak`, `*.backup_*`

## Commands

```bash
uv run claude-sync.py status                      # Compare top-level file mtimes; check if dirs exist
uv run claude-sync.py push [--dry-run] [--backup] # ~/.claude → claude/ (stages & commits synced files only)
uv run claude-sync.py pull [--dry-run] [--backup] # claude/ → ~/.claude (no git ops)
uv run claude-sync.py auto [--dry-run] [--backup] [--force] # Newer side wins; fails on conflict unless --force (pushes)
uv run claude-sync.py remote-push <user@host|alias> [--port N] [--identity PATH] [--dry-run]
```

Aliases for `remote-push` can be defined in `REMOTE_HOSTS` inside `claude-sync.py`.

## Behavior

- **Direction & mtimes:** `push`/`pull` copy missing or newer files by mtime. `status` compares top-level file mtimes and only checks directory existence (use `push --dry-run` for per-file dir changes).
- **Git commits:** `push` (and `auto` when pushing) stages and commits only the files it synced with `Backup: sync ~/.claude to repo`, leaving unrelated repo changes untouched. `pull` and `remote-push` never run git.
- **Remote push:** runs `ssh -o BatchMode=yes` to create remote dirs, then `rsync -az --update` so newer remote files are preserved and nothing is deleted. Does not touch git or local `claude/`.
- **Backups (`--backup`):** copies overwritten files outside both trees to `~/.claude-sync-backups/<YYYYMMDD_HHMMSS>/{home,repo}/<relpath>`.

## Common Workflows

```bash
# Back up local changes
uv run claude-sync.py push --dry-run
uv run claude-sync.py push && git push

# Restore on a new machine (restart Claude Code afterward)
uv run claude-sync.py pull

# Restore an overwritten file from backup
cp ~/.claude-sync-backups/20260714_150000/home/settings.json ~/.claude/settings.json

# Cron (every 6 hours)
0 */6 * * * cd /path/to/ai-supplements && uv run claude-sync.py push >> ~/.claude-sync.log 2>&1
```

## Troubleshooting

- **Conflict in `auto`:** both sides have newer files — run `push`, `pull`, or `auto --force` (forces push).
- **Git commit fails:** verify `git config user.email` and that the repo is initialized.
- **Changes not active:** restart Claude Code after `pull`.
