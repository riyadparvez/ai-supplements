# Claude Configuration Backup & Sync

Backs up and syncs your entire `~/.claude` directory to version control. All your Claude Code configuration (keybindings, settings, agents, rules, skills, commands, workflows) are tracked in git under the repo's `claude/` directory.

## Safety First

**This script only overwrites files—it NEVER deletes anything.** All files, directories, and custom content are preserved on both sides. It's a safe backup mechanism.

## Backup Structure

Files from `~/.claude` are backed up to `claude/` in the repo, kept apart from the repo's own `CLAUDE.md`, `skills/` and `agents/`:

```
repo/claude/
├── keybindings.json       (from ~/.claude/keybindings.json)
├── settings.json          (from ~/.claude/settings.json)
├── settings.local.json    (from ~/.claude/settings.local.json)
├── CLAUDE.md              (from ~/.claude/CLAUDE.md)
├── AGENTS.md              (from ~/.claude/AGENTS.md)
├── hooks.json             (from ~/.claude/hooks.json)
├── launch.json            (from ~/.claude/launch.json)
├── agents/                (from ~/.claude/agents/)
├── rules/                 (from ~/.claude/rules/)
├── skills/                (from ~/.claude/skills/)
├── commands/              (from ~/.claude/commands/)
└── workflows/             (from ~/.claude/workflows/)
```

**All Claude Code configuration backed up in one place.**

## Usage

```bash
# Show current backup status
uv run claude-sync.py status

# Backup ~/.claude → repo (what you have locally)
uv run claude-sync.py push

# Restore repo → ~/.claude (restore from backup)
uv run claude-sync.py pull

# Auto-sync (detects newer side, fails on conflicts)
uv run claude-sync.py auto

# Preview before syncing
uv run claude-sync.py push --dry-run
uv run claude-sync.py pull --dry-run

# With backups (copies overwritten files to ~/.claude-sync-backups/)
uv run claude-sync.py push --backup
uv run claude-sync.py pull --backup

# Push ~/.claude → another machine's ~/.claude over SSH (rsync, push-only)
uv run claude-sync.py remote-push user@remote-host
uv run claude-sync.py remote-push user@remote-host --port 2222 --identity ~/.ssh/id_ed25519
uv run claude-sync.py remote-push user@remote-host --dry-run

# Or use a name from REMOTE_HOSTS in claude-sync.py instead of the full user@host
uv run claude-sync.py remote-push work
```

`remote-push` requires `rsync` and `ssh` on this machine and syncs the same
files/dirs as `push`/`pull` (see Backup Structure above), using `rsync
--update` so it never overwrites a newer file on the remote side and never
deletes anything there. It does not touch git or the local repo.

## Safety Guarantees

- **No deletions**: Files are only copied/overwritten, never deleted
- **Skills preserved**: Custom skills in `~/.claude/skills/` are always kept
- **Commands preserved**: Custom commands in `~/.claude/commands/` are always kept
- **Workflows preserved**: Custom workflows in `~/.claude/workflows/` are always kept
- **Hooks config preserved**: `hooks.json` is synced; a `~/.claude/hooks/` directory is not
- **Backups optional**: Use `--backup` to create timestamped backups before overwrites
- **Dry-run first**: Always preview with `--dry-run` before syncing

## Typical Workflow

### First Time: Back Up Your Current Setup
```bash
uv run claude-sync.py status     # Compare top-level files; directories only show if they exist
uv run claude-sync.py push --dry-run  # Preview what would be backed up
uv run claude-sync.py push       # Back up ~/.claude to repo
git log --oneline                 # Verify commit
```

### Regular: Keep Backup Updated
```bash
# After making changes to your Claude Code config:
uv run claude-sync.py push       # Back up changes to repo
git push                          # Push to remote
```

### On a New Machine: Restore Your Setup
```bash
git clone <your-repo>
cd ai-supplements
uv run claude-sync.py pull       # Restore ~/.claude from backup
# Restart Claude Code for changes to take effect
```

### Using with Cron: Automatic Backups
```bash
# Edit crontab
crontab -e

# Add (backs up every 6 hours):
0 */6 * * * cd /path/to/ai-supplements && uv run claude-sync.py push >> ~/.claude-sync.log 2>&1
```

## How It Works

1. **Status detection**: Compares modification times of the top-level files in both locations. For directories, `status` only reports whether `~/.claude/<dir>` exists (use `push --dry-run` to see per-file changes). It also creates the synced directories in the repo if missing.
2. **Sync direction**:
   - `push`: Newer files in ~/.claude → repo
   - `pull`: Newer files in repo → ~/.claude
   - `auto`: Compares mtimes, pushes if ~/.claude newer, pulls if repo newer
3. **Git integration**: `push` (and `auto` when it pushes) stages and commits *only* the files it synced with the message `Backup: sync ~/.claude to repo` — unrelated work in the repo is left alone. `pull` and `remote-push` never run git.
4. **Backups**: Optional `--backup` flag copies each file it is about to overwrite into `~/.claude-sync-backups/<timestamp>/`, outside both synced trees
5. **Exclusions**: Inside the synced directories, never copies `.git`, `__pycache__`, `.DS_Store`, `.ruff_cache`, `.mypy_cache`, `.pytest_cache`, `node_modules`, or files ending in `.pyc`, `.pyo`, `.swp`, `.swo`, `.orig`, `.bak` (and legacy `*.backup_*` files). Top-level files are always copied.

## Conflict Handling

If both sides have newer files (unlikely in a backup scenario):
- `push` and `pull` always work (one direction)
- `auto` fails and asks you to choose direction or use `--force`

Example: If you edited settings locally AND in the repo:
```bash
uv run claude-sync.py auto --force  # Force push local changes to repo
```

## Troubleshooting

**"File not found" errors**
- Script looks for files in `~/.claude` and in `claude/` next to `claude-sync.py`
- The synced directories (`agents`, `rules`, `skills`, `commands`, `workflows`) are created automatically under `claude/`

**Git commit fails**
- Check git config: `git config user.email`
- Ensure repo is initialized: `git init`

**Settings not taking effect**
- Some settings require restarting Claude Code
- Check console for errors: `git log --oneline`

**Restore a backup**
```bash
# Backups mirror the original layout under a per-run timestamp:
#   ~/.claude-sync-backups/YYYYMMDD_HHMMSS/home/<path>   (overwritten by pull)
#   ~/.claude-sync-backups/YYYYMMDD_HHMMSS/repo/<path>   (overwritten by push)
cp ~/.claude-sync-backups/20260714_150000/home/settings.json ~/.claude/settings.json
```

## Integration with CLAUDE.md

This script respects your project's CLAUDE.md guidelines:
- **Simplicity**: Minimal dependencies (`rich`, declared inline in the script and installed by `uv run`; plus `git`, and `rsync`/`ssh` for `remote-push`)
- **Surgical changes**: Only touches configured files/dirs
- **Goal-driven**: Clear success criteria (status shows what changed)

## Files Created

- `claude-sync.py` - Main sync script
- Synced files and directories are written under `claude/` (see Backup Structure)
- `push` commits with the message `Backup: sync ~/.claude to repo`
