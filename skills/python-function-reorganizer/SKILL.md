---
name: python-function-reorganizer
description: "Reorganize Python modules by moving complete top-level functions without changing any code. Use when asked to reorder, group, or relocate Python top-level functions while guaranteeing byte-for-byte preservation of bodies, signatures, decorators, comments, classes, imports, and module code."
---

# Python Function Reorganizer

Treat reorganization as a strict **move-only** operation, not a refactor.

## Hard Constraints

- Move only complete top-level `def` / `async def` blocks (first decorator through final line, byte-for-byte identical).
- Do not edit code, comments, docstrings, annotations, defaults, whitespace, or blank lines inside any function.
- Do not rename anything or move/modify classes, methods, imports, assignments, or module-level statements.
- Do not add helpers, aliases, comments, or formatting edits.

If the request requires any forbidden edit, stop and explain that it exceeds a move-only reorganization.

## Workflow

1. Read the complete source file.
2. Identify target top-level functions and their new order.
3. Move complete blocks (including contiguous decorators) verbatim; write to a separate output file when possible.
4. Validate before reporting completion:
   ```bash
   python scripts/validate_move_only.py ORIGINAL.py REORGANIZED.py
   ```
   Validation must confirm identical function set, byte-identical function blocks, unchanged non-function syntax/token order, and at least one position change (unless already ordered).
5. If validation fails, revert and redo as a pure block move—never weaken the validator.

## Output

Report: functions moved (old → new ordinal positions), validation status, and any requested edits skipped due to constraints.
