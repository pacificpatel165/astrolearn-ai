# 🚀 AstroLearn AI

> **Scalable AI Learning Platform built using Domain-Driven Design (DDD), Clean Architecture and Modern AI Engineering.**

| Item | Value |
|------|-------|
| **Status** | 🚧 Active Development |
| **Architecture** | Domain-Driven Design + Clean Architecture |
| **Python** | 3.13+ |
| **Package Manager** | uv |

---

## 📖 Vision

AstroLearn AI is a modular and scalable AI-powered learning platform designed to provide an intelligent learning experience through modern software architecture and AI technologies.

The project is being developed as a long-term learning initiative to explore:

- Enterprise Software Engineering
- Domain-Driven Design (DDD)
- Clean Architecture
- AI System Development

---

## 🎯 Release 1.0 Goals

- 📚 Knowledge Management
- 🤖 AI-powered Question Answering
- 📝 Personalized Learning Plans
- 📊 Assessments & Analytics
- 🌍 External Knowledge Integrations (NASA, ESA, NCERT)

---

## 🏗 Technology Stack

| Category | Technology |
|----------|------------|
| Language | Python 3.13+ |
| Package Manager | uv |
| Web Framework | FastAPI |
| Database | PostgreSQL |
| Cache / Broker | Redis |
| Object Storage | MinIO |
| Vector Database | Qdrant |
| Background Processing | Celery |
| AI Provider | Gemini |
| Containerization | Docker Compose |

---

## 🚧 Current Progress

| Epic | Status |
|------|:------:|
| Architecture Blueprint | ✅ |
| Implementation Foundation | ✅ |
| Platform Foundation | ✅ |
| Business Domains | 🚧 In Progress |
| AI Intelligence | 🚧 In Progress |
| Release 1.0 | ⏳ |

For the real, batch-by-batch breakdown behind this table, see
`docs/development/MASTER_PROGRESS.md`.

---

## 🛠 Getting Started

### Prerequisites

| Tool | Purpose |
|------|---------|
| Python 3.13+ | Application runtime |
| [uv](https://docs.astral.sh/uv/) | Python package/environment management |
| Docker Desktop (with Compose) | Postgres, and optionally the API/web containers |
| Node.js 20+ / npm | `apps/web` (SvelteKit frontend) |

### 1. Clone and configure environment variables

```bash
git clone <repository-url>
cd AstroLearn-AI

cp .env.example .env
cp apps/web/.env.example apps/web/.env
```

Edit `.env` at minimum: set a real `AUTH__SECRET_KEY` (generate one with
`python -c "import secrets; print(secrets.token_urlsafe(32))"`), and a
`PERSISTENCE__PASSWORD` of your choice. Everything else has a working
default for local development. `AI_PROVIDER__SKIP_LLM_CALLS=true` is on
by default — leave it as-is unless you have a real Groq/Gemini API key
and want actual generated quiz/flashcard content instead of a stub
response (see `.env.example`'s own comments for where to get free-tier
keys).

### 2. Start Postgres (and optionally the API/web containers) via Docker Compose

```bash
docker compose up -d --build
```

This starts Postgres, the FastAPI backend, and the SvelteKit web app.
`docker-compose.override.yml` is auto-merged in, so the `api`/`web`
containers run in live-reload dev mode by default (edits on your host
take effect without a rebuild). The web app is served at
**http://localhost:5173** in this mode (Vite's dev server).

If you'd rather run the API/web natively on your host (e.g. for
debugging) and only use Docker for Postgres:

```bash
docker compose up -d postgres
```

Either way, Postgres alone is enough to keep going — `uv run uvicorn`
(below) works against it regardless of whether the containerized `api`
service is also running.

### 3. Apply database migrations

Migrations are **never** run automatically — not on container start,
not on `docker compose up`. Run this yourself any time the schema
changes (a new Alembic revision was added under `alembic/versions/`):

```bash
uv sync
uv run alembic upgrade head
```

Forgetting this step is the most common way to see a working page
suddenly throw "Could not save/load..." errors — the API and GUI code
can be perfectly correct while the underlying table simply doesn't
exist yet.

### 4. Seed the first Admin identity

There is no HTTP endpoint that can create an Admin (self-registration
is deliberately restricted to Student/Parent/Teacher) — this script is
the only way one gets created:

```bash
SEED_ADMIN_EMAIL=admin@example.com SEED_ADMIN_PASSWORD=admin-123 \
  uv run python -m scripts.seed_admin
```

Idempotent — safe to re-run; it's a no-op if that email already has an
Admin identity.

### 5. Run the backend (if not already running via Docker)

```bash
uv run uvicorn apps.api.main:app --reload
```

Serves at **http://localhost:8000** (interactive API docs at
`/docs`). Skip this if you started the containerized `api` service in
step 2.

### 6. Run the frontend (if not already running via Docker)

```bash
cd apps/web
npm install
npm run dev
cd -
```

Serves at **http://localhost:5173**. Skip this if you started the
containerized `web` service in step 2.

---

## ✅ Verifying a Change

Run these before committing — same checklist every batch in this
project has been closed against (see
`docs/development/DEVELOPER_WORKFLOW.md` for the full daily workflow).

### Backend

```bash
uv run python -m scripts.format
uv run python -m scripts.verify all
uv run pytest -v

# Optional, deeper smoke tests:
uv run python -m scripts.verify_identity_vertical
```

Integration tests under `tests/infrastructure/persistence/` and
`apps/api/tests/` are non-hermetic — they skip themselves automatically
if Postgres isn't reachable at the `PERSISTENCE__*` settings in `.env`,
rather than failing the whole `pytest` run.

### Frontend (apps/web)

```bash
cd apps/web
npm run format
npm run check
npm run lint
npm run test
cd -
```

### Docker sanity check (whenever `Dockerfile.api`,
`Dockerfile.web`, or `docker-compose*.yml` changed)

```bash
docker compose down
docker compose up -d --build
```

`--build` is required — `docker compose up -d` alone reuses whatever
image was already built and won't pick up Dockerfile/Compose changes.

---

## 📚 Documentation

Project documentation lives in this repository under `docs/`, not
Confluence:

- `docs/architecture/` — Architecture Handbook, ADRs, domain model,
  business capability map, principles, and reference material.
- `docs/development/MASTER_PROGRESS.md` — the single source of truth
  for what's actually been built, batch by batch, including pending/
  next-step tracking. Read this first for current project state.
- `docs/development/DEVELOPER_WORKFLOW.md` — day-to-day developer
  workflow (formatting, verification, git flow, troubleshooting).
- `docs/development/LEARNING_LOG.md` — the narrative behind decisions:
  what was learned, why a given approach was chosen.
- `docs/engineering/journey/` — a chronological write-up of the build,
  foundation through current milestones.

---

## 📄 License

License will be added before the first public release.