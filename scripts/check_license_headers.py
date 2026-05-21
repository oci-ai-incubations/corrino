#!/usr/bin/env python3
# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
"""Verify every Python file in the repo starts with the Oracle UPL license header.

Empty files (e.g. package marker ``__init__.py``) are skipped. A single leading
``#!`` shebang is tolerated before the header. Auto-generated files (Django
migrations) and demo / generated artifact directories are skipped.

Exit code:
    0 — all files OK
    1 — one or more files missing/incorrect header

Until the cleanup PR lands, set ``CHECK_LICENSE_HEADERS=warn`` to make this
script print the missing-header list but always exit 0 — that way the
pre-commit hook + CI report the debt without blocking commits.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

HEADER_LINES: tuple[str, ...] = (
    "# Copyright (c) 2026, Oracle and/or its affiliates.",
    "# Licensed under the Universal Permissive License v 1.0 "
    "as shown at https://oss.oracle.com/licenses/upl.",
)

EXCLUDED_DIR_PARTS: frozenset[str] = frozenset(
    {
        ".venv",
        "venv",
        "env",
        ".git",
        "build",
        "dist",
        "__pycache__",
        ".pytest_cache",
        ".ruff_cache",
        ".mypy_cache",
        "node_modules",
        "migrations",       # Django-generated
        "generated_manifests",
        "feddy_demo",       # demo artifacts (out of scope for licensing)
    }
)


def _file_has_header(path: Path) -> bool:
    text = path.read_text(encoding="utf-8")
    if not text.strip():
        return True
    lines = text.splitlines()
    offset = 1 if lines and lines[0].startswith("#!") else 0
    for i, expected in enumerate(HEADER_LINES):
        idx = offset + i
        if idx >= len(lines) or lines[idx] != expected:
            return False
    return True


def _iter_python_files(root: Path):
    for path in root.rglob("*.py"):
        if any(part in EXCLUDED_DIR_PARTS for part in path.parts):
            continue
        yield path


def main() -> int:
    root = Path(__file__).resolve().parents[1]
    files = list(_iter_python_files(root))
    missing = [p for p in files if not _file_has_header(p)]

    mode = os.environ.get("CHECK_LICENSE_HEADERS", "enforce").lower()

    if not missing:
        print(f"Checked {len(files)} Python files — all have the correct license header.")
        return 0

    print(
        f"License header missing in {len(missing)} of {len(files)} Python files:",
        file=sys.stderr,
    )
    for path in missing[:50]:
        print(f"  {path.relative_to(root)}", file=sys.stderr)
    if len(missing) > 50:
        print(f"  ... and {len(missing) - 50} more", file=sys.stderr)
    print("", file=sys.stderr)
    print("Expected header (after an optional shebang):", file=sys.stderr)
    for line in HEADER_LINES:
        print(f"  {line}", file=sys.stderr)

    if mode == "warn":
        print("CHECK_LICENSE_HEADERS=warn — reporting but not failing.", file=sys.stderr)
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
