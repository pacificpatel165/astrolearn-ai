"""
Shared constants for AstroLearn AI developer tooling.

This module defines constants used by the developer utility scripts
such as verification, formatting, and cleanup.
"""

from __future__ import annotations

# ============================================================================
# Console Formatting
# ============================================================================

SECTION_WIDTH = 70

HEADER_LINE = "=" * SECTION_WIDTH
SUBHEADER_LINE = "-" * SECTION_WIDTH

# ============================================================================
# Status Icons
# ============================================================================

PASS_ICON = "✅"
FAIL_ICON = "❌"
INFO_ICON = "ℹ️"
WARNING_ICON = "⚠"

PASS_TEXT = "PASS"
FAIL_TEXT = "FAIL"

# ============================================================================
# Exit Codes
# ============================================================================

SUCCESS_EXIT_CODE = 0
FAILURE_EXIT_CODE = 1

# ============================================================================
# Terminal Colors (ANSI Escape Codes)
# ============================================================================

RESET = "\033[0m"
BOLD = "\033[1m"

BLACK = "\033[30m"
RED = "\033[31m"
GREEN = "\033[32m"
YELLOW = "\033[33m"
BLUE = "\033[34m"
MAGENTA = "\033[35m"
CYAN = "\033[36m"
WHITE = "\033[37m"

BRIGHT_BLACK = "\033[90m"
BRIGHT_RED = "\033[91m"
BRIGHT_GREEN = "\033[92m"
BRIGHT_YELLOW = "\033[93m"
BRIGHT_BLUE = "\033[94m"
BRIGHT_MAGENTA = "\033[95m"
BRIGHT_CYAN = "\033[96m"
BRIGHT_WHITE = "\033[97m"

# ============================================================================
# Theme Colors
# ============================================================================

HEADER_COLOR = BRIGHT_CYAN
SECTION_COLOR = BRIGHT_BLUE
SUCCESS_COLOR = BRIGHT_GREEN
WARNING_COLOR = BRIGHT_YELLOW
ERROR_COLOR = BRIGHT_RED
INFO_COLOR = BRIGHT_MAGENTA


# ============================================================================
# Common Commands
# ============================================================================

RUFF_CHECK = ["uv", "run", "ruff", "check", "."]
RUFF_CHECK_FIX = ["uv", "run", "ruff", "check", ".", "--fix"]
RUFF_FORMAT = ["uv", "run", "ruff", "format", "."]
MYPY = ["uv", "run", "mypy", "."]
PYTEST = ["uv", "run", "pytest", "-v"]

# ============================================================================
# Cache Directories
# ============================================================================

CACHE_DIRECTORIES = [
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    "htmlcov",
    "dist",
    "build",
]

# ============================================================================
# Cache File Patterns
# ============================================================================

CACHE_FILE_PATTERNS = [
    "*.pyc",
    "*.pyo",
]
