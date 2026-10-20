#!/usr/bin/env python3
# /// script
# dependencies = ["pyyaml"]
# ///
"""Deterministic structural checks for a GitLab CI YAML file.

Catches YAML syntax errors, jobs with no executable content, stage names
not declared in `stages:`, and `needs:` references to undefined jobs.
This is a fast local pre-check, not a replacement for GitLab's real CI Lint
API — it cannot resolve remote/project includes or validate keyword schemas.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import yaml

RESERVED_TOP_LEVEL = {
    "stages",
    "variables",
    "workflow",
    "default",
    "include",
    "image",
    "services",
    "before_script",
    "after_script",
    "cache",
    "pages",
}
JOB_EXECUTION_KEYS = {"script", "trigger", "extends", "run"}
IMPLICIT_STAGES = {".pre", ".post"}


def format_yaml_error(e: yaml.YAMLError) -> str:
    if isinstance(e, yaml.MarkedYAMLError) and e.problem_mark is not None:
        mark = e.problem_mark
        return f"line {mark.line + 1}, column {mark.column + 1}: {e.problem}"
    return str(e)


def node_line(node: yaml.Node) -> int:
    return node.start_mark.line + 1


def top_level_key_lines(root_node: yaml.Node) -> dict[str, int]:
    if not isinstance(root_node, yaml.MappingNode):
        return {}
    return {key_node.value: node_line(key_node) for key_node, _ in root_node.value}


def check_file(path: Path) -> list[dict]:
    text = path.read_text()
    try:
        root_node = yaml.compose(text)
        data = yaml.safe_load(text)
    except yaml.YAMLError as e:
        return [
            {
                "file": str(path),
                "line": None,
                "severity": "error",
                "rule": "yaml-syntax",
                "message": format_yaml_error(e),
            }
        ]

    if not isinstance(data, dict):
        return [
            {
                "file": str(path),
                "line": 1,
                "severity": "error",
                "rule": "yaml-structure",
                "message": "Top-level YAML content must be a mapping.",
            }
        ]

    violations: list[dict] = []
    key_lines = top_level_key_lines(root_node)

    declared_stages = data.get("stages")
    if declared_stages is not None and not isinstance(declared_stages, list):
        violations.append(
            {
                "file": str(path),
                "line": key_lines.get("stages"),
                "severity": "error",
                "rule": "stages-type",
                "message": "`stages` must be a list.",
            }
        )
        declared_stages = None

    job_names = {
        key for key in data if key not in RESERVED_TOP_LEVEL and not key.startswith(".")
    }

    for key in job_names:
        value = data[key]
        line = key_lines.get(key)
        if not isinstance(value, dict):
            violations.append(
                {
                    "file": str(path),
                    "line": line,
                    "severity": "error",
                    "rule": "job-type",
                    "message": f"Job `{key}` must be a mapping.",
                }
            )
            continue

        if not (JOB_EXECUTION_KEYS & value.keys()):
            violations.append(
                {
                    "file": str(path),
                    "line": line,
                    "severity": "warning",
                    "rule": "job-no-script",
                    "message": f"Job `{key}` has none of {sorted(JOB_EXECUTION_KEYS)} — it will not run anything.",
                }
            )

        stage = value.get("stage")
        if (
            stage is not None
            and declared_stages is not None
            and stage not in declared_stages
            and stage not in IMPLICIT_STAGES
        ):
            violations.append(
                {
                    "file": str(path),
                    "line": line,
                    "severity": "error",
                    "rule": "unknown-stage",
                    "message": f"Job `{key}` uses stage `{stage}`, which is not declared in `stages: {declared_stages}`.",
                }
            )

    # Only check `needs` references when there's no include — otherwise the
    # referenced job may legitimately live in another file we can't see.
    if "include" not in data:
        for key in job_names:
            value = data[key]
            if not isinstance(value, dict):
                continue
            needs = value.get("needs")
            if not isinstance(needs, list):
                continue
            for need in needs:
                need_name = need.get("job") if isinstance(need, dict) else need
                if isinstance(need_name, str) and need_name not in data:
                    violations.append(
                        {
                            "file": str(path),
                            "line": key_lines.get(key),
                            "severity": "warning",
                            "rule": "unknown-needs-reference",
                            "message": f"Job `{key}` needs `{need_name}`, which is not defined in this file.",
                        }
                    )

    return violations


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "path", type=Path, help="Path to .gitlab-ci.yml (or an included YAML file)"
    )
    parser.add_argument(
        "--json", action="store_true", help="Emit machine-readable JSON output"
    )
    args = parser.parse_args()

    if not args.path.is_file():
        print(f"error: no such file: {args.path}", file=sys.stderr)
        return 2

    violations = check_file(args.path)

    if args.json:
        print(json.dumps(violations, indent=2))
    else:
        if not violations:
            print(f"{args.path}: no structural issues found.")
        for v in violations:
            loc = f"{v['file']}:{v['line']}" if v["line"] else v["file"]
            print(f"[{v['severity']}] {loc} ({v['rule']}): {v['message']}")

    return 1 if any(v["severity"] == "error" for v in violations) else 0


if __name__ == "__main__":
    sys.exit(main())
