# Developer Workflow

**Project:** AstroLearn AI  
**Version:** 1.0  
**Last Updated:** August 2026

---

# 1. Purpose

This document describes the standard development workflow for AstroLearn AI.

Its purpose is to ensure that every developer follows a consistent process while developing, testing, and maintaining the project. Following this workflow helps maintain high code quality, reduces integration issues, and ensures that every change meets the project's engineering standards.

This document focuses on **how developers work on the project**, not how the application is implemented.

---

# 2. Development Philosophy

AstroLearn AI follows a quality-first development approach.

Every code change should satisfy the following principles:

- Keep changes small and focused.
- Write readable and maintainable code.
- Prefer clarity over cleverness.
- Verify every change before committing.
- Keep the repository in a clean and buildable state.
- Fix issues immediately instead of postponing them.

The goal is that the repository should always remain in a releasable state.

---

# 3. Prerequisites

Before contributing, ensure the following software is installed.

| Tool | Purpose |
|-------|----------|
| Python 3.13+ | Application Runtime |
| uv | Package and Environment Management |
| Git | Version Control |
| Docker Desktop (with Compose) | Postgres, and optionally the API/web containers |
| Node.js 20+ / npm | `apps/web` (SvelteKit frontend) |
| Visual Studio Code (Recommended) | IDE |

Refer to the project setup guide if any prerequisite is missing.

---

# 4. Project Structure

The repository is organized to separate business logic from infrastructure and developer tooling.

```
astrolearn-ai/
│
├── apps/
├── deployment/
├── docs/
├── domains/
├── platform/
├── scripts/
├── tests/
├── tools/
├── pyproject.toml
└── README.md
```

The `scripts` directory contains developer utilities such as formatting, cleaning, and verification.

---

# 5. First-Time Setup

Clone the repository.

```bash
git clone <repository-url>
cd astrolearn-ai
```

Synchronize the development environment.

```bash
uv sync
```

Verify the installation.

```bash
uv run python -m scripts.verify all
```

If verification completes successfully, the development environment is ready.

---

# 6. Daily Development Workflow

The recommended daily workflow is shown below.

```
Start Work
      │
      ▼
Pull Latest Changes
      │
      ▼
Sync Dependencies
      │
      ▼
Create Feature Branch
      │
      ▼
Implement Changes
      │
      ▼
Format Code
      │
      ▼
Verify Project
      │
      ▼
Run Tests
      │
      ▼
Review Changes
      │
      ▼
Commit
      │
      ▼
Push
```

Following this sequence ensures that every commit meets the project's quality standards.

---

# 7. Common Developer Commands

## Synchronize Dependencies

```bash
uv sync
```

---

## Format Source Code

```bash
uv run python -m scripts.format
```

---

## Verify the Entire Project

```bash
uv run python -m scripts.verify all
```

---

## Run a Specific Verification

Examples:

```bash
uv run python -m scripts.verify ruff

uv run python -m scripts.verify mypy

uv run python -m scripts.verify pytest

uv run python -m scripts.verify config
```

---

## Clean Temporary Files

```bash
uv run python -m scripts.clean
```

---

## Execute Unit Tests

```bash
uv run pytest -v
```

---

# 8. Recommended Git Workflow

Create a feature branch before starting development.

```bash
git checkout -b feature/<feature-name>
```

Example:

```bash
git checkout -b feature/user-authentication
```

After implementation:

```bash
git status

git add .

git commit -m "Add user authentication service"

git push
```

Small, focused commits are preferred over large commits containing unrelated changes.

---

# 9. Pre-Commit Checklist

Before every commit, verify the following checklist.

- [ ] Code has been formatted.
- [ ] Verification completed successfully.
- [ ] Unit tests pass.
- [ ] No debug code remains.
- [ ] Documentation updated if required.
- [ ] Commit message clearly describes the change.

Never commit code that fails verification.

---

# 10. Typical Development Session

A typical feature implementation session may look like this.

```bash
git pull

uv sync

git checkout -b feature/example-feature

# Implement feature

uv run python -m scripts.format

uv run python -m scripts.verify all

uv run pytest -v

git status

git add .

git commit -m "Implement example feature"

git push
```

---

# 11. Troubleshooting

## Verification Failed

Run the specific verification to identify the issue.

Example:

```bash
uv run python -m scripts.verify ruff
```

Correct the reported issues and rerun:

```bash
uv run python -m scripts.verify all
```

---

## Formatting Issues

Run:

```bash
uv run python -m scripts.format
```

---

## Dependency Issues

Synchronize the environment again.

```bash
uv sync
```

---

## Test Failures

Execute the test suite.

```bash
uv run pytest -v
```

Resolve failures before committing.

---

# 12. Best Practices

- Develop one feature at a time.
- Keep functions small and focused.
- Prefer descriptive variable names.
- Avoid unnecessary complexity.
- Update documentation alongside code changes.
- Verify changes before committing.
- Keep the repository clean.
- Write code for readability first.
- Leave the project in a better state than you found it.

---

# 13. Docker Compose, Migrations, and Running the App

These landed well after this document's original sections — Postgres,
the FastAPI backend, and the SvelteKit frontend are all containerized
now. See the root `README.md`'s own "Getting Started" section for the
full first-time setup (env files, seeding an Admin, etc.); this section
is the quick-reference version for day-to-day use.

## Start the stack

```bash
docker compose up -d --build
```

`docker-compose.override.yml` is auto-merged in, so this runs in
live-reload dev mode by default (host edits take effect without a
rebuild). Postgres, `api` (http://localhost:8000), and `web`
(http://localhost:5173) all start.

To run only Postgres in Docker and the API/web natively on your host:

```bash
docker compose up -d postgres
uv run uvicorn apps.api.main:app --reload
# in a second terminal:
cd apps/web && npm run dev
```

## Apply migrations

**Never automatic** — not on container start, not on `docker compose
up`. Run this yourself whenever a new revision lands under
`alembic/versions/`:

```bash
uv run alembic upgrade head
```

Skipping this after pulling new migrations is the most common cause of
a page that looks broken ("Could not save/load...") despite the code
itself being correct — the table just doesn't exist yet.

## Rebuild after a Dockerfile/Compose change

```bash
docker compose down
docker compose up -d --build
```

`--build` is required — without it, Compose reuses the already-built
image and silently ignores your Dockerfile/Compose edits.

## Still genuinely future

- Redis / Celery background task processing (Redis is configured in
  `.env`/Compose-adjacent settings but nothing consumes it yet).
- A formal release/deployment workflow.
- Continuous Integration (CI) / Continuous Delivery (CD).

These will get their own sections once they're real, same as this one
just did.

---

# Summary

The standard development cycle is:

```
Pull
 ↓
Sync
 ↓
Develop
 ↓
Format
 ↓
Verify
 ↓
Test
 ↓
Review
 ↓
Commit
 ↓
Push
```

Following this workflow ensures consistent quality across the AstroLearn AI project and helps maintain a stable, reliable, and production-ready codebase.