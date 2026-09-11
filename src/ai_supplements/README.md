# ai_supplements Package

Core utilities and modules for Claude Code skills, agents, workflows, and related tools.

## Modules

- `schema_check.py` - Validate skills/agents/workflows schema
- `schema_fix.py` - Auto-fix schema issues
- `claude_sync.py` - Sync ~/.claude configuration between repo and local machine
- `smart_approve.py` - Smart approval utilities
- `validate.py` - Validation utilities

## Using the Package

The package is organized in the uv-recommended `src/` layout. To use utilities:

1. **Sync dependencies**: `uv sync`
2. **Run utilities**: `python <script-name>`

Example:
```bash
uv sync
python schema-check-batch.py src/file.py
python claude-sync.py status
```

## Using via Task Runner

All utilities are also available through the Taskfile:

```bash
task check           # Validate schema
task fix             # Auto-fix schema
task claude-sync-push  # Push changes to ~/.claude
```

See `Taskfile.yml` in the project root for all available tasks.
