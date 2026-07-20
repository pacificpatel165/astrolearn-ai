# AstroLearn AI
## Developer Workflow

> **Purpose**
>
> This document defines the standard development workflow for AstroLearn AI.
> Every code change should follow this process to maintain code quality,
> architectural consistency, and project stability.

---

# Development Principles

The AstroLearn AI project follows these engineering principles:

- Domain-Driven Design (DDD)
- Clean Architecture
- Test-Driven Mindset
- Continuous Verification
- Small, Atomic Commits
- Production-Quality Code
- Documentation as Code

---

# Daily Development Workflow

The recommended workflow for every development session is shown below.

```
Pull Latest Changes
        │
        ▼
Implement Feature
        │
        ▼
Format Source Code
        │
        ▼
Run Verification
        │
        ▼
Review Changes
        │
        ▼
Commit Changes
        │
        ▼
Push to Repository
```

---


# Each development session follows this sequence.

1. Review IMPLEMENTATION_ROADMAP.md.
2. Confirm the current milestone.
3. Review previous Engineering Log entry.
4. Discuss architecture before implementation.
5. Implement one logical unit.
6. Execute:
   uv run python -m scripts.format
   uv run python -m scripts.verify
7. Update IMPLEMENTATION_ROADMAP.md.
8. Append a new entry to ENGINEERING_LOG.md.
9. Commit using Conventional Commits.

---

# Project Setup

Clone the repository.

```bash
git clone <repository-url>

cd astrolearn-ai
```

Install project dependencies.

```bash
uv sync
```

---

# Running the Application

Run the application.

```bash
uv run python main.py
```

---

# Developer Scripts

The project provides several helper scripts to automate common development tasks.

## Clean Project

Removes generated files and cache directories.

```bash
uv run python -m scripts.clean
```

Removes:

- `__pycache__`
- `.pytest_cache`
- `.mypy_cache`
- `.ruff_cache`
- `build`
- `dist`
- `htmlcov`

---

## Format Source Code

Automatically formats the project.

```bash
uv run python -m scripts.format
```

Runs:

- Ruff auto-fix
- Ruff formatter

---

## Verify Project

Runs all quality gates.

```bash
uv run python -m scripts.verify
```

Verifies:

- Ruff
- MyPy
- Pytest
- Configuration
- Logging
- Persistence
- Application Bootstrap
- Infrastructure Exceptions

---

# Recommended Development Cycle

Every feature should follow this cycle.

## 1. Implement

Write the smallest possible implementation.

---

## 2. Format

```bash
uv run python -m scripts.format
```

---

## 3. Verify

```bash
uv run python -m scripts.verify
```

---

## 4. Review

Inspect the modified files.

```bash
git diff
```

---

## 5. Commit

```bash
git add .

git commit -m "<message>"
```

---

## 6. Push

```bash
git push
```

---

# Quality Gates

Every commit should satisfy the following quality gates.

| Check | Required |
|---------|----------|
| Ruff | ✅ |
| MyPy | ✅ |
| Unit Tests | ✅ |
| Documentation Updated | ✅ |
| Architecture Preserved | ✅ |

A commit should **never** be pushed if any verification fails.

---

# Coding Standards

The project follows the following standards.

## Formatting

- Ruff Formatter

---

## Linting

- Ruff

---

## Static Type Checking

- MyPy

---

## Testing

- Pytest

---

## Documentation

Google-style docstrings.

Example:

```python
class Identity:
    """Represents a system identity.

    Attributes:
        identity_id:
            Unique identifier.
    """
```

---

# Project Structure

```
astrolearn-ai/

├── docs/
├── domains/
├── infrastructure/
├── platform/
├── scripts/
├── tests/
├── main.py
└── pyproject.toml
```

---

# Branch Strategy

Main development branch:

```
main
```

Future feature branches:

```
feature/<feature-name>

bugfix/<issue>

refactor/<area>

docs/<topic>
```

Examples:

```
feature/identity-domain

feature/question-domain

docs/developer-workflow
```

---

# Commit Convention

The project follows Conventional Commits.

Examples:

```
feat(identity): implement IdentityId value object

feat(tooling): add developer verification scripts

fix(logging): resolve duplicate console handler

refactor(identity): simplify email validation

docs(roadmap): update implementation roadmap

test(identity): add value object unit tests
```

---

# Before Every Commit

Run the following commands.

```bash
uv run python -m scripts.clean

uv run python -m scripts.format

uv run python -m scripts.verify
```

Only commit if all commands succeed.

---

# Pull Request Checklist

Before opening a pull request, ensure:

- [ ] Code formatted
- [ ] Ruff passes
- [ ] MyPy passes
- [ ] Tests pass
- [ ] Documentation updated
- [ ] Roadmap updated
- [ ] Architecture remains consistent

---

# Definition of Done

A task is complete only when:

- Implementation finished
- Tests written
- Verification passes
- Documentation updated
- Roadmap updated
- Code reviewed
- Commit created

---

# Useful Commands

Synchronize dependencies.

```bash
uv sync
```

Run tests.

```bash
uv run pytest
```

Run MyPy.

```bash
uv run mypy .
```

Run Ruff.

```bash
uv run ruff check .
```

Run Formatter.

```bash
uv run ruff format .
```

Verify everything.

```bash
uv run python -m scripts.verify
```

---

# Related Documentation

- `README.md`
- `IMPLEMENTATION_ROADMAP.md`
- Architecture Decision Records (ADR)
- Architecture Documentation

---

# Philosophy

AstroLearn AI is built with a long-term mindset.

We prioritize:

- Maintainability over shortcuts
- Readability over cleverness
- Simplicity over complexity
- Architecture over convenience
- Consistency over speed

Every contribution should improve the project without compromising these principles.