---
name: python-refactor-verifier
description: "Deterministically verify highly constrained Python refactors where only function/method renames (plus all call sites) and newly added imports are permitted. Use when auditing a refactor, PR, Git commit range, or before/after trees for unauthorized code edits, changed comments, or missed renames."
---

# Python Refactor Verifier

Verify constrained refactors deterministically with the bundled scripts—never approve by visual inspection alone.

## Commands

- **Two directories**:
  ```bash
  python scripts/verify_refactor.py BEFORE_DIR AFTER_DIR [--json] [--verbose] [--ignore-rule RULE]...
  ```
- **Git revisions**:
  ```bash
  python scripts/verify_git_refactor.py BASE_REF HEAD_REF [--repo REPO_DIR] [--json] [--verbose] [--ignore-rule RULE]...
  ```

**Exit codes**: `0` = pass, `1` = policy violations, `2` = invocation or Git error.

## Workflow

1. Identify before/after directories or Git base/head refs (ask only if not inferable).
2. Run the matching verifier script (pass `--json` for CI/automation; `--ignore-rule` may be repeated).
3. Report violations grouped by file and rule with line numbers. Do not edit code unless asked.

## Enforced Policy

**Permitted**:
- Renaming existing functions/methods and updating all matching call sites/references consistently.
- Adding new `import` or `from ... import ...` statements.

**Rejected**:
- Adding/removing Python files, or removing/modifying existing imports.
- Any AST or function-body token change beyond permitted function renames (including statements, decorators, params, defaults, annotations, control flow, or unrelated variable/class/attribute renames).
- Any added, removed, or modified comments (including commenting/uncommenting code).
- Ambiguous, inconsistent, or colliding function rename mappings.

**Mechanism & known limitation**: Compares canonicalized ASTs (minus imports) plus normalized per-function tokens. Formatting edits inside functions pass only if tokenization is identical; comment changes always fail. Renames are matched by identifier text rather than scope binding—if an unrelated local variable in the same file shares the old/new function name, its rename can be masked.

## Output & Rules Reference

Text violations print as `[rule] path/to/file.py:start-end: detail`. JSON emits `{"ok": bool, "renames": {...}, "violations": [{"file", "rule", "detail", "line", "end_line"}]}`.

| Rule | Meaning |
|---|---|
| `function-count` | Functions added or removed |
| `function-structure` | Function nesting or order changed |
| `rename-consistency` | One function mapped to multiple names |
| `rename-collision` | Multiple functions mapped to the same name |
| `ast-change` | Code changed beyond renames and added imports |
| `function-body` | Unpermitted token change inside a function |
| `comments` | Comment tokens added, removed, or modified |
| `imports` | Existing imports removed or modified |
| `file-added` | Python file added |
| `file-removed` | Python file removed |
| `parse` | Syntax or encoding error |
