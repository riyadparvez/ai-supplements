---
name: bash-defensive-patterns
description: "Defensive Bash patterns for reliable, fault-tolerant shell scripts: strict mode, cleanup traps, quoting, arrays, argument parsing, atomic file writes, signal handling, and dry-run support. Use when writing or auditing production shell scripts or CI scripts."
---

# Bash Defensive Patterns

Write fault-tolerant, shellcheck-clean Bash scripts that fail fast, clean up reliably, and handle whitespace/special characters safely.

## 1. Strict Mode & Cleanup Traps

Start every Bash script with strict mode and safe temp cleanup (never overwrite the system `TMPDIR` variable):

```bash
#!/usr/bin/env bash
set -Eeuo pipefail

WORK_DIR=""
cleanup() {
    [[ -n "${WORK_DIR:-}" ]] && rm -rf -- "$WORK_DIR"
}
trap cleanup EXIT
trap 'printf "ERROR: line %d (exit %d)\n" "$LINENO" "$?" >&2' ERR

WORK_DIR="$(mktemp -d)"
```

- `-E`: inherit `ERR` trap in functions/subshells · `-e`: exit on non-zero · `-u`: error on unset vars · `-o pipefail`: fail if any pipeline stage fails.
- Resolve script location safely: `SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"`.

## 2. Quoting, Conditionals, Arrays & Paths

- **Always quote expansions**: `"$var"`, `"${arr[@]}"`. Use `--` before variable paths (`rm -rf -- "$dir"`, `mv -- "$src" "$dst"`).
- **Required vars / defaults**: `: "${REQUIRED_VAR:?REQUIRED_VAR must be set}"`, `"${OPT_VAR:-default}"`.
- **Conditionals**: Use `[[ ... ]]` in Bash (no word splitting/globbing), `[ ... ]` only for POSIX `sh`.
- **Null-safe file loops**: Never parse `ls` or unquoted `find`:
  ```bash
  while IFS= read -r -d '' file; do
      process "$file"
  done < <(find "$input_dir" -maxdepth 1 -type f -print0)
  ```
- **Arrays**: On Bash 4+, read lines with `mapfile -t lines < <(cmd)`. For empty-array safety under `set -u` on Bash 3.2 (macOS `/bin/bash`), guard with `(( ${#arr[@]} > 0 ))` or `${arr[@]+"${arr[@]}"}`.
- **Prefer `printf` over `echo`** (predictable with `-n`, `-e`, backslashes) and **`command -v` over `which`**.

## 3. Argument Parsing & Dependencies

Guard missing option values (`$# -ge 2`) so `set -u` produces a clear error instead of `unbound variable`:

```bash
VERBOSE=false; DRY_RUN=false; OUTPUT_FILE=""
usage() { printf 'Usage: %s [-v] [-d] -o FILE\n' "$0" >&2; exit "${1:-0}"; }

while [[ $# -gt 0 ]]; do
    case "$1" in
        -v|--verbose) VERBOSE=true; shift ;;
        -d|--dry-run) DRY_RUN=true; shift ;;
        -o|--output)
            [[ $# -ge 2 ]] || { printf 'ERROR: %s requires a value\n' "$1" >&2; usage 1; }
            OUTPUT_FILE="$2"; shift 2 ;;
        -h|--help) usage 0 ;;
        --) shift; break ;;
        *) printf 'ERROR: unknown option: %s\n' "$1" >&2; usage 1 ;;
    esac
done
[[ -n "$OUTPUT_FILE" ]] || { printf 'ERROR: -o/--output required\n' >&2; usage 1; }
```

Check dependencies upfront:
```bash
check_deps() {
    local -a missing=()
    for cmd in "$@"; do command -v "$cmd" >/dev/null 2>&1 || missing+=("$cmd"); done
    (( ${#missing[@]} == 0 )) || { printf 'ERROR: missing commands: %s\n' "${missing[*]}" >&2; return 1; }
}
```

## 4. Atomic File Writes, Idempotency & Dry-Run

- **Atomic write** (create temp file in the **same directory** as `$target` so `mv` is an atomic same-filesystem rename; never `local -r` before assignment):
  ```bash
  atomic_write() {
      local target="$1" dir tmpfile
      dir="$(dirname -- "$target")"
      tmpfile="$(mktemp "${dir}/.tmp.XXXXXX")" || return 1
      if cat > "$tmpfile"; then
          mv -- "$tmpfile" "$target"
      else
          rm -f -- "$tmpfile"; return 1
      fi
  }
  ```
- **Idempotency**: Check target state first (`mkdir -p -- "$dir"`, `[[ -f "$cfg" ]] || ...`) so re-runs converge cleanly.
- **Dry-run wrapper**:
  ```bash
  run_cmd() {
      if [[ "${DRY_RUN:-false}" == "true" ]]; then
          printf '[DRY RUN]'; printf ' %q' "$@"; printf '\n' >&2; return 0
      fi
      "$@"
  }
  ```

## 5. Logging & Background Process Cleanup

```bash
log() { printf '[%s] %s: %s\n' "$(date +'%Y-%m-%d %H:%M:%S')" "$1" "${*:2}" >&2; }

PIDS=()
stop_children() {
    (( ${#PIDS[@]} == 0 )) && return 0
    for pid in "${PIDS[@]}"; do kill -TERM "$pid" 2>/dev/null || true; done
    for pid in "${PIDS[@]}"; do wait "$pid" 2>/dev/null || true; done
}
trap stop_children TERM INT
```

## Verification

Run `shellcheck <script>` (and `bash -n <script>` for syntax) before finalizing any script.
