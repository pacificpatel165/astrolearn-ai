"""
Common utilities for AstroLearn AI developer tooling.

This module contains reusable helper functions used by all developer
scripts such as verify.py, format.py, clean.py, and future tooling.

The goal is to centralize console output, command execution, and result
reporting to ensure a consistent developer experience.
"""

from __future__ import annotations

import subprocess
from collections.abc import Callable
from typing import Any

from colorama import just_fix_windows_console

from scripts.constants import (
    BOLD,
    ERROR_COLOR,
    FAIL_ICON,
    FAIL_TEXT,
    HEADER_COLOR,
    HEADER_LINE,
    PASS_ICON,
    PASS_TEXT,
    RESET,
    SECTION_COLOR,
    SUBHEADER_LINE,
    SUCCESS_COLOR,
)

# ---------------------------------------------------------------------------
# Initialize terminal colors (Windows compatibility)
# ---------------------------------------------------------------------------

just_fix_windows_console()


def print_header(title: str) -> None:
    """Print a section header.

    Args:
        title: Header title.
    """
    print()
    print(f"{HEADER_COLOR}{HEADER_LINE}{RESET}")
    print(f"{BOLD}{HEADER_COLOR}{title}{RESET}")
    print(f"{HEADER_COLOR}{HEADER_LINE}{RESET}")


def print_subheader(title: str) -> None:
    """Print a subsection header.

    Args:
        title: Subsection title.
    """
    print()
    print(f"{SECTION_COLOR}{SUBHEADER_LINE}{RESET}")
    print(f"{BOLD}{SECTION_COLOR}{title}{RESET}")
    print(f"{SECTION_COLOR}{SUBHEADER_LINE}{RESET}")


def run_command(title: str, command: list[str]) -> bool:
    """Execute an external command.

    Args:
        title: Human readable title.
        command: Command and arguments.

    Returns:
        True if the command succeeds.
    """
    print_subheader(title)

    result = subprocess.run(
        command,
        check=False,
    )

    return result.returncode == 0


def run_verifier(title: str, verifier: Callable[[], Any]) -> bool:
    """Execute a Python verification function.

    Args:
        title: Verification title.
        verifier: Callable verification function.

    Returns:
        True if verification succeeds.
    """
    print_subheader(title)

    try:
        verifier()
        return True

    except Exception as ex:  # noqa: BLE001
        print(ex)
        return False


def print_result(name: str, success: bool) -> None:
    """Print one verification result.

    Args:
        name: Verification name.
        success: Verification result.
    """
    if success:
        icon = PASS_ICON
        text = PASS_TEXT
        color = SUCCESS_COLOR
    else:
        icon = FAIL_ICON
        text = FAIL_TEXT
        color = ERROR_COLOR

    print(f"{name:.<45} {color}{icon} {text}{RESET}")


def print_summary(results: list[tuple[str, bool]]) -> None:
    """Print verification summary.

    Args:
        results: Verification results.
    """
    print_header("Verification Summary")

    for name, success in results:
        print_result(name, success)


def has_failures(results: list[tuple[str, bool]]) -> bool:
    """Determine whether any verification failed.

    Args:
        results: Verification results.

    Returns:
        True if any verification failed.
    """
    return any(not success for _, success in results)
