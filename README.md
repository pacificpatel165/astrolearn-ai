# AstroLearn AI

An astronomy learning platform built as a hands-on Domain-Driven Design + Clean Architecture teaching project — a FastAPI backend and a SvelteKit frontend, built one small, discussed-before-coded batch at a time.

Learners can browse curated astronomy content, ask open-ended questions answered by a retrieval-augmented chatbot, generate quizzes and flashcards, track their own progress, and check NASA's daily Astronomy Picture of the Day. Admins curate the knowledge base (Facts and uploaded Documents), moderate accounts, and promote good chatbot answers into permanent, curated Facts.

**Status: feature-complete for its teaching scope, with CI on every push.** See [Project status](#project-status) below for exactly what that means and what's deliberately out of scope.

> For the detailed, batch-by-batch history of *why* things are built the way they are, see [`docs/development/MASTER_PROGRESS.md`](docs/development/MASTER_PROGRESS.md) — the single source of truth for what's done, in progress, and next. For the full architecture library (vision, ADRs, domain model, principles), start at [`docs/README.md`](docs/README.md).

---

## How it works

Two diagrams below walk through the same platform from two different seats — what an Admin can do that a Student can't, and how a Student's question actually gets answered.

### Admin flow

Curating content (direct Facts and uploaded Documents), moderating accounts, and reviewing learning activity.

![Admin flow diagram](docs/diagrams/admin-flow.svg)

### Student flow

Asking questions against a retrieval-augmented chatbot with a confidence guard, resuming conversations, and studying with generated quizzes/flashcards.

![Student flow diagram](docs/diagrams/student-flow.svg)

Both diagrams are plain SVG files under [`docs/diagrams/`](docs/diagrams/) — open them directly in a browser, or view them inline wherever this README renders (GitHub, GitLab, and most Markdown viewers render a referenced `.svg` as an image, the same as a `.png`).

---

## Architecture at a glance

- **Domain-Driven Design + Clean Architecture**: each bounded context (`domains/<name>/src/`) holds its own aggregates, value objects, ports (repository/service interfaces), and domain exceptions, with zero dependency on any framework or infrastructure detail.
- **Application layer** (`apps/<name>/use_cases/`): orchestrates one domain's aggregates/ports per use case — no business rules of their own, no direct database/HTTP/Celery knowledge. `apps/<name>/composition.py` is the one place per domain allowed to wire real infrastructure adapters to those ports.
- **Infrastructure** (`infrastructure/`): the concrete adapters — SQLAlchemy repositories, the Qdrant vector store client, the MinIO object storage client, the Celery task queue, the Groq/Gemini LLM clients.
- **API** (`apps/api/`): one FastAPI app composing every domain's routers, with a per-domain exception-to-HTTP-status translation layer (`apps/api/errors.py`) rather than routers handling their own errors.
- **Web** (`apps/web/`): a SvelteKit 5 (runes) frontend — server-rendered pages, a thin `authedFetch` wrapper around the API, no client-side route guards (every Admin-only action is enforced by the API itself; the GUI only hides links a caller's role wouldn't pass anyway).

Seven bounded contexts exist today: **Identity** (accounts, roles, auth), **Knowledge** (Facts, Documents, Chunks), **AI Intelligence** (embedding, vector search, LLM generation), **Conversation** (multi-turn chat with stored history), **Assessment** (generated quizzes/flashcards), **Analytics** (quiz-attempt tracking and progress rollups), and **Integration** (NASA's Astronomy Picture of the Day, cached and Admin-refreshable).

Full rationale for every non-trivial architectural choice lives in [`docs/architecture/adr/`](docs/architecture/adr/) (ADR-001 through ADR-013 so far).

---

## Tech stack

| Layer | Choice |
|---|---|
| Backend | Python 3.13+, FastAPI, SQLAlchemy, Alembic |
| Database | PostgreSQL |
| Background processing | Celery + Redis |
| Object storage | MinIO (raw uploaded Documents) |
| Vector search | Qdrant (Facts + Document Chunks, shared index) |
| Embeddings | `sentence-transformers`, local/CPU, no hosted-API cost |
| LLM generation | Groq (default) / Gemini, both pluggable via a single `LLMClient` port |
| Frontend | SvelteKit 5 (runes), TypeScript, Vite, Vitest |
| External data | NASA Astronomy Picture of the Day API |
| Package management | `uv` (Python), `npm` (frontend) |
| CI | GitHub Actions — [`.github/workflows/ci.yml`](.github/workflows/ci.yml), backend + frontend, on every push/PR to `main` |

---

## Getting started

### Prerequisites

- Docker + Docker Compose
- `uv` (for running Python tooling — tests, mypy, ruff — outside the containers)
- Node.js + `npm` (for frontend tooling outside the container)

### 1. Configure environment

```bash
cp .env.example .env
cp apps/web/.env.example apps/web/.env
```

Fill in the values `.env` asks for (database credentials, JWT secret, LLM provider API key, etc.). See `docs/architecture/infrastructure/Configuration.md` for what each setting controls.

### 2. Start the stack

```bash
docker compose up -d --build
```

This starts Postgres, the FastAPI API, the Celery worker, Redis, MinIO, Qdrant, and the SvelteKit web app together. `docker-compose.override.yml` is auto-merged in by default, giving you live-reload dev mode (bind-mounted source, no rebuild needed for an ordinary code edit) — the web app is then served at `http://localhost:5173`. For the plain built image instead (`http://localhost:3000`), run `docker compose -f docker-compose.yml up -d --build` explicitly.

### 3. Run database migrations

```bash
docker compose exec api uv run alembic upgrade head
```

### 4. Seed an Admin account

```bash
docker compose exec -e SEED_ADMIN_EMAIL=admin@example.com -e SEED_ADMIN_PASSWORD=change-me \
  -e SEED_ADMIN_NAME=Admin \
  api uv run python -m scripts.seed_admin
```

Idempotent — safe to re-run. Every other account registers as a Student and needs that seeded Admin's approval (`Pending approvals` in the sidebar) before it can log in.

### 5. Open the app

Visit `http://localhost:5173` (dev mode) or `http://localhost:3000` (built image), log in as the seeded Admin, and start uploading content or asking questions.

---

## Developer workflow

Day-to-day commands, grouped by what you're actually doing. The backend ones lean on this project's own `scripts/` package rather than raw tool invocations — one command instead of remembering four.

### Docker (the stack itself)

```bash
docker compose up -d --build     # start/rebuild everything (Postgres, api, worker, redis, minio, qdrant, web)
docker compose up -d postgres    # start just one service
docker compose logs -f api       # tail a service's logs (also: worker, web, postgres)
docker compose exec api bash     # shell into a running container
docker compose down              # stop everything (named volumes survive)
docker compose down -v           # stop everything AND wipe the volumes (full reset)
```

### Alembic (database migrations)

```bash
docker compose exec api uv run alembic upgrade head              # apply all pending migrations
docker compose exec api uv run alembic revision --autogenerate -m "describe the change"  # generate a new migration from model changes
docker compose exec api uv run alembic downgrade -1              # roll back one migration
docker compose exec api uv run alembic history                   # list migrations
```

Migrations are never run automatically on container start (see `Dockerfile.api`) — always an explicit step, so a bad migration never blocks the container from coming up at all.

### Backend: format, verify, clean

These are the project's own consolidated scripts (`scripts/`), run with `uv` — either against a locally-running Python (matching `pyproject.toml`'s `>=3.13`) or with `docker compose exec api` in front if you'd rather run them inside the container.

```bash
uv run python -m scripts.format          # Ruff auto-fix + Ruff format — run before every commit
uv run python -m scripts.verify          # the full quality gate: ruff, mypy, pytest, plus infra verifiers
uv run python -m scripts.verify all      # same as above, explicit
uv run python -m scripts.clean           # remove __pycache__, .pytest_cache, .mypy_cache, .ruff_cache, htmlcov, build, dist, .coverage
```

`scripts.verify` is a registry of checks, not just a pytest wrapper — `all` runs every one of them: Ruff Check, MyPy, Pytest, and infra verifiers for Configuration, Logging, Persistence, Object Storage, Vector Store, Celery Broker, Application Bootstrap, and Infrastructure Exceptions. Any single check can be run on its own:

```bash
uv run python -m scripts.verify ruff            # lint only
uv run python -m scripts.verify mypy            # type-check only
uv run python -m scripts.verify pytest          # unit + integration tests only
uv run python -m scripts.verify persistence     # confirms the DB is actually reachable and migrated
uv run python -m scripts.verify vector-store    # confirms Qdrant is reachable
uv run python -m scripts.verify object-storage  # confirms MinIO is reachable
uv run python -m scripts.verify celery          # confirms the Redis broker is reachable
uv run python -m scripts.verify config          # confirms required env vars are set
uv run python -m scripts.verify logging         # confirms logging is configured
uv run python -m scripts.verify application     # confirms the app bootstraps end-to-end
uv run python -m scripts.verify exceptions      # confirms domain exceptions map to the right HTTP statuses
```

Most integration tests (`pytest`, plus the `persistence`/`vector-store`/`object-storage`/`celery` verifiers) skip themselves — rather than fail — when their real dependency isn't reachable, so running `scripts.verify all` against a partial local setup (e.g. Docker not running) still gives a useful signal instead of a wall of failures.

Two scripts are deliberately **not** part of `scripts.verify` because they don't fit "one-shot check":

```bash
uv run python -m scripts.run_uvicorn_and_web   # runs the API (uvicorn --reload) and the web app (npm run dev) together, foreground — Ctrl+C stops both
uv run python -m scripts.verify_ai_provider    # makes a real Groq/Gemini API call — run by hand only, it spends real quota
```

`run_uvicorn_and_web` is the local (non-Docker) way to manually exercise the full GUI against live-reloading backend and frontend at once — useful when Docker's rebuild cycle is too slow for the change you're making.

### Frontend (`apps/web`)

```bash
cd apps/web
npm run check    # svelte-kit sync + svelte-check (type errors)
npm run lint     # prettier --check + eslint
npm run format   # prettier --write
npm test         # vitest --run (one-shot)
npm run test:unit  # vitest (watch mode)
```

### Before opening a PR / calling a batch done

```bash
uv run python -m scripts.format
uv run python -m scripts.verify all
cd apps/web && npm run check && npm run lint && npm test && cd -
```

---

## Documentation map

| Looking for… | Go to |
|---|---|
| What's been built, session by session, and why | [`docs/development/MASTER_PROGRESS.md`](docs/development/MASTER_PROGRESS.md) |
| The full documentation portal (Vision, ADRs, Principles, Engineering Journey) | [`docs/README.md`](docs/README.md) |
| A specific architectural decision | [`docs/architecture/adr/`](docs/architecture/adr/) |
| The domain model / bounded-context map | [`docs/architecture/domains/`](docs/architecture/domains/) |
| Coding/engineering standards | [`docs/engineering/`](docs/engineering/) |

---

## Project status

All ten roadmap milestones have been touched; the platform is feature-complete for what this project set out to teach — DDD/Clean Architecture across a real multi-domain system, with genuine infrastructure (Postgres, Redis, MinIO, Qdrant, Celery) rather than mocks, and now CI enforcing it on every push. What that does and doesn't include:

**Delivered and working end to end:** account registration/approval/roles (Identity), Fact and Document curation with async processing into searchable Chunks (Knowledge), embeddings + vector search + pluggable Groq/Gemini generation (AI Intelligence), a retrieval-augmented chatbot with a confidence guard, stored multi-turn history, and promoting good answers into Facts (Conversation), generated quizzes/flashcards with caching (Assessment), Admin-facing progress/pass-rate analytics with pagination, filtering, and a chart (Analytics), NASA's Astronomy Picture of the Day cached and Admin-refreshable (Integration), and a GitHub Actions pipeline running the real test suite against real service containers on every push (Deployment, scoped to CI — see below).

**Deliberately out of scope, not forgotten:**
- **Live hosting.** Milestone 10 (Deployment) was explicitly narrowed to CI only, by choice, on 2026-09-08 — no public URL exists. Free-tier hosting research (Render/Neon/Upstash/Cloudflare R2/Qdrant Cloud, plus a `pgvector`-on-Postgres alternative to a separate vector service) is preserved in `docs/development/MASTER_PROGRESS.md`'s Deployment section if this gets picked back up later.
- **Learning Domain (Milestone 6).** Never started — the original domain sketch assumed it would exist before Analytics did; Analytics ended up built first and reports directly instead. Revisit only if a real need for a distinct Learning bounded context shows up.
- **Identity's Verify Identity / Reset Password use cases (UC-002/UC-005).** Both need a token-generation-and-redemption capability that was never built, tracked since Batch-07. Reasonable to leave deferred for a $0-budget project with no email provider wired up.
- **Milestone 4 (Infrastructure) as its own tracked milestone** never got dedicated batches — its scope was absorbed into each domain's own persistence/Docker work as it came up, rather than done as a separate up-front phase.

The full batch-by-batch history — including two real incidents (a 2026-08-31 data-loss bug in the test-database safety net, and a Dockerfile audit that found two real gaps before Deployment) and how each was found, disclosed, and fixed — lives in [`docs/development/MASTER_PROGRESS.md`](docs/development/MASTER_PROGRESS.md).

---

## License

Personal learning project — no license has been chosen yet.
