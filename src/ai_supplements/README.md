# `ai_supplements` Package

Package mirror of the repo's utility scripts. Exposes no public Python API or console entry points; invoke scripts directly from the repo root.

## Modules

| Module | Root counterpart | Purpose |
|---|---|---|
| `schema_check.py` | `schema-check-batch.py` (identical) | Check Python files for `schema.sql` drift (one `claude -p` call per file) |
| `schema_fix.py` | `schema-fix-batch.py` (identical) | Check and edit Python files to fix `schema.sql` drift; run on a clean git tree |
| `claude_sync.py` | `claude-sync.py` (identical) | Sync `~/.claude` ↔ `claude/` and `remote-push` over SSH (see `CLAUDE_SYNC_README.md`) |
| `validate.py` | `validate_patched.py` (identical) | Verify a reorganized Python file only moved top-level functions |
| `smart_approve.py` | *(package-only)* | Claude Code `PreToolUse` hook: splits compound Bash commands and checks merged allow/deny patterns |

## Usage

Run from the repo root with `uv run` (`pyproject.toml` includes `rich`, and `claude-sync.py` also declares inline script metadata):

```bash
uv run schema-check-batch.py path/to/file.py
uv run schema-fix-batch.py path/to/file.py
uv run claude-sync.py status
uv run python validate_patched.py before.py after.py
```

## Taskfile Shortcuts

See `Taskfile.yml` for all tasks (`task --list`):
- `task claude-sync-status`, `claude-sync-push`, `claude-sync-pull`, `claude-sync-auto`, `claude-sync-dry-run`, `claude-sync-push-dry-run`
- `task check` / `task fix` invoke the batch scripts with no file arguments (printing usage and exiting 1); run those scripts directly with file paths instead.
- `smart_approve.py`, `validate_patched.py`, and `claude-sync.py remote-push` have no Taskfile targets.
