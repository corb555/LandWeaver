#!/usr/bin/env python3
"""Find Python calls that use .get(key, default).

Recursively scans every ``.py`` file beneath a root directory and reports
calls with two or more positional arguments, for example::

    params.get("start", 0.0)
    config.get("enabled", False)

Usage:
    python get_with_default.py [ROOT]
"""

from __future__ import annotations

import argparse
import ast
from pathlib import Path


class GetWithDefaultChecker(ast.NodeVisitor):
    """Collect calls matching ``something.get(key, default)``."""

    def __init__(self) -> None:
        self.matches: list[tuple[int, int]] = []

    def visit_Call(self, node: ast.Call) -> None:
        if (
            isinstance(node.func, ast.Attribute)
            and node.func.attr == "get"
            and len(node.args) >= 2
        ):
            self.matches.append((node.lineno, node.col_offset))

        self.generic_visit(node)


class GetWithDefaultLint:
    """Recursively lint Python source files for ``.get(key, default)`` calls."""

    def __init__(self, root: Path) -> None:
        self.root = root.resolve()

    def run(self) -> int:
        """Scan all Python files and print filename + line for every match."""
        match_count = 0

        for file_path in sorted(self.root.rglob("*.py")):
            matches = self._check_file(file_path)

            if matches:
                source_lines = file_path.read_text(encoding="utf-8").splitlines()

            for line_number, _column in matches:
                print(f"{file_path}:{line_number}")

                previous_line = line_number - 1
                if previous_line >= 1:
                    print(f"  {previous_line:>5}: {source_lines[previous_line - 1]}")

                print(f"  {line_number:>5}: {source_lines[line_number - 1]}")
                print()

                match_count += 1

        return match_count

    @staticmethod
    def _check_file(file_path: Path) -> list[tuple[int, int]]:
        try:
            source = file_path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            print(f"{file_path}: unable to read: {exc}")
            return []

        try:
            tree = ast.parse(source, filename=str(file_path))
        except SyntaxError as exc:
            line_number = exc.lineno or 0
            print(f"{file_path}:{line_number}: syntax error: {exc.msg}")
            return []

        checker = GetWithDefaultChecker()
        checker.visit(tree)
        return checker.matches


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Find .get(key, default) calls in Python source files."
    )
    parser.add_argument(
        "root",
        nargs="?",
        default=".",
        type=Path,
        help="Root directory to scan recursively (default: current directory).",
    )
    return parser.parse_args()


def main() -> int:
    args = _parse_args()

    if not args.root.exists():
        print(f"Root does not exist: {args.root}")
        return 2

    if not args.root.is_dir():
        print(f"Root is not a directory: {args.root}")
        return 2

    lint = GetWithDefaultLint(args.root)
    match_count = lint.run()

    if match_count:
        print(f"\nFound {match_count} get-with-default call(s).")
        return 1

    print("No get-with-default calls found.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
