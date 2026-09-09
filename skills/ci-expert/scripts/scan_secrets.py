#!/usr/bin/env python3
# /// script
# dependencies = ["pyyaml"]
# ///
"""Scan CI configuration files for hardcoded secrets.

Run this before presenting or committing any generated/modified
.gitlab-ci.yml (or included file) so credentials are caught by a
deterministic check instead of relying on the model to notice.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import yaml

SECRET_KEY_PATTERN = re.compile(
    r"(password|passwd|token|secret|api[_-]?key|access[_-]?key|private[_-]?key|credential)",
    re.IGNORECASE,
)
PLACEHOLDER_VALUES = {
    "",
    "changeme",
    "change_me",
    "todo",
    "xxx",
    "placeholder",
    "example",
    "<placeholder>",
    "***",
}
SIGNATURE_PATTERNS = [
    ("aws-access-key-id", re.compile(r"AKIA[0-9A-Z]{16}")),
    ("private-key-block", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("slack-token", re.compile(r"xox[baprs]-[0-9A-Za-z-]{10,}")),
    ("github-token", re.compile(r"gh[pousr]_[0-9A-Za-z]{20,}")),
    ("gitlab-token", re.compile(r"glpat-[0-9A-Za-z_-]{20,}")),
    (
        "generic-jwt",
        re.compile(r"eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}"),
    ),
]


def is_env_reference(value: str) -> bool:
    stripped = value.strip()
    return bool(re.fullmatch(r"\$\{?[A-Za-z_][A-Za-z0-9_]*\}?", stripped))


def redact(value: str) -> str:
    if len(value) <= 8:
        return "*" * len(value)
    return value[:2] + "*" * (len(value) - 4) + value[-2:]


def scan_signatures(path: Path, text: str) -> list[dict]:
    findings = []
    for lineno, line in enumerate(text.splitlines(), start=1):
        for name, pattern in SIGNATURE_PATTERNS:
            m = pattern.search(line)
            if m:
                findings.append(
                    {
                        "file": str(path),
                        "line": lineno,
                        "severity": "error",
                        "rule": f"secret-signature:{name}",
                        "message": f"Line matches {name} pattern: {redact(m.group(0))}",
                    }
                )
    return findings


def walk_node(path: Path, node: yaml.Node, prefix: str = "") -> list[dict]:
    findings: list[dict] = []
    if isinstance(node, yaml.MappingNode):
        for key_node, value_node in node.value:
            key = key_node.value
            key_path = f"{prefix}.{key}" if prefix else str(key)
            if (
                isinstance(key, str)
                and SECRET_KEY_PATTERN.search(key)
                and isinstance(value_node, yaml.ScalarNode)
            ):
                value = value_node.value
                normalized = value.strip().lower()
                if not is_env_reference(value) and normalized not in PLACEHOLDER_VALUES:
                    findings.append(
                        {
                            "file": str(path),
                            "line": key_node.start_mark.line + 1,
                            "severity": "error",
                            "rule": "hardcoded-secret-value",
                            "message": f"Key `{key_path}` looks like a credential and has a literal value: {redact(value)}",
                        }
                    )
            findings.extend(walk_node(path, value_node, key_path))
    elif isinstance(node, yaml.SequenceNode):
        for item_node in node.value:
            findings.extend(walk_node(path, item_node, prefix))
    return findings


def scan_file(path: Path) -> list[dict]:
    text = path.read_text()
    findings = scan_signatures(path, text)
    try:
        root_node = yaml.compose(text)
    except yaml.YAMLError:
        root_node = None
    if root_node is not None:
        findings.extend(walk_node(path, root_node))
    return findings


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", nargs="+", type=Path, help="Files to scan")
    parser.add_argument(
        "--json", action="store_true", help="Emit machine-readable JSON output"
    )
    args = parser.parse_args()

    all_findings: list[dict] = []
    for path in args.paths:
        if not path.is_file():
            print(f"error: no such file: {path}", file=sys.stderr)
            return 2
        all_findings.extend(scan_file(path))

    if args.json:
        print(json.dumps(all_findings, indent=2))
    else:
        if not all_findings:
            print("No hardcoded secrets detected.")
        for f in all_findings:
            loc = f"{f['file']}:{f['line']}" if f["line"] else f["file"]
            print(f"[{f['severity']}] {loc} ({f['rule']}): {f['message']}")

    return 1 if all_findings else 0


if __name__ == "__main__":
    sys.exit(main())
