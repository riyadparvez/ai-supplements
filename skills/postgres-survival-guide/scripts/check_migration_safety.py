# /// script
# requires-python = ">=3.9"
# dependencies = []
# ///
"""Static scanner for blocking/unsafe patterns in a PostgreSQL migration file.

Flags DDL that takes heavy locks or blocks reads/writes on large tables:
  - CREATE INDEX / REINDEX without CONCURRENTLY
  - CONCURRENTLY used inside an explicit transaction block (not allowed by Postgres)
  - ADD CONSTRAINT ... CHECK / FOREIGN KEY without NOT VALID (+ separate VALIDATE)
  - ALTER COLUMN ... TYPE (rewrites the table)
  - ADD COLUMN ... NOT NULL without a DEFAULT (blocks until backfilled)
  - DROP COLUMN / DROP TABLE (destructive, non-additive migration)
  - VACUUM FULL (takes an ACCESS EXCLUSIVE lock)

This is a heuristic text/regex scanner, not a SQL parser. It complements, but does
not replace, testing the migration against a production-sized copy of the table.

Exit codes: 0 = clean, 1 = at least one finding, 2 = invocation error.
"""

import argparse
import json
import re
import sys
from typing import Any

# Comment/string stripping keeps regex matches from firing inside -- comments or
# quoted literals (e.g. a column named "add_column" in a string).
_LINE_COMMENT_RE = re.compile(r"--.*$", re.MULTILINE)
_BLOCK_COMMENT_RE = re.compile(r"/\*.*?\*/", re.DOTALL)
_STRING_LITERAL_RE = re.compile(r"'(?:[^']|'')*'")

RULES: list[dict[str, Any]] = [
    {
        "id": "create-index-not-concurrent",
        "pattern": re.compile(
            r"\bCREATE\s+(UNIQUE\s+)?INDEX\s+(?!CONCURRENTLY\b)", re.IGNORECASE
        ),
        "message": "CREATE INDEX without CONCURRENTLY takes a lock that blocks writes for the "
        "duration of the build. Use CREATE INDEX CONCURRENTLY on any table that isn't tiny "
        "or brand new.",
    },
    {
        "id": "reindex-not-concurrent",
        "pattern": re.compile(
            r"\bREINDEX\s+(?!.*\bCONCURRENTLY\b)(TABLE|INDEX|SCHEMA)\b", re.IGNORECASE
        ),
        "message": "REINDEX without CONCURRENTLY takes an exclusive lock on the index/table. "
        "Use REINDEX ... CONCURRENTLY instead.",
    },
    {
        "id": "concurrently-in-transaction",
        "pattern": re.compile(
            r"\bBEGIN\b.*?\bCONCURRENTLY\b", re.IGNORECASE | re.DOTALL
        ),
        "message": "CONCURRENTLY cannot run inside a transaction block. If this migration "
        "tool wraps every statement in BEGIN/COMMIT, run this statement outside that wrapper.",
    },
    {
        "id": "add-constraint-not-valid",
        "pattern": re.compile(
            r"\bADD\s+CONSTRAINT\s+\S+\s+(CHECK|FOREIGN\s+KEY)\b(?!.*\bNOT\s+VALID\b)",
            re.IGNORECASE,
        ),
        "message": "ADD CONSTRAINT (CHECK/FOREIGN KEY) without NOT VALID scans and locks the "
        "whole table while validating existing rows. Add NOT VALID, then run VALIDATE "
        "CONSTRAINT in a separate, later statement to validate without blocking writes.",
    },
    {
        "id": "alter-column-type",
        "pattern": re.compile(r"\bALTER\s+COLUMN\s+\S+\s+TYPE\b", re.IGNORECASE),
        "message": "ALTER COLUMN ... TYPE rewrites the entire table and holds an exclusive "
        "lock for the duration (exceptions apply for some compatible type changes). "
        "Consider a new column + backfill + swap instead.",
    },
    {
        "id": "add-column-not-null-no-default",
        "pattern": re.compile(
            r"\bADD\s+COLUMN\s+(?:IF\s+NOT\s+EXISTS\s+)?\S+\s+\S+[^,;]*\bNOT\s+NULL\b(?![^,;]*\bDEFAULT\b)",
            re.IGNORECASE,
        ),
        "message": "ADD COLUMN ... NOT NULL with no DEFAULT blocks until every existing row is "
        "given a value. Add the column nullable (or with a constant DEFAULT), backfill, then "
        "add NOT NULL as a separate NOT VALID + VALIDATE CONSTRAINT step.",
    },
    {
        "id": "drop-column-or-table",
        "pattern": re.compile(r"\bDROP\s+(COLUMN|TABLE)\b", re.IGNORECASE),
        "message": "DROP COLUMN/TABLE is destructive and non-additive. Confirm this is "
        "intentional and that nothing still reads the dropped object.",
    },
    {
        "id": "vacuum-full",
        "pattern": re.compile(r"\bVACUUM\s+FULL\b", re.IGNORECASE),
        "message": "VACUUM FULL takes an ACCESS EXCLUSIVE lock for the whole table and rewrites "
        "it. Prefer pg_repack, or well-tuned autovacuum, to avoid downtime.",
    },
]


def _strip_noise(sql):
    sql = _BLOCK_COMMENT_RE.sub(" ", sql)
    sql = _LINE_COMMENT_RE.sub("", sql)
    sql = _STRING_LITERAL_RE.sub("''", sql)
    return sql


def scan(sql_text):
    findings = []
    cleaned = _strip_noise(sql_text)
    lines = cleaned.splitlines()
    line_starts = []
    pos = 0
    for line in lines:
        line_starts.append(pos)
        pos += len(line) + 1

    def line_for_offset(offset):
        lo, hi = 0, len(line_starts) - 1
        while lo < hi:
            mid = (lo + hi + 1) // 2
            if line_starts[mid] <= offset:
                lo = mid
            else:
                hi = mid - 1
        return lo + 1

    for rule in RULES:
        for match in rule["pattern"].finditer(cleaned):
            findings.append(
                {
                    "rule": rule["id"],
                    "line": line_for_offset(match.start()),
                    "message": rule["message"],
                }
            )

    findings.sort(key=lambda f: f["line"])
    return findings


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", help="Path to a .sql migration file")
    parser.add_argument("--json", action="store_true", help="Emit JSON instead of text")
    args = parser.parse_args()

    try:
        with open(args.path, "r", encoding="utf-8") as f:
            sql_text = f.read()
    except OSError as e:
        print(f"error: could not read {args.path}: {e}", file=sys.stderr)
        return 2

    findings = scan(sql_text)

    if args.json:
        print(json.dumps({"path": args.path, "findings": findings}, indent=2))
    else:
        if not findings:
            print(f"{args.path}: no blocking-migration patterns found")
        else:
            print(f"{args.path}: {len(findings)} finding(s)")
            for f in findings:
                print(f"  line {f['line']} [{f['rule']}]: {f['message']}")

    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
