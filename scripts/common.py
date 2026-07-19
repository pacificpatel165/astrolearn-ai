"""
Common utilities for developer tooling.
"""

from __future__ import annotations

import subprocess
from collections.abc import Callable

from .constants import (
    FAIL_ICON,
    FAIL_TEXT,
    PASS_ICON,
    PASS_TEXT,
    SECTION_WIDTH,
)


def print_header(title: str) -> None:
    """Print a section header."""

    print("\n" + "=" * SECTION_WIDTH)
    print(title)
    print("=" * SECTION_WIDTH)


def run_command(title: str, command: list[str]) -> bool:
    """Run an external command."""

    print(f"\n{title}")

    result = subprocess.run(command)

    return result.returncode == 0


def run_verifier(title: str, verifier: Callable[[], None]) -> bool:
    """Execute a Python verification function."""

    print(f"\n{title}")

    try:
        verifier()
        return True

    except Exception as ex:
        print(ex)
        return False


def print_result(name: str, success: bool) -> None:
    """Print one verification result."""

    icon = PASS_ICON if success else FAIL_ICON
    status = PASS_TEXT if success else FAIL_TEXT

    print(f"{name:.<45} {icon} {status}")
