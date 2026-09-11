#!/usr/bin/env python3
# /// script
# requires-python = ">=3.12"
# dependencies = []
# ///
"""Check and fix schema drift, one fresh `claude` CLI call per file.

Each file is handled in its own subprocess invocation (fresh context, no
history from other files). The invocation is allowed to edit the file
directly; only the small summary of what changed is kept afterwards.

Run this on a clean git tree so `git diff` after the run is a reliable
review of what got changed, and nothing is lost if a fix is wrong.
"""

import json
import subprocess
import sys

PROMPT_TEMPLATE = """Check {file} for drift against its corresponding schema.sql \
(column/table mismatches between the DDL and the Python code that reads/writes it).

If you find drift, fix it by editing {file} directly. Make the minimal change \
that resolves the mismatch — do not refactor unrelated code.

Respond with ONLY a JSON object, no other text:
{{"file": "{file}", "fixed": <bool>, "changes": [<string>, ...]}}"""


def fix_file(file: str, permission_mode: str) -> dict:
    prompt = PROMPT_TEMPLATE.format(file=file)
    proc = subprocess.run(
        [
            "claude",
            "-p",
            prompt,
            "--output-format",
            "json",
            "--permission-mode",
            permission_mode,
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    wrapper = json.loads(proc.stdout)
    text = wrapper["result"] if isinstance(wrapper, dict) and "result" in wrapper else proc.stdout
    return json.loads(text)


def main(files: list[str], permission_mode: str) -> int:
    results = []
    for file in files:
        try:
            results.append(fix_file(file, permission_mode))
        except Exception as e:
            results.append({"file": file, "fixed": False, "changes": [f"fix failed: {e}"]})

    exit_code = 0
    for r in results:
        status = "FIXED" if r.get("fixed") else "NO CHANGE"
        if "fix failed" in " ".join(r.get("changes", [])):
            status = "ERROR"
            exit_code = 1
        print(f"[{status}] {r.get('file')}")
        for change in r.get("changes", []):
            print(f"    - {change}")

    print("\nReview with: git diff")
    return exit_code


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(f"usage: {sys.argv[0]} <file1> [file2 ...]", file=sys.stderr)
        sys.exit(1)
    sys.exit(main(sys.argv[1:], permission_mode="acceptEdits"))
