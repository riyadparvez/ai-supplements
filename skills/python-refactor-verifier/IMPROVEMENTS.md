# Python Refactor Verifier — Changelog

Summary of enhancements made to `python-refactor-verifier`:

- **Line-number tracking (`scripts/verify_refactor.py`)**: Added `line`/`end_line` to `Violation` and `lineno`/`end_lineno` to `FunctionRecord`; included line ranges in both text (`file.py:10-15`) and JSON output.
- **Performance (`scripts/verify_refactor.py`)**: Replaced `ast.unparse()` + `ast.parse()` round-trips in `canonical_dump()` with `copy.deepcopy()`.
- **Python 3.9+ compatibility (`scripts/verify_refactor.py`)**: Removed `zip(..., strict=True)` (Python 3.10+ only).
- **CLI flags (`verify_refactor.py`, `verify_git_refactor.py`)**: Added repeatable `--ignore-rule RULE` and `--verbose`.
- **Git validation & error handling (`scripts/verify_git_refactor.py`)**: Added upfront `validate_ref()` checks, clearer `git archive` failure messages, and temporary archive cleanup.
- **Tests (`scripts/test_verifier.py`)**: Expanded to 25 unit tests covering async/method/nested renames, multi-file trees, file add/remove, import/decorator/param/annotation/comment/variable violations, line-number reporting, and identifier-masking limitation.
- **Docs & metadata (`SKILL.md`, `agents/openai.yaml`)**: Documented CLI flags, exit codes (`0`/`1`/`2`), JSON schema, and all 11 violation rules.

## Potential Future Work

- `--explain` fix hints, `--check-imports` resolution checks, per-file rule config, and pre-commit integration.
