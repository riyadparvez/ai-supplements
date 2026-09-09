#!/usr/bin/env python3
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from validate_move_only import validate


class ValidateMoveOnlyTests(unittest.TestCase):
    def check(self, before: str, after: str):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            original = root / "original.py"
            revised = root / "revised.py"
            original.write_text(before)
            revised.write_text(after)
            return validate(original, revised)

    def test_allows_simple_reorder(self):
        errors = self.check(
            "def alpha():\n    return 1\n\n\ndef beta():\n    return 2\n",
            "def beta():\n    return 2\n\n\ndef alpha():\n    return 1\n",
        )
        self.assertEqual([], errors)

    def test_allows_reorder_with_blank_line_changes(self):
        """Blank lines around moved functions may change freely."""
        errors = self.check(
            "def alpha():\n    return 1\ndef beta():\n    return 2\n",
            "def beta():\n    return 2\n\n\n\ndef alpha():\n    return 1\n",
        )
        self.assertEqual([], errors)

    def test_allows_decorated_function_move(self):
        errors = self.check(
            "@staticmethod\ndef alpha():\n    return 1\n\n\ndef beta():\n    return 2\n",
            "def beta():\n    return 2\n\n\n@staticmethod\ndef alpha():\n    return 1\n",
        )
        self.assertEqual([], errors)

    def test_allows_no_reorder_needed(self):
        """Already-in-order input still passes."""
        errors = self.check(
            "def alpha():\n    return 1\n\n\ndef beta():\n    return 2\n",
            "def alpha():\n    return 1\n\n\ndef beta():\n    return 2\n",
        )
        self.assertEqual([], errors)

    def test_rejects_function_body_change(self):
        errors = self.check(
            "def alpha():\n    return 1\n\n\ndef beta():\n    return 2\n",
            "def beta():\n    return 999\n\n\ndef alpha():\n    return 1\n",
        )
        self.assertTrue(any("changed internally" in e for e in errors))

    def test_rejects_decorator_change(self):
        errors = self.check(
            "@staticmethod\ndef alpha():\n    return 1\n\n\ndef beta():\n    return 2\n",
            "def beta():\n    return 2\n\n\n@classmethod\ndef alpha():\n    return 1\n",
        )
        self.assertTrue(any("changed internally" in e for e in errors))

    def test_rejects_function_added(self):
        errors = self.check(
            "def alpha():\n    return 1\n",
            "def alpha():\n    return 1\n\n\ndef beta():\n    return 2\n",
        )
        self.assertTrue(any("added or renamed" in e for e in errors))

    def test_rejects_function_removed(self):
        errors = self.check(
            "def alpha():\n    return 1\n\n\ndef beta():\n    return 2\n",
            "def alpha():\n    return 1\n",
        )
        self.assertTrue(any("missing or renamed" in e for e in errors))

    def test_rejects_function_rename(self):
        errors = self.check(
            "def alpha():\n    return 1\n",
            "def renamed():\n    return 1\n",
        )
        self.assertTrue(errors)

    def test_rejects_module_variable_change(self):
        """Non-function top-level code must stay untouched."""
        errors = self.check(
            "X = 1\n\n\ndef alpha():\n    return 1\n\n\ndef beta():\n    return 2\n",
            "X = 2\n\n\ndef beta():\n    return 2\n\n\ndef alpha():\n    return 1\n",
        )
        self.assertTrue(any("Classes, variables, imports" in e for e in errors))

    def test_rejects_import_reorder(self):
        """Moving/reordering imports is out of scope for this validator."""
        errors = self.check(
            "import os\nimport sys\n\n\ndef alpha():\n    return 1\n\n\ndef beta():\n    return 2\n",
            "import sys\nimport os\n\n\ndef beta():\n    return 2\n\n\ndef alpha():\n    return 1\n",
        )
        self.assertTrue(errors)

    def test_rejects_method_reorder_inside_class(self):
        """Methods are not top-level functions; reordering them is rejected."""
        errors = self.check(
            "class C:\n    def one(self):\n        return 1\n\n    def two(self):\n        return 2\n",
            "class C:\n    def two(self):\n        return 2\n\n    def one(self):\n        return 1\n",
        )
        self.assertTrue(any("Classes, variables, imports" in e for e in errors))

    def test_documents_solitary_comment_move_limitation(self):
        """Known limitation: a leading comment is not part of the movable block, but
        the validator only detects a comment moving out of place by its position
        relative to *other* outside tokens. With a single loose comment in the file,
        there is nothing else to compare it against, so it silently travels with its
        function instead of being flagged. This test pins the current (buggy)
        behavior so a future fix to _outside_significant_tokens is a deliberate,
        visible change to this test.
        """
        errors = self.check(
            "# about alpha\ndef alpha():\n    return 1\n\n\ndef beta():\n    return 2\n",
            "def beta():\n    return 2\n\n\n# about alpha\ndef alpha():\n    return 1\n",
        )
        self.assertEqual([], errors)

    def test_allows_reorder_with_unicode_function_bodies(self):
        """Regression test: end_col_offset is a UTF-8 byte offset, not a character
        index. A function whose last line contains multi-byte characters must not
        have its block boundary miscomputed and bleed into neighboring code."""
        errors = self.check(
            'def alpha():\n    return 1\n\n\ndef beta():\n    x = "café \U0001F600"\n    return x\n\n\ndef gamma():\n    return 3\n',
            'def beta():\n    x = "café \U0001F600"\n    return x\n\n\ndef alpha():\n    return 1\n\n\ndef gamma():\n    return 3\n',
        )
        self.assertEqual([], errors)

    def test_rejects_unicode_function_body_change(self):
        """Same regression area as above, but the content genuinely changes and
        must still be caught (guards against over-correcting the offset fix)."""
        errors = self.check(
            'def alpha():\n    return 1\n\n\ndef beta():\n    x = "café \U0001F600"\n    return x\n\n\ndef gamma():\n    return 3\n',
            'def beta():\n    x = "café \U0001F600\U0001F600"\n    return x\n\n\ndef alpha():\n    return 1\n\n\ndef gamma():\n    return 3\n',
        )
        self.assertTrue(any("changed internally" in e for e in errors))

    def test_allows_async_function_move(self):
        errors = self.check(
            "async def alpha():\n    return 1\n\n\ndef beta():\n    return 2\n",
            "def beta():\n    return 2\n\n\nasync def alpha():\n    return 1\n",
        )
        self.assertEqual([], errors)

    def test_invalid_syntax_reports_error_not_crash(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            original = root / "original.py"
            revised = root / "revised.py"
            original.write_text("def alpha(:\n    return 1\n")
            revised.write_text("def alpha(:\n    return 1\n")
            with self.assertRaises(SyntaxError):
                validate(original, revised)


if __name__ == "__main__":
    unittest.main()
