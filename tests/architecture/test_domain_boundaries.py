"""Architecture boundary tests.

These tests mechanically enforce ADR-001 ("Business domains depend only on
abstractions, never on infrastructure implementations") and the dependency
rule restated in every domain's own ARCHITECTURE.md: the domain layer must
never import infrastructure or framework code.

Without a test like this, that rule is only as strong as the next code
review. This makes it self-enforcing via `scripts.verify` / `pytest`
instead — a change that violates the boundary fails the build, not just a
future reviewer's attention.

Scope: only `domains/*/src/**/*.py` is checked. Test code under
`domains/*/tests/` is intentionally exempt — tests are allowed to reach
into infrastructure (e.g. a future integration test against a real
database), only the domain's own production code may not.
"""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

# Top-level module names that indicate an infrastructure or framework
# dependency has leaked into a domain layer. Extend this list as new
# infrastructure capabilities are introduced — see
# docs/architecture/infrastructure/ for the full planned catalog (Cache,
# Object Storage, Vector Store, AI Provider, Messaging, Scheduler,
# Observability) and docs/architecture/reference/Technology Stack.md for
# the concrete libraries each one is expected to use.
FORBIDDEN_IMPORTS: frozenset[str] = frozenset(
    {
        # Persistence
        "sqlalchemy",
        "psycopg",
        "alembic",
        # Web framework
        "fastapi",
        "starlette",
        "uvicorn",
        # Cache / messaging / background work
        "redis",
        "celery",
        # Object storage / vector store
        "minio",
        "boto3",
        "qdrant_client",
        # AI providers
        "google",
        "groq",
        "openai",
        # Generic network clients (a domain should never make its own
        # outbound HTTP calls)
        "httpx",
        "requests",
    }
)

_REPO_ROOT = Path(__file__).resolve().parents[2]
_DOMAINS_DIR = _REPO_ROOT / "domains"


def _domain_src_files() -> list[Path]:
    """Return every .py file under domains/*/src/, sorted for stable test IDs."""

    if not _DOMAINS_DIR.exists():
        return []

    return sorted(_DOMAINS_DIR.glob("*/src/**/*.py"))


def _top_level_import_names(source: str) -> set[str]:
    """Return the top-level module names a source file imports.

    Uses the AST rather than a text/regex search so that a forbidden name
    appearing in a comment, docstring, or string literal never produces a
    false positive or false negative. Relative imports (`from . import x`,
    level > 0) are ignored — those are intra-domain and never infra.
    """

    tree = ast.parse(source)
    names: set[str] = set()

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                names.add(alias.name.split(".")[0])
        elif isinstance(node, ast.ImportFrom):
            if node.module and node.level == 0:
                names.add(node.module.split(".")[0])

    return names


_DOMAIN_SRC_FILES = _domain_src_files()


@pytest.mark.parametrize(
    "file_path",
    _DOMAIN_SRC_FILES,
    ids=[str(p.relative_to(_REPO_ROOT)) for p in _DOMAIN_SRC_FILES],
)
def test_domain_source_file_has_no_infrastructure_imports(file_path: Path) -> None:
    """No file under domains/*/src/ may import infrastructure/framework code."""

    source = file_path.read_text(encoding="utf-8")
    imported = _top_level_import_names(source)

    forbidden_found = imported & FORBIDDEN_IMPORTS

    assert not forbidden_found, (
        f"{file_path.relative_to(_REPO_ROOT)} imports infrastructure code "
        f"forbidden in the domain layer: {sorted(forbidden_found)}. "
        "See ADR-001 — domains depend only on abstractions, never on "
        "infrastructure implementations."
    )


def test_at_least_one_domain_source_file_was_checked() -> None:
    """Guard against this test suite silently checking zero files.

    If domains/*/src/ is ever renamed or restructured, the parametrized
    test above would collect zero cases and pass trivially, giving false
    confidence that the boundary is intact. This test fails loudly instead.
    """

    assert len(_DOMAIN_SRC_FILES) > 0
