#!/usr/bin/env python3
# /// script
# requires-python = ">=3.13"
# dependencies = ["rich>=13.0.0"]
# ///
"""
Bidirectional sync for ~/.claude configuration files to/from git repo.

SAFETY: Only overwrites files, never deletes anything. All files are preserved.

Syncs:
- keybindings.json
- settings.json, settings.local.json
- CLAUDE.md, AGENTS.md
- hooks.json, launch.json
- agents/ directory (custom agents)
- rules/ directory (custom rules)
- skills/ directory (custom skills)
- commands/ directory (custom commands)
- workflows/ directory (custom workflows)

Usage:
  python claude-sync.py [status|push|pull|auto] [--backup] [--dry-run] [--force]
  python claude-sync.py remote-push <host> [--port N] [--identity path] [--dry-run]

Commands:
  status       - Show what would be synced
  push         - Sync ~/.claude → repo (overwrite only)
  pull         - Sync repo → ~/.claude (overwrite only)
  auto         - Auto-detect direction (latest modtime wins)
  remote-push  - Sync ~/.claude → a remote machine's ~/.claude over SSH (rsync, overwrite only)

Options:
  --dry-run  - Show what would change without making changes
  --backup   - Create timestamped backups before overwriting
  --force    - Force push in auto mode (ignore conflicts)
  --port     - SSH port (remote-push only)
  --identity - SSH identity file, i.e. -i (remote-push only)

remote-push <host> accepts either a raw SSH target ("user@hostname") or a
name defined in the REMOTE_HOSTS dict below.
"""

import argparse
import shlex
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional

from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.syntax import Syntax

console = Console()

# Configuration
CLAUDE_HOME = Path.home() / ".claude"
SYNC_CONFIG = {
    "files": [
        "keybindings.json",
        "settings.json",
        "settings.local.json",
        "CLAUDE.md",
        "AGENTS.md",
        "hooks.json",
        "launch.json",
    ],
    "dirs": ["agents", "rules", "skills", "commands", "workflows"],
}

# Named remote targets for `remote-push`, e.g. {"work": "riyad@work-mac.local"}.
# `remote-push` also accepts a raw "user@host" target directly on the command line.
REMOTE_HOSTS: dict[str, str] = {}

# Never copied in either direction (build junk, VCS metadata, editor/backup files)
EXCLUDE_NAMES = {
    ".git",
    ".DS_Store",
    "__pycache__",
    ".ruff_cache",
    ".mypy_cache",
    ".pytest_cache",
    "node_modules",
}
EXCLUDE_SUFFIXES = {".pyc", ".pyo", ".swp", ".swo", ".orig", ".bak"}

# Auto-detect repo root (where this script lives)
SCRIPT_DIR = Path(__file__).parent
REPO_ROOT = SCRIPT_DIR
# Kept separate from the repo root so the project's own CLAUDE.md, skills/ and agents/ are never synced
SYNC_DIR = REPO_ROOT / "claude"

# Backups live outside both synced trees so they are never synced or committed
BACKUP_ROOT = Path.home() / ".claude-sync-backups"
RUN_TIMESTAMP = datetime.now().strftime("%Y%m%d_%H%M%S")

# Global flags
DRY_RUN = False

def ensure_sync_dir():
    """Create sync directory if it doesn't exist."""
    SYNC_DIR.mkdir(exist_ok=True)
    for d in SYNC_CONFIG["dirs"]:
        (SYNC_DIR / d).mkdir(exist_ok=True)

def is_excluded(rel_path: Path) -> bool:
    """Check if a path inside a synced directory should be skipped."""
    if any(part in EXCLUDE_NAMES for part in rel_path.parts):
        return True
    if rel_path.suffix in EXCLUDE_SUFFIXES:
        return True
    # Legacy backups written into the synced tree by older versions of this script
    return ".backup_" in rel_path.name

def backup_file(path: Path) -> Optional[Path]:
    """Copy a file into a timestamped backup tree outside the synced directories."""
    if not path.exists():
        return None

    for root, label in ((CLAUDE_HOME, "home"), (SYNC_DIR, "repo")):
        try:
            rel = path.relative_to(root)
            break
        except ValueError:
            continue
    else:
        label, rel = "other", Path(path.name)

    backup = BACKUP_ROOT / RUN_TIMESTAMP / label / rel
    backup.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(path, backup)
    console.print(f"  [dim]Backed up:[/] {label}/{rel}")
    return backup

def get_mtime(path: Path) -> float:
    """Get modification time, return 0 if doesn't exist."""
    return path.stat().st_mtime if path.exists() else 0

def is_newer(src: Path, dst: Path) -> bool:
    """Check if src is newer than dst."""
    return get_mtime(src) > get_mtime(dst)

def sync_file(src: Path, dst: Path, backup: bool = False, direction: str = "->") -> Optional[Path]:
    """Sync single file (copy/overwrite only, no deletions). Return dst if changed."""
    if not src.exists():
        # Source doesn't exist - skip (never delete destination)
        return None

    if not dst.exists() or is_newer(src, dst):
        dir_color = "yellow" if direction == "->" else "cyan"
        console.print(f"  [green]Sync:[/] {src.name} [{dir_color}]{direction}[/] {dst.relative_to(dst.parent.parent)}")
        if not DRY_RUN:
            if dst.exists() and backup:
                backup_file(dst)
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
        return dst

    return None

def sync_dir(src: Path, dst: Path, backup: bool = False, direction: str = "->") -> list[Path]:
    """Sync directory recursively (copy/overwrite only, no deletions). Return destinations written."""
    changed: list[Path] = []
    if not src.exists():
        return changed

    if not DRY_RUN:
        dst.mkdir(parents=True, exist_ok=True)

    # Sync files in src → dst (copy/overwrite only, never delete)
    for src_file in src.rglob("*"):
        if not src_file.is_file():
            continue
        rel_path = src_file.relative_to(src)
        if is_excluded(rel_path):
            continue
        synced = sync_file(src_file, dst / rel_path, backup, direction)
        if synced:
            changed.append(synced)

    return changed

def status() -> None:
    """Show sync status."""
    ensure_sync_dir()
    console.print("\n📋 [bold cyan]Claude Configuration Sync Status[/]\n")
    console.print(f"  [dim]~/.claude:[/]  {CLAUDE_HOME}")
    console.print(f"  [dim]Repo backup:[/] {SYNC_DIR}\n")

    # Files table
    table = Table(title="Files", show_header=True, header_style="bold magenta")
    table.add_column("File", style="cyan")
    table.add_column("Status", justify="center")
    table.add_column("Direction", style="yellow")

    for fname in SYNC_CONFIG["files"]:
        claude_file = CLAUDE_HOME / fname
        repo_file = SYNC_DIR / fname
        status_str = "✓ exists" if claude_file.exists() else "✗ missing"
        status_color = "green" if claude_file.exists() else "red"

        mtime_diff = get_mtime(claude_file) - get_mtime(repo_file)
        if mtime_diff > 0:
            direction = "[yellow]→[/] (newer in ~/.claude)"
        elif mtime_diff < 0:
            direction = "[cyan]←[/] (newer in repo)"
        else:
            direction = "[green]=[/] (synced)"

        table.add_row(fname, f"[{status_color}]{status_str}[/]", direction)

    console.print(table)

    # Directories
    console.print("\n[bold magenta]Directories[/]")
    for dname in SYNC_CONFIG["dirs"]:
        claude_dir = CLAUDE_HOME / dname
        status_str = "[green]✓[/]" if claude_dir.exists() else "[red]✗[/]"
        console.print(f"  {status_str} [cyan]{dname}/[/]")

def push(backup: bool = False, force: bool = False) -> None:
    """Sync ~/.claude → repo claude/."""
    ensure_sync_dir()
    dry_tag = "[bold red][DRY-RUN][/] " if DRY_RUN else ""
    console.print(f"\n{dry_tag}📤 [bold yellow]Backing up ~/.claude → repo[/]\n")

    changed: list[Path] = []

    for fname in SYNC_CONFIG["files"]:
        synced = sync_file(CLAUDE_HOME / fname, SYNC_DIR / fname, backup, "->")
        if synced:
            changed.append(synced)

    for dname in SYNC_CONFIG["dirs"]:
        changed.extend(sync_dir(CLAUDE_HOME / dname, SYNC_DIR / dname, backup, "->"))

    if changed:
        git_commit("Backup: sync ~/.claude to repo", changed)
        console.print(f"\n[bold green]✅ Backup complete[/]")
    else:
        console.print("\n[bold cyan]✓ Already synced[/]")

def pull(backup: bool = False, force: bool = False) -> None:
    """Sync repo claude/ → ~/.claude."""
    ensure_sync_dir()
    dry_tag = "[bold red][DRY-RUN][/] " if DRY_RUN else ""
    console.print(f"\n{dry_tag}📥 [bold cyan]Restoring repo backup → ~/.claude[/]\n")

    changed: list[Path] = []

    for fname in SYNC_CONFIG["files"]:
        synced = sync_file(SYNC_DIR / fname, CLAUDE_HOME / fname, backup, "<-")
        if synced:
            changed.append(synced)

    for dname in SYNC_CONFIG["dirs"]:
        changed.extend(sync_dir(SYNC_DIR / dname, CLAUDE_HOME / dname, backup, "<-"))

    if changed:
        console.print(f"\n[bold green]✅ Pull complete[/]")
        if not DRY_RUN:
            console.print("[dim]Restart Claude Code for changes to take effect.[/]")
    else:
        console.print("\n[bold cyan]✓ Already synced[/]")

def auto_sync(backup: bool = False, force: bool = False) -> None:
    """Auto-detect direction based on modification times."""
    ensure_sync_dir()
    dry_tag = "[bold red][DRY-RUN][/] " if DRY_RUN else ""
    console.print(f"\n{dry_tag}🔄 [bold magenta]Auto-syncing (latest modtime wins)[/]\n")

    # Check which direction has newer files
    claude_newer = False
    repo_newer = False

    for fname in SYNC_CONFIG["files"]:
        claude_file = CLAUDE_HOME / fname
        repo_file = SYNC_DIR / fname
        if get_mtime(claude_file) > get_mtime(repo_file):
            claude_newer = True
        elif get_mtime(repo_file) > get_mtime(claude_file):
            repo_newer = True

    # Also check directories for mtime changes
    for dname in SYNC_CONFIG["dirs"]:
        claude_dir = CLAUDE_HOME / dname
        repo_dir = SYNC_DIR / dname
        if claude_dir.exists():
            for claude_file in claude_dir.rglob("*"):
                if claude_file.is_file():
                    rel_path = claude_file.relative_to(claude_dir)
                    if is_excluded(rel_path):
                        continue
                    repo_file = repo_dir / rel_path
                    if get_mtime(claude_file) > get_mtime(repo_file):
                        claude_newer = True
                        break
        if repo_dir.exists():
            for repo_file in repo_dir.rglob("*"):
                if repo_file.is_file():
                    rel_path = repo_file.relative_to(repo_dir)
                    if is_excluded(rel_path):
                        continue
                    claude_file = claude_dir / rel_path
                    if get_mtime(repo_file) > get_mtime(claude_file):
                        repo_newer = True
                        break

    if claude_newer and not repo_newer:
        console.print("[yellow]→[/] Detected changes in ~/.claude, pushing...\n")
        push(backup)
    elif repo_newer and not claude_newer:
        console.print("[cyan]←[/] Detected changes in repo, pulling...\n")
        pull(backup)
    elif claude_newer and repo_newer:
        if force:
            console.print("[bold yellow]⚠️  Conflict:[/] both sides have newer files")
            console.print("[bold yellow]--force[/] used, pushing ~/.claude...\n")
            push(backup)
        else:
            console.print("\n[bold red]⚠️  Conflict:[/] both sides have newer files")
            console.print("[yellow]Run with[/] [bold cyan]--force[/] [yellow]to push, or manually resolve[/]")
            sys.exit(1)
    else:
        console.print("[bold green]✓[/] Both sides already synced")

def remote_push(host: str, port: Optional[int] = None, identity: Optional[str] = None) -> None:
    """Sync ~/.claude → a remote machine's ~/.claude over SSH (rsync, overwrite only)."""
    target = REMOTE_HOSTS.get(host, host)
    if target.startswith("-") or (identity and identity.startswith("-")):
        console.print("[bold red]✗ Invalid argument:[/] host/identity may not start with '-'")
        sys.exit(1)
    if not shutil.which("rsync") or not shutil.which("ssh"):
        console.print("[bold red]✗ This command requires both 'rsync' and 'ssh' on PATH.[/]")
        sys.exit(1)

    remote_home = "~/.claude"

    ssh_opts: list[str] = []
    if port:
        ssh_opts += ["-p", str(port)]
    if identity:
        ssh_opts += ["-i", identity]
    # rsync's -e splits on its own quoting rules (single/double quotes), not the shell's;
    # shlex.quote's single-quote output happens to satisfy both for these simple values.
    ssh_cmd_str = "ssh" + ("".join(f" {shlex.quote(o)}" for o in ssh_opts) if ssh_opts else "")

    dry_tag = "[bold red][DRY-RUN][/] " if DRY_RUN else ""
    console.print(f"\n{dry_tag}📡 [bold yellow]Pushing ~/.claude → {target}:{remote_home} over SSH[/]\n")

    if not DRY_RUN:
        remote_dirs = " ".join(f"{remote_home}/{d}" for d in SYNC_CONFIG["dirs"])
        mkdir_result = subprocess.run(
            ["ssh", "-o", "BatchMode=yes", *ssh_opts, target, f"mkdir -p {remote_home} {remote_dirs}"],
            capture_output=True,
            text=True,
            timeout=15,
        )
        if mkdir_result.returncode != 0:
            console.print(f"[bold red]✗ Could not reach {target}:[/] {mkdir_result.stderr.strip()}")
            sys.exit(1)

    any_changes = False
    any_failures = False

    for fname in SYNC_CONFIG["files"]:
        src = CLAUDE_HOME / fname
        if not src.exists():
            continue
        cmd = ["rsync", "-az", "--update", "--stats", "-e", ssh_cmd_str]
        if DRY_RUN:
            cmd += ["--dry-run"]
        cmd += [str(src), f"{target}:{remote_home}/{fname}"]
        changed, ok = _run_rsync(cmd, fname)
        any_changes |= changed
        any_failures |= not ok

    for dname in SYNC_CONFIG["dirs"]:
        src = CLAUDE_HOME / dname
        if not src.exists():
            continue
        cmd = ["rsync", "-az", "--update", "--stats", "-e", ssh_cmd_str]
        for name in EXCLUDE_NAMES:
            cmd += ["--exclude", name]
        for suf in EXCLUDE_SUFFIXES:
            cmd += ["--exclude", f"*{suf}"]
        cmd += ["--exclude", "*.backup_*"]  # legacy in-tree backups, mirrors is_excluded()
        if DRY_RUN:
            cmd += ["--dry-run"]
        cmd += [f"{src}/", f"{target}:{remote_home}/{dname}/"]
        changed, ok = _run_rsync(cmd, f"{dname}/")
        any_changes |= changed
        any_failures |= not ok

    if any_failures:
        console.print("\n[bold red]❌ Remote push finished with errors[/]")
        sys.exit(1)
    elif any_changes:
        console.print(f"\n[bold green]✅ Remote push complete[/]")
    else:
        console.print("\n[bold cyan]✓ Already synced[/]")

def _run_rsync(cmd: list[str], label: str) -> tuple[bool, bool]:
    """Run one rsync invocation. Return (changed, ok)."""
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        console.print(f"  [bold red]✗ rsync failed for {label}:[/] {result.stderr.strip()}")
        return False, False

    transferred = 0
    for line in result.stdout.splitlines():
        if line.startswith("Number of files transferred:"):
            transferred = int(line.rsplit(":", 1)[1].strip())
            break

    if transferred:
        console.print(f"  [green]Sync:[/] {label} ({transferred} file(s))")
        return True, True
    return False, True

def git_commit(message: str, paths: list[Path]) -> bool:
    """Commit the synced files to git. Only `paths` are staged and committed."""
    if not paths:
        return False

    pathspec = sorted({str(p) for p in paths})

    if DRY_RUN:
        console.print(
            f"\n  [bold red][DRY-RUN][/] Would commit {len(pathspec)} file(s): {message}"
        )
        return True

    try:
        # Check if the synced files themselves have changes
        result = subprocess.run(
            ["git", "-C", str(REPO_ROOT), "status", "--porcelain", "--", *pathspec],
            capture_output=True,
            text=True,
            timeout=5,
        )
        if not result.stdout.strip():
            return False

        subprocess.run(
            ["git", "-C", str(REPO_ROOT), "add", "--", *pathspec],
            check=True,
            capture_output=True,
            timeout=5,
        )
        subprocess.run(
            ["git", "-C", str(REPO_ROOT), "commit", "-m", message, "--", *pathspec],
            check=True,
            capture_output=True,
            timeout=5,
        )
        console.print(f"\n  [dim]Committed:[/] {message}")
        return True
    except subprocess.CalledProcessError as e:
        console.print(f"  [bold red]✗ Git commit failed:[/] {e}")
        return False
    except Exception as e:
        console.print(f"  [bold red]✗ Git error:[/] {e}")
        return False

def main():
    global DRY_RUN

    parser = argparse.ArgumentParser(
        description="Bidirectional sync for ~/.claude configuration",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument(
        "command",
        nargs="?",
        default="status",
        choices=["status", "push", "pull", "auto", "remote-push"],
        help="Sync command",
    )
    parser.add_argument(
        "host",
        nargs="?",
        default=None,
        help="Remote SSH target (user@host) or a name from REMOTE_HOSTS; required for remote-push",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show what would change without making changes",
    )
    parser.add_argument(
        "--backup",
        action="store_true",
        help="Create timestamped backups before overwriting",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Force push in auto mode (ignore conflicts)",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=None,
        help="SSH port (remote-push only)",
    )
    parser.add_argument(
        "--identity",
        default=None,
        help="SSH identity file, i.e. -i (remote-push only)",
    )

    args = parser.parse_args()
    DRY_RUN = args.dry_run

    if args.command != "remote-push" and (args.host or args.port or args.identity):
        parser.error("host/--port/--identity are only valid with remote-push")

    try:
        if args.command == "status":
            status()
        elif args.command == "push":
            push(backup=args.backup)
        elif args.command == "pull":
            pull(backup=args.backup)
        elif args.command == "auto":
            auto_sync(backup=args.backup, force=args.force)
        elif args.command == "remote-push":
            if not args.host:
                parser.error("remote-push requires a host: python claude-sync.py remote-push <user@host>")
            remote_push(args.host, port=args.port, identity=args.identity)
    except KeyboardInterrupt:
        console.print("\n\n[bold red]Cancelled[/]")
        sys.exit(1)
    except Exception as e:
        console.print(f"\n[bold red]❌ Error:[/] {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
