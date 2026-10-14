# ai_supplements Package

Copies of the repo's root-level utility scripts. The package exposes no importable API or entry points; run the scripts from the repo root.

## Modules

Each module is a byte-identical copy of a root script (underscores instead of hyphens):

- `schema_check.py` - Check Python files for drift against their `schema.sql` (one `claude -p` call per file); takes file arguments
- `schema_fix.py` - Same check, but edits each file to fix the drift; run on a clean git tree
- `claude_sync.py` - Sync `~/.claude` ↔ repo (`push`, `pull`, `auto`, `status`) and `remote-push <host>` to another machine over SSH; options include `--dry-run`, `--backup`, `--force`, `--port`, `--identity`. See `CLAUDE_SYNC_README.md`
- `smart_approve.py` - Claude Code PreToolUse hook: splits compound bash commands and checks each part against the allow/deny patterns in `~/.claude/settings.json`
- `validate.py` - Verify that a reorganized Python file differs from the original only by moved top-level functions (`validate_patched.py` at the root)

## Running the Scripts

From the repo root, use `uv run` so each script's inline dependencies are installed (`claude-sync.py` needs `rich`, which `uv sync` does not install):

```bash
uv run schema-check-batch.py src/file.py
uv run claude-sync.py status
```

## Using via Task Runner

```bash
task check             # schema-check-batch.py (needs file args; see note)
task fix               # schema-fix-batch.py (needs file args; see note)
task claude-sync-push  # Back up ~/.claude to the repo
task claude-sync-pull  # Restore the repo to ~/.claude
```

`check` and `fix` run the batch scripts with no file arguments, which prints usage and exits 1; run the scripts directly with file paths instead.

Not every utility has a task: `smart-approve.py`, `validate_patched.py` and `remote-push` do not. See `Taskfile.yml` for the full list.
