"""
Format the AstroLearn AI source code.

This script applies automatic formatting and safe fixes across the
entire project.

Usage:
    uv run python -m scripts.format
"""

from __future__ import annotations

import sys

from scripts.common import has_failures, print_header, print_summary, run_command
from scripts.constants import (
    FAILURE_EXIT_CODE,
    RUFF_CHECK_FIX,
    RUFF_FORMAT,
    SUCCESS_EXIT_CODE,
)
from scripts.constants import SUCCESS_COLOR, PASS_ICON, RESET, ERROR_COLOR, FAIL_ICON


def main() -> None:
    """Run all formatting tasks."""

    print_header("AstroLearn Code Formatter")

    results: list[tuple[str, bool]] = []

    checks = [
        ("Ruff Auto Fix", "Running Ruff Auto Fix...", RUFF_CHECK_FIX),
        ("Ruff Format", "Running Ruff Formatter...", RUFF_FORMAT),
    ]

    for name, title, command in checks:
        results.append((name, run_command(title=title, command=command)))

    print_summary(results)

    if has_failures(results):
        print(f"\n{ERROR_COLOR}{FAIL_ICON} Formatting completed with errors.{RESET}")
        sys.exit(FAILURE_EXIT_CODE)

    print(f"\n{SUCCESS_COLOR}{PASS_ICON} Formatting completed successfully.{RESET}")
    sys.exit(SUCCESS_EXIT_CODE)


if __name__ == "__main__":
    main()
