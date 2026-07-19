"""
Verify the AstroLearn AI development environment.

This script executes all project quality gates including static analysis,
unit tests, and infrastructure verification.

Usage:
    uv run python -m scripts.verify
"""

from __future__ import annotations

import sys

from scripts.common import (
    has_failures,
    print_header,
    print_summary,
    run_command,
    run_verifier,
)
from scripts.constants import (
    FAILURE_EXIT_CODE,
    MYPY,
    PYTEST,
    RUFF_CHECK,
    SUCCESS_EXIT_CODE,
)
from scripts.constants import SUCCESS_COLOR, PASS_ICON, RESET, ERROR_COLOR, FAIL_ICON

from scripts.verify_application import verify as verify_application
from scripts.verify_config import verify as verify_config
from scripts.verify_exceptions import verify as verify_exceptions
from scripts.verify_logging import verify as verify_logging
from scripts.verify_persistence import verify as verify_persistence

# ============================================================================
# External Command Verifications
# ============================================================================

COMMAND_CHECKS = [
    ("Ruff Check", "Running Ruff Check...", RUFF_CHECK),
    ("MyPy", "Running MyPy...", MYPY),
    ("Pytest", "Running Pytest...", PYTEST),
]

# ============================================================================
# Python Verifications
# ============================================================================

PYTHON_CHECKS = [
    ("Configuration Verification", "Verifying Configuration...", verify_config),
    ("Logging Verification", "Verifying Logging...", verify_logging),
    ("Persistence Verification", "Verifying Persistence...", verify_persistence),
    ("Application Bootstrap", "Verifying Application Bootstrap...", verify_application),
    (
        "Infrastructure Exceptions",
        "Verifying Infrastructure Exceptions...",
        verify_exceptions,
    ),
]


def main() -> None:
    """Execute all project verification steps."""

    print_header("AstroLearn Verification Suite")

    results: list[tuple[str, bool]] = []

    # ---------------------------------------------------------------------------
    # External tools
    # ---------------------------------------------------------------------------
    for name, title, command in COMMAND_CHECKS:
        success = run_command(title=title, command=command)
        results.append((name, success))

    # ---------------------------------------------------------------------------
    # Python verifications
    # ---------------------------------------------------------------------------
    for name, title, verifier in PYTHON_CHECKS:
        success = run_verifier(title=title, verifier=verifier)
        results.append((name, success))

    # ---------------------------------------------------------------------------
    # Summary
    # ---------------------------------------------------------------------------
    print_summary(results)

    if has_failures(results):
        failed = [name for name, success in results if not success]

        print()
        print("Failed Checks")

        for name in failed:
            print(f"  • {name}")

        print()
        print(f"\n{ERROR_COLOR}{FAIL_ICON} Verification failed.{RESET}")

        sys.exit(FAILURE_EXIT_CODE)

    print()
    print(f"\n{SUCCESS_COLOR}{PASS_ICON} All verifications passed successfully.{RESET}")

    sys.exit(SUCCESS_EXIT_CODE)


if __name__ == "__main__":
    main()
