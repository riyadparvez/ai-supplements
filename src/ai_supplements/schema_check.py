#!/usr/bin/env python3
# /// script
# requires-python = ">=3.12"
# dependencies = []
# ///
"""Check a list of files for schema drift, one fresh `claude` CLI call per file.

Each file is checked in its own subprocess invocation, so that file's content
never accumulates in a shared context — only the small verdict is kept.
"""

import json
import subprocess
import sys

PROMPT_TEMPLATE = """Check {file} for drift against its corresponding schema.sql \
(column/table mismatches between the DDL and the Python code that reads/writes it).

Respond with ONLY a JSON object, no other text:
{{"file": "{file}", "has_errors": <bool>, "errors": [<string>, ...]}}"""


def check_file(file: str) -> dict:
    prompt = PROMPT_TEMPLATE.format(file=file)
    proc = subprocess.run(
        ["claude", "-p", prompt, "--output-format", "json"],
        capture_output=True,
        text=True,
        check=True,
    )
    wrapper = json.loads(proc.stdout)
    text = wrapper["result"] if isinstance(wrapper, dict) and "result" in wrapper else proc.stdout
    return json.loads(text)


def main(files: list[str]) -> int:
    results = []
    for file in files:
        try:
            results.append(check_file(file))
        except Exception as e:
            results.append({"file": file, "has_errors": True, "errors": [f"check failed: {e}"]})

    exit_code = 0
    for r in results:
        has_errors = r.get("has_errors", False)
        status = "FAIL" if has_errors else "OK"
        if has_errors:
            exit_code = 1
        print(f"[{status}] {r.get('file')}")
        for err in r.get("errors", []):
            print(f"    - {err}")

    return exit_code


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(f"usage: {sys.argv[0]} <file1> [file2 ...]", file=sys.stderr)
        sys.exit(1)
    sys.exit(main(sys.argv[1:]))
