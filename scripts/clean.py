"""
Clean generated files from the AstroLearn AI project.

This script removes Python cache files, tool caches, coverage reports,
and build artifacts generated during development.

Usage:
    uv run python -m scripts.clean
"""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

from scripts.common import (
    print_header,
    print_subheader,
)
from scripts.constants import (
    FAILURE_EXIT_CODE,
    SUCCESS_EXIT_CODE,
)
from scripts.constants import SUCCESS_COLOR, PASS_ICON, RESET, ERROR_COLOR, FAIL_ICON

# ---------------------------------------------------------------------------
# Project Root
# ---------------------------------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parent.parent

# ---------------------------------------------------------------------------
# Directories removed recursively
# ---------------------------------------------------------------------------

DIRECTORIES_TO_REMOVE = {
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    "htmlcov",
    "build",
    "dist",
    ".coverage",
}

# ---------------------------------------------------------------------------
# File patterns removed recursively
# ---------------------------------------------------------------------------

FILE_PATTERNS = (
    "*.pyc",
    "*.pyo",
    "*.pyd",
)

# ---------------------------------------------------------------------------
# Directories that should never be traversed
# ---------------------------------------------------------------------------

IGNORE_DIRECTORIES = {
    ".git",
    ".venv",
    ".idea",
    ".vscode",
}


def remove_directories() -> int:
    """Remove generated directories.

    Returns:
        Number of directories removed.
    """
    removed = 0

    for path in PROJECT_ROOT.rglob("*"):
        if not path.is_dir():
            continue

        if path.name in IGNORE_DIRECTORIES:
            continue

        if path.name in DIRECTORIES_TO_REMOVE:
            print(f"Removing directory : {path.relative_to(PROJECT_ROOT)}")
            shutil.rmtree(path, ignore_errors=True)
            removed += 1

    return removed


def remove_files() -> int:
    """Remove generated files.

    Returns:
        Number of files removed.
    """
    removed = 0

    for pattern in FILE_PATTERNS:
        for file in PROJECT_ROOT.rglob(pattern):
            if any(part in IGNORE_DIRECTORIES for part in file.parts):
                continue

            print(f"Removing file      : {file.relative_to(PROJECT_ROOT)}")
            file.unlink(missing_ok=True)
            removed += 1

    return removed


def main() -> None:
    """Run project cleanup."""

    print_header("AstroLearn Project Cleanup")

    print_subheader("Removing Generated Directories")

    removed_dirs = remove_directories()

    print_subheader("Removing Generated Files")

    removed_files = remove_files()

    print_header("Cleanup Summary")

    print(f"Directories removed : {removed_dirs}")
    print(f"Files removed       : {removed_files}")

    print(
        f"\n{SUCCESS_COLOR}{PASS_ICON} Project cleanup completed successfully.{RESET}"
    )

    sys.exit(SUCCESS_EXIT_CODE)


if __name__ == "__main__":
    try:
        main()

    except KeyboardInterrupt:
        print(f"\n{ERROR_COLOR}{FAIL_ICON} Cleanup cancelled by user.{RESET}")
        sys.exit(FAILURE_EXIT_CODE)
