"""
Verify the AstroLearn AI development environment.

This script executes all project quality gates including static analysis,
unit tests, and infrastructure verification.

Usage:
    uv run python -m scripts.verify
"""

from __future__ import annotations

import argparse
import sys

from dataclasses import dataclass
from functools import partial
from typing import Callable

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
from scripts.constants import SUCCESS_COLOR, PASS_ICON, ERROR_COLOR, FAIL_ICON, RESET

from scripts.verify_application import verify as verify_application
from scripts.verify_celery import verify as verify_celery
from scripts.verify_config import verify as verify_config
from scripts.verify_exceptions import verify as verify_exceptions
from scripts.verify_logging import verify as verify_logging
from scripts.verify_object_storage import verify as verify_object_storage
from scripts.verify_persistence import verify as verify_persistence
from scripts.verify_vector_store import verify as verify_vector_store

# ============================================================================
# Verification Definition
# ============================================================================


@dataclass(frozen=True)
class Verification:
    """Represents a single project verification."""

    command: str
    name: str
    run: Callable[[], bool]


# ============================================================================
# Verification Registry
# ============================================================================

VERIFICATIONS: list[Verification] = [
    Verification(
        command="ruff",
        name="Ruff Check",
        run=partial(run_command, title="Running Ruff Check...", command=RUFF_CHECK),
    ),
    Verification(
        command="mypy",
        name="MyPy",
        run=partial(run_command, title="Running MyPy...", command=MYPY),
    ),
    Verification(
        command="pytest",
        name="Pytest",
        run=partial(run_command, title="Running Pytest...", command=PYTEST),
    ),
    Verification(
        command="config",
        name="Configuration Verification",
        run=partial(
            run_verifier, title="Verifying Configuration...", verifier=verify_config
        ),
    ),
    Verification(
        command="logging",
        name="Logging Verification",
        run=partial(
            run_verifier, title="Verifying Logging...", verifier=verify_logging
        ),
    ),
    Verification(
        command="persistence",
        name="Persistence Verification",
        run=partial(
            run_verifier, title="Verifying Persistence...", verifier=verify_persistence
        ),
    ),
    # Batch 00 (ADR-013): unlike scripts/verify_ai_provider.py, these
    # three cost no external quota — just a local Docker service being
    # up — so they follow verify_persistence's precedent of running as
    # part of the normal `scripts.verify` suite, not opted out by hand.
    Verification(
        command="object-storage",
        name="Object Storage Verification",
        run=partial(
            run_verifier,
            title="Verifying Object Storage...",
            verifier=verify_object_storage,
        ),
    ),
    Verification(
        command="vector-store",
        name="Vector Store Verification",
        run=partial(
            run_verifier,
            title="Verifying Vector Store...",
            verifier=verify_vector_store,
        ),
    ),
    Verification(
        command="celery",
        name="Celery Broker Verification",
        run=partial(
            run_verifier, title="Verifying Celery Broker...", verifier=verify_celery
        ),
    ),
    Verification(
        command="application",
        name="Application Bootstrap",
        run=partial(
            run_verifier,
            title="Verifying Application Bootstrap...",
            verifier=verify_application,
        ),
    ),
    Verification(
        command="exceptions",
        name="Infrastructure Exceptions",
        run=partial(
            run_verifier,
            title="Verifying Infrastructure Exceptions...",
            verifier=verify_exceptions,
        ),
    ),
]

# ============================================================================
# Verification Execution
# ============================================================================


def execute(verification: Verification) -> tuple[str, bool]:
    """Execute a single verification.

    Args:
        verification: Verification to execute.

    Returns:
        Verification result.
    """
    return (verification.name, verification.run())


def execute_all() -> list[tuple[str, bool]]:
    """Execute all project verifications.

    Returns:
        Verification results.
    """
    return [execute(verification) for verification in VERIFICATIONS]


def execute_command(command: str) -> list[tuple[str, bool]]:
    """Execute a single verification.

    Args:
        command: Verification command.

    Returns:
        Verification results.

    Raises:
        ValueError: If the verification does not exist.
    """
    verification = next(
        (
            verification
            for verification in VERIFICATIONS
            if verification.command == command
        ),
        None,
    )

    if verification is None:
        raise ValueError(f"Unknown verification: {command}")

    return [execute(verification)]


# ============================================================================
# Argument Parsing
# ============================================================================


def parse_args() -> argparse.Namespace:
    """Parse command-line arguments.

    Returns:
        Parsed command-line arguments.
    """
    parser = argparse.ArgumentParser(
        description="Verify the AstroLearn AI development environment.",
    )

    parser.add_argument(
        "command",
        nargs="?",
        default="all",
        choices=["all"] + [item.command for item in VERIFICATIONS],
        help="Verification command to execute.",
    )

    return parser.parse_args()


# ============================================================================
# Main
# ============================================================================


def main() -> None:
    """Execute project verification steps."""

    args = parse_args()

    print_header("AstroLearn Verification Suite")

    if args.command == "all":
        results = execute_all()
    else:
        results = execute_command(args.command)

    # -----------------------------------------------------------------------
    # Summary
    # -----------------------------------------------------------------------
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
