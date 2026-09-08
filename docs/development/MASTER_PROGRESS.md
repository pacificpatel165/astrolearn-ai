# AstroLearn AI - Master Progress

> **This is the single source of truth for implementation status.**
> `IMPLEMENTATION_ROADMAP.md` is kept for historical milestone numbering
> and ADR reference only — its live status fields are deprecated in favor
> of this file. For the narrative behind each change (what we learned,
> why we made a decision), see `LEARNING_LOG.md`.

## ⚠️ Incident (2026-08-31): real dev database wiped by `pytest` run inside Docker

Every `docker compose exec api uv run pytest ...` run this session
(Batches 18-19's verification, including the "13 passed" run that
looked clean) actually ran the full suite — teardown included —
against the **real** `astrolearn` database, not the isolated
`astrolearn_test` one. Root cause and fix are documented in full in the
root `conftest.py`'s own docstring (search that file for "Second
critical fix"); short version: `docker-compose.yml`'s `api` service
injects `.env`'s `PERSISTENCE__DATABASE=astrolearn` as a real OS env
var before Python starts, which silently defeated the
`os.environ.setdefault(...)` override this file relied on to point
tests at `astrolearn_test` instead — that override only ever worked by
accident, for host-run `pytest`, never for `docker compose exec`.

Confirmed real impact: `identities` (and by the same mechanism, every
other table this suite's various teardowns clear — `roles`, `facts`,
`quizzes`, `flashcards`, `quiz_attempts`, `chunks`, `documents`,
`messages`, `conversations`, `apod_cache`) was emptied for real. This
is data loss, not just a scare — the seeded Admin, any real Student
accounts, and any Facts/Documents added through the GUI are gone unless
Prashant has an out-of-band backup. Recovery (re-run migrations,
re-seed Admin, manually re-add any Facts/Documents/accounts that
mattered) is Prashant's own call on how much to reconstruct.

Fixed in `conftest.py` two ways: direct env-var assignment instead of
`setdefault` (this file's override must always win, unconditionally),
plus a fail-fast assertion right after it — if `PERSISTENCE__DATABASE`
doesn't resolve to `astrolearn_test`, `pytest` now refuses to collect a
single test rather than silently running against whatever it actually
resolved to.

**Same incident, second discovery:** the identical mechanism also
affected `AI_PROVIDER__SKIP_LLM_CALLS` (`.env` hardcodes it to `false`,
same `env_file` pre-injection) — meaning every `docker compose exec api
uv run pytest ...` run of the Assessment/AI Intelligence tests was
*also* silently calling the real Groq API instead of `StubLLMClient`,
confirmed when `test_skips_every_fact_under_the_stub_llm_client` came
back with a real generated flashcard even after the direct-assignment
fix above. Added a `get_settings.cache_clear()` call right after the
override loop (in case `@lru_cache`d `get_settings()` had already been
called, and therefore cached, before the override ran) plus a matching
fail-fast assertion for this key too. **Real Groq quota impact:**
every Assessment/AI Intelligence test run via `docker compose exec`
this session burned real `1,000 req/day` Groq quota instead of using
the stub — worth checking your Groq dashboard if you're near the daily
cap unexpectedly.

Going forward, `docker compose exec api uv run pytest` and `uv run
pytest` (host) should both be safe on every override this file makes.

**Confirmed fixed (2026-08-31), via a temporary diagnostic log line at
the exact `build_llm_client()` decision point:** after the
direct-assignment + `cache_clear()` fix, `skip_llm_calls` correctly
resolved to `True` and `StubLLMClient` was used —
`test_skips_every_fact_under_the_stub_llm_client` passed. It took one
extra `docker compose exec` cycle after the fix landed before this was
visible, most likely explained by Python's timestamp-based bytecode
cache invalidation being coarser than back-to-back edits on this
repo's WSL2 bind-mounted path — not fully confirmed as the exact
mechanism, but consistent with everything observed. The temporary
diagnostic logging (in `apps/ai_intelligence/composition.py` and this
file) has been removed now that the fix is confirmed; the permanent
fix (direct assignment + `cache_clear()` + the `get_settings()`-based
fail-fast assertions) remains.

## Overall Progress

| Milestone | Status |
|-----------|--------|
| 1. Project Foundation | ✅ |
| 2. Developer Tooling | 🚧 |
| 3. Identity Domain | 🟡 |
| 4. Infrastructure | ⬜ |
| 5. Knowledge Domain | 🚧 |
| 6. Learning Domain | ⬜ |
| 7. Assessment Domain | 🚧 |
| 8. AI Intelligence | 🚧 |
| 9. Integration Domain | ✅ |
| 10. Deployment | ✅ (CI only — live hosting deliberately descoped, 2026-09-08) |
| 11. Analytics Domain | 🚧 |
| 12. Conversation Domain (ADR-012) | 🚧 |

## Project Status — Closed 2026-09-08

Prashant asked to close out the project with notes, once CI (Milestone
10, Batch 01) went fully green. This section is the closing summary;
everything below it (Session 1 onward) is the full batch-by-batch
history that got here — kept, not replaced, since the "why" behind
each decision is most of this project's actual teaching value.

**What's delivered, end to end:** Identity (accounts, roles,
approval, auth), Knowledge (Facts + Documents processed async into
searchable Chunks), AI Intelligence (embeddings, vector search,
pluggable Groq/Gemini generation), Conversation (a retrieval-augmented
chatbot with a confidence guard, stored multi-turn history, promoting
good answers into Facts), Assessment (generated, cached
quizzes/flashcards), Analytics (Admin progress/pass-rate reporting
with pagination, filtering, a chart), Integration (NASA's Astronomy
Picture of the Day, cached, Admin-refreshable), and Deployment
(GitHub Actions CI — ruff/mypy/alembic/pytest against real service
containers, plus prettier/eslint/svelte-check/vitest — on every push).
`README.md` carries the same summary for anyone opening the repo cold,
not just this internal tracking doc.

**Deliberately out of scope, not forgotten** (full reasoning for each
lives inline further down this file, at the batch that raised it):
live hosting (Milestone 10 was explicitly narrowed to CI only,
2026-09-08 — the free-tier hosting research done that session is
preserved in this file's "Session 3 — Deployment" section below in
case it's picked back up later); the Learning Domain (Milestone 6,
never started — Analytics absorbed its intended role); Identity's
Verify Identity / Reset Password use cases (UC-002/UC-005, both
blocked on a token capability never built, reasonable to defer for a
$0-budget project with no email provider); Milestone 4 (Infrastructure)
as a standalone tracked milestone (its scope was absorbed into each
domain's own persistence/Docker work as it came up, never done as a
separate up-front phase — which is why it's still shown `⬜` in the
table above despite the infrastructure it describes very much
existing).

**Two real incidents happened and are documented in full, not
glossed over:** a 2026-08-31 bug in the test-database safety net that
caused real pytest runs to silently target the real dev database
(this file's own opening section, above the Overall Progress table);
and a pre-Deployment Dockerfile audit that found two real gaps
(`apps/integration`/`scripts/` both missing from the production image)
before they could have broken a real deployment. Both were found,
disclosed, fixed, and verified — the pattern held for the CI work
too: four real, disclosed bugs (a stale eslint rule never run before,
a GitHub Actions platform limitation with MinIO, missing Playwright
browsers, missing required settings fields) surfaced and fixed across
this session's first few real CI runs, all documented at the
Deployment Batch 01 write-up below.

## Pending / Next Steps

Read this before picking up new work. Confirmed with Prashant
(2026-08-14) as a three-session plan, in order — later sessions are
deliberately not scoped into batches yet, since the design discussion
for the Document/Chunk vertical is meant to happen fresh at the start
of Session 2, not be pre-decided here.

### Session 1 — Groq model migration + Assessment Batch-05 — ✅ fully closed 2026-08-14

**1. Groq model migration — ✅ fully done and verified 2026-08-14.**
Groq's email (received by Prashant, 2026-08-14): **`llama-3.1-8b-instant`
is decommissioned August 16, 2026** — requests to it stop being served
after that date. Groq's recommended replacement: **`openai/gpt-oss-20b`**
(confirmed exact Groq API model id via web search — GPT-OSS 20B,
OpenAI's open-weight MoE model, served through Groq's existing
`chat.completions` API, same call shape `groq_llm_client.py` already
uses). Done:
   - `AI_PROVIDER__GROQ_MODEL` → `openai/gpt-oss-20b` in both `.env`
     and `.env.example`. `groq_llm_client.py` needed no code change —
     model name is constructor-injected, `apps/ai_intelligence/
     composition.py` is the one place that reads the setting.
   - `.env.example`'s AI Provider comment block, `groq_llm_client.py`'s
     module docstring, and `AIProviderSettings`' class docstring
     (`infrastructure/config/settings.py`) all updated off the old
     model name.
   - Free-tier limits for `openai/gpt-oss-20b` confirmed directly from
     Groq's own docs (console.groq.com/docs/rate-limits, fetched
     2026-08-14), not assumed: **30 RPM / 1,000 RPD / 8K TPM / 200K
     TPD** — a real drop from llama-3.1-8b-instant's 30 RPM / 14,400
     RPD / 6K TPM / 500K TPD. Worth watching quota more closely once
     usage grows; noted in both docstrings above.
   - **Live-verified by Prashant**, two ways: (a) deliberately broke
     `AI_PROVIDER__GROQ_API_KEY` to confirm the Batch-05 no-LLM fallback
     actually triggers on a real `401 Unauthorized` from Groq (it did —
     `docker compose logs api` showed `Calling Groq model
     'openai/gpt-oss-20b'...` followed by the 401, then the fallback
     question was returned instead of an error); (b) restored the real
     key afterward and confirmed normal, non-fallback generation
     against `openai/gpt-oss-20b` succeeds. Both `ruff`/`mypy`/`pytest`
     also confirmed clean after the migration + Batch-05 changes.
   - Deadline was **before August 16, 2026** — met, with two days to
     spare.

**2. Assessment Batch-05 — ✅ done and verified 2026-08-14.** "Cache
generated Quiz/Flashcard questions" and "No-LLM templated fallback for
Quiz/Flashcard generation" (ADR-011 points 1-2) — full write-up under
Milestone 9's own "Batch-05" section (design, what was built, what was
deliberately left out). Design was discussed and confirmed via
AskUserQuestion before any code, per this project's standing rule.
`ruff`/`mypy` caught one leftover bug post-implementation (two dead
`assert result...` lines after a `pytest.raises` block in
`test_generate_quiz.py`, referencing a `result` that's never assigned
since the call raises) — fixed same session; full suite green after.

### Session 2 — the AI chatbot: Document/Chunk + Conversation — ✅ design done 2026-08-14, Batch 00–04 implemented 2026-08-24

Design discussion happened (see ADR-012, ADR-013, and Milestone 5's
"Vertical B" batch table for the full 9-batch plan, 00 through 08).
Confirmed scope: real file upload (text/PDF/HTML), multi-turn chat
with stored history, general-knowledge fallback on low confidence,
Celery/Redis background processing from the first batch — grounded in
a real NASA HTML page from `LightYear-AI/data/raw/`, not a
hypothetical one. New Conversation domain (ADR-012) owns chat history;
Knowledge/AI Intelligence's ADR-010 ownership split stays as designed.
**Batch 00 — ✅ done 2026-08-24 (infra scaffolding).** `CelerySettings` added to
`infrastructure/config/settings.py` (`broker_db`/`result_backend_db`,
defaulted — not secrets, same category as `CorsSettings`); `.env`/
`.env.example` updated. `docker-compose.yml` gained `redis`/`minio`/
`qdrant` services (no `worker` yet, no healthchecks yet — nothing
depends on either until Batch 04); `api`'s `environment`/`depends_on`
extended to reach them by service name. `pyproject.toml` gained the
seven real dependencies. Three new infra capabilities built, each
following ADR-007's public-`__init__.py` pattern:
`infrastructure/object_storage/` (`MinioObjectStorageClient` —
`ensure_bucket_exists`/`put_object`/`get_object`),
`infrastructure/vector_store/` (`QdrantVectorStoreClient` —
`list_collections` only; upsert/search wait for Batch 05),
`infrastructure/background/` (`celery_app` — a module-level singleton,
the one deliberate exception to this project's usual class-plus-
composition.py pattern, because Celery's own CLI needs a plain
importable `app` object; see that module's own docstring). Matching
`ObjectStorageException`/`VectorStoreException`/`BackgroundException`
added to `infrastructure/exceptions/`. `scripts/verify_object_storage.py`,
`scripts/verify_vector_store.py`, `scripts/verify_celery.py` added and
wired into `scripts/verify.py`'s `VERIFICATIONS` list (not excluded the
way `verify_ai_provider.py` is — these three cost no quota, only a
local Docker service being up). Integration tests added under
`tests/infrastructure/{object_storage,vector_store,background}/`,
following the skip-if-unreachable pattern
`test_sqlalchemy_quiz_attempt_repository.py` already established.
`docker-compose.override.yml` and `Dockerfile.api` needed **no edits**
— both already copy/mount `infrastructure/` as a whole folder, so the
three new subfolders are covered automatically (confirmed by reading
both files, not assumed).

**⚠️ Outstanding gap, action needed from Prashant before Docker build or
CI will work:** `pyproject.toml` changed (7 new dependencies) but
`uv.lock` was not regenerated — the sandbox this session ran `bash`
commands through was broken all session (a standing `UNC paths are not
supported` error on every call), so `uv lock` couldn't be run here.
`Dockerfile.api`'s `RUN uv sync --frozen --no-dev` will fail until you
run `uv lock` (or `uv sync`) locally, once, to bring `uv.lock` back in
sync. Not needed to run `scripts/verify_*` locally via `uv run`
(that doesn't use `--frozen`), only for the Docker build path.

**Batch 01 — ✅ done 2026-08-24 (`Document`/`Chunk` aggregates).** Pure
domain layer, no persistence yet (Batch 02) and no API/Celery wiring yet
(Batch 03/04) — mirrors how Fact's own aggregate/value-objects/port/
in-memory-fake existed before `SqlAlchemyFactRepository` did. Four
design calls confirmed via AskUserQuestion before any code: Chunk is a
**separate aggregate**, not embedded in Document (same reasoning
ADR-012 gave for Message vs. Conversation — chunk count per Document is
open-ended); Document tracks **no uploader attribution** (same "add it
when something asks for it" call ADR-009 made for Fact); Document's
status transitions are **strictly enforced**
(`mark_processing()`/`mark_ready()`/`mark_failed()` each raise
`InvalidDocumentStatusTransitionError` on an invalid jump, mirroring
Identity's `InvalidIdentityStateError` discipline); `ChunkContent` gets
a **3000-character domain-level safety net** (a rough char-per-token
proxy, not real tokenization — that's Batch 04's job with a real
tokenizer).

Built: `DocumentId`/`ChunkId` (UUID wrappers), `DocumentFormat`
(TEXT/PDF/HTML), `DocumentStatus` (PENDING/PROCESSING/READY/FAILED),
`ChunkContent`, four new domain events
(`DocumentUploaded`/`DocumentProcessingStarted`/`DocumentReady`/
`DocumentProcessingFailed` — `Chunk.create()` itself fires nothing,
same reasoning as above), `Document`/`Chunk` aggregates, matching
`DocumentRepository`/`ChunkRepository` ports plus
`InMemoryDocumentRepository`/`InMemoryChunkRepository` fakes, five new
`KnowledgeDomainError` subclasses, and unit/contract tests for all of
it (including every valid and invalid `Document.status` transition).

**Batch 02 — ✅ done 2026-08-24 (real persistence).** `DocumentModel`/
`ChunkModel` + `documents`/`chunks` Alembic migrations (0009/0010),
`document_mapper.py`/`chunk_mapper.py`, `SqlAlchemyDocumentRepository`/
`SqlAlchemyChunkRepository` — same shape as `SqlAlchemyFactRepository`
(session passed in, `SQLAlchemyError` translated via
`translate_sqlalchemy_exception`, satisfies the Batch-01 port
structurally). One real design call, confirmed via AskUserQuestion:
`chunks.document_id` is a **real foreign key** into `documents.id`
(`ON DELETE CASCADE`), the first same-domain FK in this schema — every
prior reference column (`Flashcard.source_fact_id`,
`QuizAttempt.learner_id`/`quiz_id`) is deliberately unconstrained
because those cross domain boundaries; Document/Chunk don't, so
Postgres enforcing "no orphan chunk" costs nothing. `Document.save` is
genuinely insert-or-update (unlike Fact's create-and-done) since
`Document.status` transitions across its lifecycle —
`document_mapper.update_model` handles the update path. No index on
`documents.status` yet (nothing queries by it — same "add it when
something asks for it" discipline `facts.topic` followed until
Batch-04). "MinIO-backed raw file storage" needed no new code here —
`MinioObjectStorageClient` (Batch 00) already covers it; `Document.object_key`
is just the string this batch stores/round-trips, the actual
put/get calls belong to Batch 03's upload endpoint.

Not yet wired into `apps/knowledge/composition.py` — nothing calls
these adapters yet (Batch 03's upload endpoint is the first real
caller). Integration tests added under
`tests/infrastructure/persistence/`, same skip-if-Postgres-unreachable
pattern as `test_sqlalchemy_fact_repository.py`.

**Batch 03 — ✅ done 2026-08-24 (upload endpoint).** `POST /documents`,
Admin-only, `202 Accepted`. One structural snag resolved via
AskUserQuestion before building: ADR-013 says the MinIO key should be
"keyed by Document.id," but `Document.create()` (Batch 01) generates
its own id internally — can't know it before the aggregate exists, yet
need it to name the MinIO key first. Fixed by giving `Document.create()`
an optional pre-generated `id` parameter (defaults to `DocumentId.new()`
exactly as before — every Batch 01/02 call site and test is untouched),
so `UploadDocument` generates the id up front, builds
`documents/{id}{ext}`, stores the raw bytes, then creates the Document
with that same id.

Two new Knowledge ports, in a new `domains/knowledge/src/ports/` folder
(not `repositories/` — mirrors `domains/ai_intelligence/src/ports/llm_client.py`'s
own reasoning that a persist-nothing outbound dependency isn't a
"repository"): `ObjectStorage` (`put_object` only — `get_object` waits
for Batch 04) and `DocumentProcessingQueue` (`enqueue`, task-specific
rather than a generic queue abstraction this project has no other need
for). Real adapters: `MinioObjectStorageClient` (already existed,
Batch 00, structurally satisfies the port with no changes) and the new
`CeleryDocumentProcessingQueue` (`infrastructure/background/`), which
calls `celery_app.send_task("astrolearn.process_document", ...)` —
that name is reserved as `PROCESS_DOCUMENT_TASK_NAME` in `celery_app.py`
now, with no task registered under it yet. That's safe: `send_task`
only needs the name as a string, and no worker exists until Batch 04
anyway (docker-compose.yml still has none) — the message just waits in
Redis. Batch 04's real `ProcessDocument` task must register under this
exact string.

Format detection is extension-based (`.txt`/`.pdf`/`.html`/`.htm` →
`DocumentFormat`), not Content-Type sniffing — the Admin's own filename
is the more reliable signal. Upload capped at 20MB, a domain-level
safety net (same category as `ChunkContent.MAX_LENGTH`), not an
ADR-013 rule. `apps/knowledge/tests/test_upload_document.py` covers the
use case with `FakeObjectStorage`/`FakeDocumentProcessingQueue`
(`domains/knowledge/tests/fakes/`, mirroring
`FakeLLMClient`'s pattern); `apps/api/tests/test_documents_endpoint.py`
covers the real HTTP path, with its own MinIO/Redis-reachability skip
alongside the shared Postgres one (`conftest.py`'s `client` fixture
only guarantees Postgres).

**Batch 04 — ✅ done 2026-08-24 (Celery ProcessDocument task).** One
real design call, confirmed via AskUserQuestion: chunking uses a real
tokenizer (`tiktoken`, `cl100k_base` encoding) rather than the
word-count proxy originally considered — new dependency, but decided
deliberately, not defaulted into.

Two new Knowledge ports/extensions: `ObjectStorage` gained `get_object`
(only `put_object` existed as of Batch 03 — "add it when something
asks for it"); new `DocumentExtractor` port (`ExtractedDocument`
dataclass — `title`/`published_at`/`body_text`, ADR-013's converged
shape — plus one `extract()` method). Real adapter:
`MultiFormatDocumentExtractor` (`infrastructure/extraction/`),
dispatching internally by `source_format` — TEXT decoded as-is, PDF via
`pypdf` (page text joined, metadata title/creation date best-effort),
HTML via `trafilatura` (JSON output, metadata + text together — exactly
what the real NASA page's JSON-LD schema was chosen for back in
ADR-013's own design session). A `None`/empty result from either
library is a valid near-empty `ExtractedDocument`, not an error; only a
genuine parse failure (e.g. corrupt PDF bytes) raises
`ExtractionException`.

`ProcessDocument` (`apps/knowledge/use_cases/process_document.py`)
orchestrates: `mark_processing()` saved *before* extraction starts (so
a mid-crash leaves a visible PROCESSING state, not silent PENDING),
then extract → chunk (`chunk_text()`, sliding token windows, 500
tokens/75 overlap) → `Chunk.create()` per window → `save_many` →
`mark_ready(title, published_at)`. Empty extracted text (ADR-013:
"should fail loudly" — e.g. a scanned PDF with no text layer) and any
of `ObjectStorageException`/`ExtractionException`/`InvalidChunkContentError`
transition the Document to FAILED with that error captured
(truncated to `error_message`'s 1000-char column). A genuinely
unexpected bug is deliberately **not** caught — it propagates to the
Celery task and fails at the broker level, a real, visible failure
mode (Celery's own task log) rather than a silently-swallowed one; the
Document is left PROCESSING in that case.

`infrastructure/background/process_document_task.py` — the thin ADR-003
wrapper, finally registered under `PROCESS_DOCUMENT_TASK_NAME` (reserved
since Batch 03, unconsumed until now). Opens/closes its own `Session`
(a Celery task has no per-request lifecycle to ride on). A new
`worker_process_init` Celery signal in `celery_app.py` calls
`initialize_logging()`/`initialize_persistence()` once per worker
process — the Celery-native equivalent of FastAPI's own startup event,
needed because a worker process never goes through `apps/api/main.py`.

`docker-compose.yml` gained the `worker` service for the first time
(Batch 00 deliberately deferred it — "nothing to consume yet"; this
batch is that first real thing). Shares `Dockerfile.api`'s image, just
a different command (`celery worker` instead of `uvicorn`).
`docker-compose.override.yml` mirrors `api`'s bind mounts for `worker`
(no `--reload` equivalent for Celery, so this only avoids an image
rebuild, not a manual `docker compose restart worker`).

Tests: `chunk_text()` unit tests (empty/short/long text, full-coverage
check across chunks); `MultiFormatDocumentExtractor` unit tests per
format (no Docker service needed — pure local library calls); `ProcessDocument`
use-case tests via `FakeDocumentExtractor`
(`domains/knowledge/tests/fakes/`) covering success, empty-extraction
failure, extractor-exception failure, and object-storage-unreachable
failure; a real end-to-end integration test
(`tests/infrastructure/background/test_process_document_task.py`)
running the actual Celery task via `.apply()` (no broker/worker needed)
against real Postgres + MinIO, skip-if-either-unreachable.

**Batch 04 — ✅ live-verified end to end, 2026-08-24.** Code review/tests
passing is not the same as a real upload actually reaching READY —
Prashant ran the real `POST /documents` curl flow against live Docker
services and hit four separate, real infra bugs along the way. None of
these were application-logic bugs; all four were environment/packaging
issues, fixed in order:

1. **No Admin identity seeded.** A fresh Postgres has no identities at
   all — `RegisterIdentity.SELF_SERVE_ROLES` deliberately excludes
   "Admin" (Batch-23b), so `scripts/seed_admin.py` is the only way to
   create one. Not a bug, just a real first-run step that was missing
   from the batch's own "how to test" instructions until now.
2. **`torch` pulling GB of `nvidia-*`/`cuda-*` packages** despite
   `CLAUDE.md`'s CPU-only hard constraint. PyPI's default Linux `torch`
   wheel bundles CUDA support unconditionally; `sentence-transformers`
   pulls it in transitively. Fixed in `pyproject.toml`: `torch` declared
   as a **direct** dependency (required — `[tool.uv.sources]` only
   overrides direct dependencies, not transitive ones, a real gap found
   live, not assumed), pointed at PyTorch's CPU-only wheel index via
   `[tool.uv.sources]`/`[[tool.uv.index]]`, plus `[tool.uv] environments
   = ["sys_platform == 'linux'"]` so the lock doesn't need mac/Windows
   wheels the CPU index doesn't publish. Verified via `uv.lock`: package
   count dropped 153 → 132, `torch`'s `source` now reads
   `download.pytorch.org/whl/cpu`. LightYear-AI hit and fixed this exact
   same problem independently (Concept 43, a Render OOM) — good
   cross-project confirmation the fix pattern is right.
3. **Stale Docker image missing `celery`/`tiktoken`/`pypdf`/
   `trafilatura`/`python-multipart`.** `docker-compose.override.yml`
   bind-mounts source code but not dependencies — a `pyproject.toml`
   change needs `docker compose build`, not just `uv sync` on the host.
   Showed up as `ModuleNotFoundError: No module named 'celery'` crashing
   the `api` container on every request.
4. **`ProcessDocument` task looked hung, actually a missing
   `PYTHONPATH`.** `uvicorn apps.api.main:app` resolves `apps.*` fine
   because uvicorn's own app-string loader adds the current directory to
   `sys.path`; the `celery` console script does not do this for a lazy,
   function-body-local import (`process_document_task.py`'s
   `from apps.knowledge.composition import build_process_document` —
   deliberately lazy since Batch 04, to avoid a real import cycle).
   Under Celery's default prefork pool, the resulting
   `ModuleNotFoundError` never surfaced in the logs at all — looked
   exactly like an indefinite hang (confirmed via elimination: the
   trivial `astrolearn.ping` task worked instantly; calling
   `ProcessDocument.execute()` directly, no Celery involved, also worked
   instantly). Real fix: `ENV PYTHONPATH=/app` in `Dockerfile.api`, which
   makes module resolution independent of whichever console script does
   the importing. Along the way the worker's pool was also switched to
   `--pool=solo` (`docker-compose.yml`) to rule out fork-safety as a
   cause; worth revisiting later whether prefork is safe to restore now
   that the real cause (the missing `PYTHONPATH`) is fixed, since
   `--pool=solo` is single-process and won't scale task throughput.

End-to-end confirmed working: real `black-holes.html` uploaded via
`POST /documents` → `PENDING` → picked up by the `worker` service →
extracted via `trafilatura` → chunked via `tiktoken` → `Chunk` rows
persisted → `Document.status` → `READY`. Verified directly in Postgres,
not just inferred from a 202 response.

**Batch 05 — ✅ done 2026-08-25 (AI Intelligence: embedding + indexing,
write path only).** Scoped down from ADR-013's own "embedding +
indexing + confidence guard" bundling — confirmed via AskUserQuestion:
this batch covers only getting real vectors into Qdrant for both
Chunks and Facts; the confidence-guard *query* flow (question → embed
→ search → threshold → LLM) is read-path work that belongs with the
Conversation domain once there's something real to search, not bolted
onto this batch.

Two new AI Intelligence ports, mirroring `LLMClient`'s existing shape
exactly: `EmbeddingClient` (`embed(text) -> list[float]`, one method,
no batch variant until something needs it) and `VectorStore`
(`ensure_collection()`, `upsert(source_type, source_id, topic, vector)`
— `SourceType = Literal["chunk", "fact"]` defined on the port itself,
since it's a domain-level distinction ADR-011 point 4 already
committed to: **one** Qdrant collection for both Chunks and Facts, not
two, told apart by this payload tag). Real adapters:
`SentenceTransformersEmbeddingClient` (`all-MiniLM-L6-v2`, 384-dim,
CPU-only, model loaded once per process via a lazy module-level
singleton — same shape `process_document.py`'s own `tiktoken` encoding
already uses, for the same reason) and `QdrantVectorStoreClient`
extended with `ensure_collection`/`upsert` (was stubbed to just
`list_collections` since Batch 00). `VectorStoreSettings` gained
`collection_name`/`vector_size` (previously bare `host`/`port`).

**Chunk indexing** extends the existing `ProcessDocument` use case
(Batch 04) — no new use case or task. Right after `chunk_repository.
save_many()`, each Chunk is embedded and upserted with
`source_type="chunk"`, `topic=None` (Chunks aren't topic-tagged, Facts
are). Confirmed via AskUserQuestion: an `EmbeddingException`/
`VectorStoreException` here joins the existing failure tuple
(`ObjectStorageException`/`ExtractionException`/
`InvalidChunkContentError`) and marks the Document FAILED — an
indexed-but-not-searchable Document is a real failure, not a partial
success, same "should fail loudly" discipline ADR-013 already commits
to for extraction. Chunks already saved to Postgres before an indexing
failure stay persisted (no rollback) — only `Document.status` reflects
the overall outcome.

**Fact indexing** is new and async — confirmed via AskUserQuestion,
chosen over inline/synchronous specifically so `ImportFacts` (bulk)
never blocks an HTTP request on embedding every entry, and so Fact
creation itself is never affected by an indexing failure. New pieces,
mirroring `UploadDocument`/`ProcessDocument`'s shape exactly: Knowledge
gained a `FactIndexingQueue` port (`enqueue(fact_id)`) and
`FactRepository.find_by_id` (added the moment something asked for it —
the new task needs to look up a Fact from a bare id off the queue,
same need `DocumentRepository.find_by_id` already served);
`CeleryFactIndexingQueue` (real adapter) and a new
`astrolearn.index_fact` task (`infrastructure/background/
index_fact_task.py`), reserved as `INDEX_FACT_TASK_NAME` in
`celery_app.py` before the task existed, same pattern
`PROCESS_DOCUMENT_TASK_NAME` used in Batch 03. The actual orchestration
is a new `IndexFact` use case in `apps/ai_intelligence/` (not
`apps/knowledge/`) — reaches into Knowledge's own `FactRepository`
directly, the same cross-domain-read pattern `apps/assessment/
composition.py` already has on `apps/knowledge/composition.py`;
looking a Fact up isn't itself an AI Intelligence responsibility, but
embedding/indexing it is (ADR-010). Unlike `ProcessDocument`, `Fact`
has no status machine to fail into — an indexing failure here surfaces
only as the Celery task's own failure log, a real, accepted, but
narrower failure-visibility gap than Document's (Batch 05's own design
discussion; worth revisiting if silent indexing gaps ever become a
reported problem, not before).

`apps/knowledge/composition.py`'s `build_process_document` now calls
`apps/ai_intelligence/composition.py`'s `build_embedding_client()`/
`build_vector_store()` rather than constructing
`SentenceTransformersEmbeddingClient`/`QdrantVectorStoreClient` a
second time — keeps model/collection details entirely inside AI
Intelligence's own composition root, matching ADR-010's ownership
split at the composition-root level too, not just the domain-model
level.

Tests: `FakeEmbeddingClient`/`FakeVectorStore`
(`domains/ai_intelligence/tests/fakes/`) and `FakeFactIndexingQueue`
(`domains/knowledge/tests/fakes/`) — same recorded-calls-plus-`raises`
shape every other fake in this codebase follows. `ProcessDocument`'s
existing tests extended with indexing-specific cases (payload shape,
`ensure_collection` called, embedding/vector-store failures mark
FAILED, already-saved chunks survive a later indexing failure); new
`IndexFact` use-case tests (success payload, not-found, both failure
exceptions propagate uncaught — no status to set, per that use case's
own docstring); `FactRepository.find_by_id` covered at both the
contract-test and real-Postgres-integration levels;
`QdrantVectorStoreClient.ensure_collection`/`upsert` covered at the
real-Qdrant-integration level (idempotent-create, upsert with/without
a topic); a new real end-to-end `index_fact_task` integration test,
mirroring `process_document_task`'s own (skip-if-Postgres-or-
Qdrant-unreachable, `.apply()`, no broker/worker needed);
`test_process_document_task.py` gained the same Qdrant-reachability
skip guard now that the real task touches it too; `test_facts_
endpoints.py` gained a Redis-reachability skip guard, same pattern
`test_documents_endpoint.py` already established, since `POST /facts`
now also enqueues via Celery.

**Batch 06 — ✅ done 2026-08-25 (Conversation domain foundation:
aggregates + persistence).** New domain — Conversation, alongside
Identity/Knowledge/Assessment/AI Intelligence/Analytics (ADR-012).
Scope confirmed via AskUserQuestion: domain layer and persistence
together in one batch (small aggregates, AI Intelligence's own Batch
05 precedent), rather than split across two batches the way Knowledge's
own Batch 01/02 did — the deferred AskQuestion orchestration use case
(embed → Qdrant search → confidence guard → LLM call) is its own,
separate batch, needing `VectorStore.search()` (doesn't exist yet) and
a confidence-threshold config value.

Two aggregates: `Conversation` (`id`, `learner_id: str` — plain opaque
string, same cross-domain boundary `QuizAttempt.learner_id` already
keeps — `started_at`) and `Message` (`id`, `conversation_id`, `role:
MessageRole`, `content: MessageContent`, `answer_source: AnswerSource |
None`, `created_at`). `Message` is a separate aggregate with its own
repository, not an entity embedded on `Conversation` — same "list X for
Y independently" reasoning that already led Knowledge to normalize
`Chunk` instead of embedding it on `Document` (ADR-012's own
Rationale). Neither aggregate fires a domain event on `create()` — same
reasoning `Chunk`'s own docstring gives: nothing downstream reacts yet,
and the deferred AskQuestion use case already holds the aggregate
directly.

The one real invariant this batch enforces: `Message.__init__` raises
`InvalidMessageProvenanceError` if a `LEARNER` message carries an
`answer_source`, or an `ASSISTANT` message doesn't — ADR-012's own rule
("`answer_source`... assistant messages only — `None` for a learner's
own message"), checked in code rather than left as a convention nothing
enforces.

Value objects: `ConversationId`/`MessageId` (same UUID-wrapper shape as
every other id in this codebase), `MessageRole`/`AnswerSource`
(`StrEnum`, same shape as `DocumentStatus` — uppercase values, despite
ADR-012's own prose using lowercase "learner"/"assistant"; the ADR's
schema sketch is conceptual, not a literal casing commitment, same gap
`DocumentStatus` already has against ADR-013's own "pending ->
processing -> ready" prose), `MessageContent` (5000-character ceiling —
more generous than `FactContent`/`ChunkContent`, since an assistant
answer can legitimately compose several retrieved Chunks' worth of
content).

Ports: `ConversationRepository` (`save`, `find_by_id`) and
`MessageRepository` (`save`, `find_by_conversation_id` — the
independent-listing read ADR-012 itself named as the reason `Message`
isn't embedded JSON). Persistence: `ConversationModel`/`MessageModel`
ORM models, `conversation_mapper.py`/`message_mapper.py`,
`SqlAlchemyConversationRepository`/`SqlAlchemyMessageRepository` — same
shape as `SqlAlchemyFactRepository`/`SqlAlchemyChunkRepository`
respectively (`Conversation` is create-and-done like `Fact`; `Message`
is create-and-done like `Chunk`, with a real foreign key —
`messages.conversation_id`, ON DELETE CASCADE — since both aggregates
are owned by this same domain, same reasoning `chunks.document_id`
already established). `learner_id` stored as `String(36)`, matching
`quiz_attempts.learner_id`'s own UUID-string-length convention.
Migrations `0011_create_conversations_table.py` and
`0012_create_messages_table.py`.

Tests: unit tests for both aggregates (including the provenance
invariant) and all five value objects; repository contract tests
against new `InMemoryConversationRepository`/`InMemoryMessageRepository`
fakes; real-Postgres integration tests for both SQLAlchemy repositories
(round-trip, no-duplicate-on-resave, FK-scoped `find_by_conversation_id`,
chronological ordering).

**Batch 07 — ✅ done 2026-08-25 (AskQuestion orchestration: the
confidence-guard open-query flow, ADR-013 point 7).** Scope confirmed
via AskUserQuestion: use case + HTTP endpoint together in one batch
(matches `UploadDocument`'s own Batch-03 precedent), no GUI.

Two prerequisite additions, both "add it when something asks for it":
`VectorStore.search(vector, limit=1) -> list[SearchResult]` (new port
method — `SearchResult` carries `source_type`/`source_id`/`topic`/
`score`), implemented on `QdrantVectorStoreClient` via `query_points`
(the non-deprecated replacement for `search()` on `qdrant-client>=1.10`)
and on `FakeVectorStore` (canned `search_results` list); and
`ChunkRepository.find_by_id` (port, in-memory fake, contract test,
`SqlAlchemyChunkRepository`, real-Postgres integration test) —
`FactRepository.find_by_id` already existed from Batch 05, Chunk didn't.

New `ConversationSettings.confidence_threshold` (`CONVERSATION__
CONFIDENCE_THRESHOLD=0.5` in `.env`) — confirmed via AskUserQuestion as
its own settings section, not folded into `VectorStoreSettings`: a
business rule of the AskQuestion flow, not a Qdrant connection detail.
0.5 is a deliberately permissive starting point for `all-MiniLM-L6-v2`
cosine similarity, meant to be tuned once real questions are tried
against it, not a researched-precise value.

New `apps/conversation/use_cases/ask_question.py` — `AskQuestion`
orchestrates start to finish: resolve or start a `Conversation`
(`conversation_id` optional, confirmed via AskUserQuestion — `None`
starts fresh, a real id resumes one) → save the learner's `Message` →
embed the question → search Qdrant → above `confidence_threshold`,
resolve the match's real content (Fact or Chunk, by `source_id`) and
ground the LLM's answer in it (`answer_source = FACT`/`CHUNK`); below
threshold, no hits at all, or a match whose `source_id` no longer
resolves in Postgres (Qdrant/Postgres drift, ADR-013 Decision point 6's
own accepted trade-off) — answer from general knowledge instead
(`answer_source = GENERAL_KNOWLEDGE`) → save the assistant's `Message`.
Confirmed via AskUserQuestion: the general-knowledge disclaimer is
metadata only (`answer_source`, for a future GUI badge) — the prompt
itself asks for an ordinary, unqualified answer, no caveat sentence
baked into the LLM's own text. No try/except of its own in `execute()`
— same "no status to fail into" reasoning `IndexFact`'s own docstring
gives (Batch 05); `EmbeddingException`/`VectorStoreException`/
`LLMProviderError` all propagate uncaught to the HTTP layer.

New `ConversationNotFoundError` — raised when a caller-supplied
`conversation_id` doesn't resolve, rather than silently starting a
fresh Conversation under the hood (would quietly lose the caller's own
history on a stale/mistyped id).

`apps/conversation/composition.py` — same "the one place allowed to
reach across domain boundaries" role `apps/assessment/composition.py`
plays, one step further: wires `apps.ai_intelligence.composition`'s
`build_embedding_client()`/`build_vector_store()`/`build_llm_client()`
*and* Knowledge's own `SqlAlchemyFactRepository`/
`SqlAlchemyChunkRepository` directly in one `build_ask_question(session)`.

`POST /conversations/ask` — any authenticated identity (not Admin-only;
asking is core learning functionality, same access-rule reasoning
`GET /facts` already established). 200, not 201/202 — a synchronous
request/response exchange, not a resource creation or async pipeline.
`ConversationDomainError`'s own status map added to `apps/api/errors.py`
(`ConversationNotFoundError` → 404, `InvalidConversationIdError`/
`InvalidMessageContentError` → 422), same "one seam per domain error
hierarchy" pattern every other domain's handler already follows.

Tests: `AskQuestion` unit tests (new conversation vs. resumed
conversation vs. unknown-id 404 equivalent, above-threshold fact match,
above-threshold chunk match, below-threshold fallback, no-hits
fallback, match-but-source-row-deleted fallback, question actually
embedded); `VectorStore.search`/`ChunkRepository.find_by_id` covered at
fake, contract, and real-service integration levels; endpoint tests
(any authenticated identity can ask, new-vs-resumed conversation,
unknown id → 404, malformed id → 422, missing token → 401, empty
question → 422) — Qdrant-reachability skip guard added alongside the
shared Postgres one, same pattern `test_process_document_task.py`
already established; `.env.test`'s existing `AI_PROVIDER__
SKIP_LLM_CALLS=true` override means these tests never touch real
Groq/Gemini quota, same guard `test_assessment_endpoints.py` already
relies on — there's no equivalent skip for the real local embedding
model or Qdrant, both self-hosted with no quota to protect, so those
stay real (same acceptance `test_process_document_task.py` already
made for Batch 05).

**Batch 08 — ✅ done 2026-08-25 (GUI chat screen for `POST
/conversations/ask`).** Picked over Learning Domain, confirmed via
AskUserQuestion. Chat-UI shape (scrollable transcript vs. single
replaced Q&A, closer to Study's one-panel layout) also confirmed via
AskUserQuestion: scrollable transcript, matching ADR-012's multi-turn
intent.

New `apps/web/src/lib/answer-source.ts` — `answerSourceBadgeClass()`/
`answerSourceLabel()`, same `Record<string,string>` lookup-plus-
fallback shape `status.ts`'s `statusBadgeClass()` already established
for `IdentityStatus`, applied here to `answer_source` instead. Colors
reused from `app.css`'s existing badge palette rather than adding new
ones: `fact`/`chunk` both map to green (`badge-active`/`badge-role-
admin` — grounded in this app's own content), `general_knowledge` maps
to yellow (`badge-pending` — not from ingested content, worth a second
look).

New `apps/web/src/routes/ask/+page.svelte` — a learner types a
question, `askQuestion()` optimistically appends their message to a
local `messages` array, calls `POST /conversations/ask` via
`authedFetch` with the running `conversationId` (starts `null`,
overwritten from each response so the backend resumes the same
Conversation), then appends the assistant's reply with its
`answer_source` badge. Client-side only, disclosed as a real
simplification, not hidden: there's no `GET` conversation-history
endpoint yet, so a page reload starts a fresh transcript and a fresh
Conversation — worth revisiting once a "resume my last conversation"
batch is actually needed. On a failed request, the learner's own
message stays in the transcript (not rolled back) and the error
surfaces in a separate `alert-error` box, same shape every other form
in this app already uses. Enter sends, Shift+Enter inserts a newline
(a `<textarea>`, since a question is sometimes more than one line).

`Nav.svelte` — added "Ask a question" as an ungated link in the
existing "Learn" group, right after "Browse topics": same reasoning
that link stays ungated (asking is open to any authenticated identity,
`POST /conversations/ask`'s own access rule from Batch 07 — not
Student-only the way Study/My Progress are).

No new backend code this batch — pure GUI, consuming Batch 07's
existing endpoint as-is.

**⚠️ Not yet run through `scripts.verify`/`npm run check`/`npm run
lint` this session** — same shell-sandbox unavailability as Batches 06
and 07 (see that session note above). Static/manual review only; ask
Prashant to run the frontend's own `format`/`check`/`lint` sequence
(see `DEVELOPER_WORKFLOW.md`) and report back before this is
considered fully verified.

**Batch 09 — ✅ done 2026-08-25 (close button + real conversation
memory).** Live-testing Batch 08's `/ask` screen against a real running
stack (Docker) surfaced two real environment issues, both fixed along
the way (see the session note below the ADR table for full detail):
`.env.test` had no `VECTOR_STORE__COLLECTION_NAME` override
(`test_qdrant_vector_store_client.py` was polluting the real dev
Qdrant collection), and `docker-compose.override.yml` never gained a
bind-mount for `apps/conversation/` when it was created in Batch 06 —
same gap that file's own comments already document happening to
Knowledge/AI Intelligence/Assessment/Analytics, missed this time too.
Alembic migrations `0011`/`0012` also had to be applied manually
(`alembic upgrade head`) and the api/worker images rebuilt — both
expected, undocumented-until-now operational steps, not bugs.

Once actually working end to end, Prashant found two real gaps:

1. No way to leave `/ask` back to the app's own default landing page.
   Confirmed via AskUserQuestion: a close (✕) button next to the page
   heading, navigating to `/topics` (the same destination `Nav.svelte`'s
   brand link and the post-login redirect already treat as "home") —
   not a "clear this conversation" action.

2. A second question in the same conversation got an answer with zero
   memory of the first. Root cause: `AskQuestion` always saved every
   turn to the right `Conversation`, but never read that history back
   when building the LLM prompt — `_generate_answer` only ever saw the
   current question. Confirmed via AskUserQuestion: include roughly the
   last few turns (not the full conversation, to keep prompt size/cost
   bounded as a session grows). `execute()` now reads
   `MessageRepository.find_by_conversation_id()` *before* saving the
   current turn's own learner Message (so it doesn't see itself),
   capped to the last `_MAX_HISTORY_MESSAGES = 6` (3 learner/assistant
   pairs — a plain module constant, not settings; a prompt-construction
   choice, not an external system limit the way `confidence_threshold`
   is). `_format_history()` renders prior turns as plain "Learner: ..." /
   "Assistant: ..." lines (`LLMClient.generate()` is single
   string-in/string-out, no structured messages-list API to build
   against instead); both `_build_grounded_prompt` and
   `_build_general_knowledge_prompt` gained a `history` parameter,
   prepended as a "Conversation so far:" block, omitted entirely on a
   conversation's first turn.

Tests: three new cases in `TestConversationHistory` — first turn has no
history block, a second turn's prompt genuinely contains the first
turn's question and answer text, and a turn count past
`_MAX_HISTORY_MESSAGES` drops the oldest exchange out of the prompt
rather than growing it unbounded.

Next real steps — confirmed with Prashant 2026-08-25, planned for the
next session, in this order:

1. **Admin document-upload GUI** (Vertical B's own Batch 07 table row,
   still unstarted — the other half of it). Nothing else below needs
   this as a prerequisite, but it's the actual missing piece: the real
   pipeline (`POST /documents` → Celery `ProcessDocument` → extraction
   → chunking → embedding → Qdrant indexing, Batches 03-05) has existed
   since Batch 05 and already does real automatic re-indexing on every
   upload — there's just never been a GUI to reach it from, and the
   endpoint is Admin-only, not reachable from a browser without one.
   Confirmed via discussion: no separate "re-indexing" batch is needed
   on top of this — what Prashant described ("upload a doc, embeddings
   re-launch automatically") is exactly `ProcessDocument`'s existing
   behavior, this batch just exposes it. A distinct manual "rebuild the
   whole index from scratch" admin action (for a wiped Qdrant volume or
   a changed embedding model) is a real, smaller, separate feature —
   not scoped now, pick up only if actually needed later.
2. **Resume conversation** — `/ask`'s own known gap from Batch 08/09:
   `messages`/`conversationId` are plain client-side `$state`, reset on
   every reload, with no way to fetch what Postgres already has stored
   for a Conversation. Needs a new `GET` conversation-history endpoint
   (doesn't exist yet) plus fetching it on `/ask`'s mount, and probably
   remembering the last `conversationId` somewhere durable (e.g.
   `localStorage`) so a reload has something to resume in the first
   place.
3. **Promote-to-Fact workflow** (ADR-011 point 5) — an Admin reviews a
   good `/ask` answer and promotes it into a permanent, curated Fact;
   "the one batch that touches both verticals" (this table's own Batch
   08 row above). Still entirely unplanned in code — real design
   discussion needed before implementation, same as every batch so far.

Learning Domain (Milestone 6) remains unstarted and out of scope for
this plan — still a live open question for a later session, not
dropped.

**Batch 10 — ✅ done 2026-08-26 (Admin document-upload GUI).** The
first of the three confirmed next steps above. Two real forks
confirmed via AskUserQuestion: `GET /documents` is Admin-only (unlike
`GET /facts`'s any-authenticated rule — Documents are pipeline
monitoring/curation data, not learner-facing content), and status
updates are picked up via a manual "Refresh" button, not auto-polling
(no push channel from Celery back to the browser either way, so
*something* has to re-fetch regardless — a button is simpler than an
interval timer + unmount cleanup for a teaching project's own admin
screen).

`DocumentRepository.find_all()` — the exact "Admin list uploaded
documents screen" trigger the port's own docstring had named since
Batch 01/02 — added across the full stack: port, `InMemoryDocumentRepository`
+ contract tests, `SqlAlchemyDocumentRepository` (ordered by
`created_at` ascending, same convention `FactRepository.find_all`
already set) + integration tests. New `ListDocuments` use case
(`apps/knowledge/use_cases/`), a plain pass-through mirroring
`ListFacts` exactly, wired via `build_list_documents` in
`apps/knowledge/composition.py`.

`DocumentResponseSchema` gained `title`/`error_message` (both still
`None` by default) — Batch-03's `POST /documents` response never had
anything meaningful to put there (always a fresh PENDING Document);
Batch 10's `GET /documents` list is exactly the case where a READY
Document's `title` or a FAILED one's `error_message` finally is.
`published_at` stays omitted — nothing surfaces it yet, "add it when
something asks for it." New `GET /documents` endpoint in
`routers/knowledge.py`, Admin-only, with `TestListDocumentsEndpoint`
(list after upload, missing-token 401, non-Admin 403) added to the
existing `test_documents_endpoint.py`.

**Real bug found and fixed along the way, not a Batch 10 feature of
its own:** this was the *first* multipart file upload the GUI has ever
made, and it broke against `apiFetch` (`apps/web/src/lib/api/client.ts`)
— that function unconditionally sets `Content-Type: application/json`
whenever the caller doesn't supply one, which stomps the
`multipart/form-data; boundary=...` header the browser needs to set
itself for a `FormData` body (a hand-set multipart Content-Type can't
reproduce `fetch`'s own generated boundary). Fixed by skipping that
default when `options.body instanceof FormData`. Every existing JSON
caller is unaffected — they all pass a plain object/string body, never
`FormData`.

New `apps/web/src/lib/document-status.ts` (`documentStatusBadgeClass`)
— same lookup-plus-fallback shape `status.ts`/`answer-source.ts`
already established, reusing existing `app.css` badge colors
end-to-end (PENDING/PROCESSING → yellow `badge-pending`, READY → green
`badge-active`, FAILED → orange `badge-locked`) rather than adding new
CSS. New `/admin/documents` route: file input (`POST /documents` as
real `multipart/form-data`, not JSON) + list table (title — falling
back to the id until a title exists — format, status badge with the
failure message shown inline, uploaded-at) + manual Refresh button. No
client-side route guard, same "the API's 403 is what actually
enforces this" pattern `/facts`/`/admin` already use. `Nav.svelte`
gained a "Documents" link in the existing Admin-only group.

Tests: `TestFindAll` added to both `test_document_repository_contract.py`
and `test_sqlalchemy_document_repository.py` (save-then-find, empty
list, oldest-first ordering) — same shape `FactRepository`'s own
`find_all` tests already established.

**Batch 10b — ✅ done 2026-08-26 (Admin document-delete action).**
Prashant's own live-testing feedback on Batch 10, not a pre-planned
batch: an Admin who can upload a Document must also be able to remove
one — the screenshot he shared showed several PENDING documents stuck
that way (processing apparently never started for them), with no way
to clear them out. Two real forks confirmed via AskUserQuestion: full
cascade cleanup (Chunks + their Qdrant vectors + the raw MinIO file),
not just the Document row — otherwise a stale Qdrant vector would keep
matching real `/ask` questions against content that no longer exists,
exactly the Qdrant/Postgres drift ADR-013 Decision point 6 already
names as a real risk; and delete allowed from *any* status, including
PROCESSING — a status guard would only complicate the common case
(those stuck PENDING documents) for a rare one.

New delete capability added across three ports, each exactly the "add
it when something asks for it" trigger its own docstring had been
waiting for: `DocumentRepository.delete()`, `ChunkRepository.
delete_by_document_id()` (one bulk `DELETE ... WHERE`, matching
`save_many`'s own "whole Document's worth at once" shape), `ObjectStorage.
delete_object()` (MinIO `remove_object`, idempotent — deleting an
absent key isn't an error), and `VectorStore.delete()` (Qdrant's
`points_selector=PointIdsList`, since `upsert()` already uses each
Chunk/Fact's own id as the Qdrant point id). Each gained a fake/in-memory
implementation, contract or unit tests, and a real-adapter integration
test.

New `DeleteDocument` use case (`apps/knowledge/use_cases/`), same
no-`*Result`-dataclass shape `DeleteIdentity`'s own docstring explains
(nothing left to hand back once it succeeds, no domain event either).
Cleanup order is deliberate, dependents-first: Qdrant vectors → Chunk
rows → raw MinIO file → Document row last — a failure partway through
leaves the Document row present (retryable, visible) rather than a
Document already gone while orphaned data lingers with nothing left
pointing at it. New `DELETE /documents/{document_id}` endpoint,
Admin-only, 204 No Content. `DocumentNotFoundError` — until now only
reachable from the Celery task's own internal failure mode, never
through HTTP — is mapped to 404 in `apps/api/errors.py` for the first
time; its own docstring updated to stop claiming otherwise.

GUI: a Delete button per row in `/admin/documents`, same `confirm()` +
per-row `busyId` pattern `/admin`'s own identity table already
established, removing the row from the local list on success rather
than re-fetching the whole list.

Separately, addressed in the same session: `.btn-secondary`'s hover
color (`app.css`) was nearly indistinguishable from its resting
state (`#f7f7fb` over white) — darkened to `--color-border` for a
real, visible hover across every page that uses this shared class, not
just Documents.

Tests: `TestDeleteDocument` (use case, 6 cases: row removed, Chunks
removed, raw file removed + recorded, every Chunk's vector deleted,
no vector-store call when there are no Chunks, 404 for an unknown id);
contract + integration tests for all three new repository/port
methods; `TestDeleteDocumentEndpoint` (admin delete + confirmed gone
from the list, unknown id → 404, missing token → 401, non-Admin →
403) — gained its own module-scoped Qdrant-reachability guard,
mirroring `test_conversation_endpoints.py`'s.

**Batch 11 — ✅ done 2026-08-26 (Resume conversation).** The second of
the three confirmed next steps from Batch 09. Closes the gap named in
Batch 08's own comment: `/ask`'s `messages`/`conversationId` were
plain client-side `$state`, reset on every reload, with no way to
fetch what Postgres already had stored for a Conversation.

Three real forks confirmed via AskUserQuestion:

1. **Ownership check on resume/history — restrict to the owning
   learner.** Surfaced while designing the new GET endpoint: `POST
   /conversations/ask` had *never* checked that a caller-supplied
   `conversation_id` actually belonged to them, only that it existed
   (`ConversationNotFoundError`). Adding a new way to *read* a
   Conversation's full history made that gap a more real exposure than
   it was when the only option was resuming it for one more turn, so
   both endpoints were closed together rather than just the new one.
   New `ConversationAccessDeniedError` (`ConversationDomainError`
   subclass) — the first domain exception in this codebase mapped to
   403 in `apps/api/errors.py`; every prior 403 came from
   `require_admin`'s dependency-level role check, not a use-case-level
   ownership rule. `AskQuestion._resolve_conversation` and the new
   `GetConversationHistory` use case both raise it when
   `conversation.learner_id != request.learner_id`.
2. **Storage: localStorage, not sessionStorage.** The gap Prashant hit
   was "closing and relaunching the browser loses history" — sessionStorage's
   tab-lifetime scope wouldn't have fixed that, only a reload within
   the same tab. New `apps/web/src/lib/conversation-storage.ts`
   (`loadStoredConversationId`/`storeConversationId`/
   `clearStoredConversationId`), every call wrapped in try/catch —
   private browsing or storage-disabled contexts degrade to "can't
   resume," not a thrown error.
3. **Close doesn't end the session.** Clicking the existing Close
   button still just navigates to `/topics` (Batch 09's own call) —
   confirmed it should *not* also clear the stored `conversationId`.
   Returning to `/ask` later resumes the same conversation regardless
   of whether Close was used to leave it. A deliberate "start a new
   conversation" action has no affordance yet — a real, separate
   follow-up if actually wanted, not bundled into what Close means
   today.

New `GetConversationHistory` use case (`apps/conversation/use_cases/`)
— loads *every* Message for a Conversation, not the
`_MAX_HISTORY_MESSAGES`-capped window `AskQuestion` feeds into a
prompt; that cap is a prompt-construction/cost concern, not a display
one — resuming means showing the learner everything they said. Wired
via `build_get_conversation_history` in `apps/conversation/
composition.py`. New `GET /conversations/{conversation_id}/messages`
endpoint in `routers/conversation.py`, returning `MessageSchema`
entries (`role`/`answer_source` lowercased to match the GUI's own
`ChatMessage` type and CSS class naming, same convention
`AskQuestionResponseSchema.answer_source` already set).

GUI (`apps/web/src/routes/ask/+page.svelte`): `onMount` now calls a new
`loadHistory()` — if a `conversationId` is stored, it fetches that
Conversation's real history and repopulates the transcript; a fetch
failure (unknown/foreign/deleted conversation) clears the stored id
and silently falls back to a fresh transcript rather than surfacing an
error for a stale id the learner never directly acted on. A successful
`askQuestion()` now also persists the returned `conversation_id`. The
Ask input is disabled while history is loading (`loadingHistory`), to
close off a real race: without it, typing fast enough on page load
could push an optimistic learner message that `loadHistory()`'s own
full-replace `messages = ...` would then silently clobber.

Tests: `TestExistingConversation.test_raises_when_conversation_belongs_to_a_different_learner`
(`test_ask_question.py`) and the new `TestGetConversationHistory` (4
cases: ordered messages, empty list, unknown id, wrong owner) in
`apps/conversation/tests/test_get_conversation_history.py`. Integration:
`test_a_different_identity_cannot_resume_someone_elses_conversation`
added to `TestAskQuestionEndpoint`, and a new
`TestGetConversationHistoryEndpoint` (owner fetches full history,
missing token → 401, unknown id → 404, malformed id → 422, non-owner →
403) in `test_conversation_endpoints.py`. Frontend: new
`conversation-storage.spec.ts` (round-trip, clear, and the
try/catch-degrades-to-no-op path for a `localStorage` that throws).

**Real bug found and fixed live, not a Batch 11 feature of its own:**
Prashant hit this immediately while testing resume — a real Groq
(`gpt-oss-20b`) answer to "Tell me about black hole" came back long
enough to exceed `MessageContent.MAX_LENGTH` (5000). `AskQuestion`
tried to save it as the assistant's Message, `MessageContent.
from_string` raised `InvalidMessageContentError`, and the *entire* turn
failed with a 422 — even though the learner's own question had already
been saved with no reply. Two fixes, both confirmed via
AskUserQuestion: `_build_grounded_prompt`/`_build_general_knowledge_prompt`
both now ask the LLM for a concise answer (a soft ask, reduces
frequency but doesn't guarantee it), and a new
`_fit_to_message_content_limit` truncates any answer that's still over
the limit, appending a visible `" (answer truncated)"` marker, *before*
`MessageContent.from_string` is ever called — applied to the `answer`
variable itself (not just the saved Message), so what's returned
immediately and what a later resume/history fetch shows always match.
New `TestAnswerLengthSafetyNet` (3 cases: prompts contain "concise",
an over-limit answer is truncated-not-rejected, a normal-length answer
is returned unchanged) in `test_ask_question.py`.

**Batch 12 — ✅ done 2026-08-26 (Promote-to-Fact workflow, ADR-011
point 5).** "The one batch that touches both verticals" — an Admin
reviews a good `/ask` answer and promotes it into a permanent, curated
Fact. Four real forks confirmed via AskUserQuestion before any code:

1. **Scope: promote from within `/ask` itself, not a new Admin
   conversation browser.** There's no admin-facing conversation-browsing
   screen today — building one just for this would be a much bigger
   batch than the workflow itself needs. An Admin using `/ask`
   personally is the fastest real path to "a healthy flow of real chat
   answers to promote from."
2. **Eligibility: exclude FACT-sourced answers.** An answer already
   grounded in an existing Fact would just create a duplicate if
   promoted again — CHUNK (Document-derived) and GENERAL_KNOWLEDGE
   answers are the real candidates, which is the actual point of this
   workflow.
3. **Content handling: an editable form, pre-filled with the answer —
   not promote-as-is.** A real constraint drove this, not just UX
   taste: `FactContent` caps at 500 characters, but a chat answer can
   run up to 5000 (`MessageContent`'s own cap, Batch 11's own
   truncation-marker ceiling). Promoting as-is would 422 on most real
   conversational answers over 500 chars.
4. **No promoted-state tracking on `Message`.** Kept the Message
   aggregate unchanged for this first slice — "add it when something
   asks for it." Risk (a message promoted twice) is real but minor and
   self-correcting; the GUI does track "promoted this viewing session"
   client-side-only (a `SvelteSet`, cleared on reload) to prevent an
   accidental double-click, without any backend state change.

New `MessageRepository.find_by_id()` — the exact "look up one Message,
not its whole Conversation" trigger the port's own docstring didn't
have a reason to exist for until now — added across port,
`InMemoryMessageRepository` + contract tests, `SqlAlchemyMessageRepository`
+ integration tests. New `MessageNotFoundError`/`MessageNotPromotableError`
exceptions (`ConversationDomainError` subclasses) — the latter mapped
to 409 Conflict (same family as `InvalidIdentityStateError`: valid
operation, wrong state for *this* resource), the former to 404.

New `PromoteMessageToFact` use case (`apps/conversation/use_cases/`) —
deliberately thin: it only enforces the two eligibility rules above,
then delegates the actual Fact creation + indexing enqueue to
Knowledge's own `AddFact` (Batch-05), reused as-is rather than
duplicated. `content`/`topic` come from the caller (the Admin's edited
form text), not read off the Message directly — this use case's job is
verifying `message_id` is real and eligible, not reformatting text.
Wired via `build_promote_message_to_fact` in
`apps/conversation/composition.py`, which itself calls Knowledge's own
`build_add_fact` — same cross-domain-composition-root pattern
`apps/assessment/composition.py` already established, just crossing
the boundary in the Conversation -> Knowledge direction instead.

New `POST /messages/{message_id}/promote` endpoint
(`routers/conversation.py`), Admin-only, reusing `AddFactRequestSchema`/
`FactResponseSchema` as-is (identical shape to `POST /facts`) rather
than inventing new schemas for what's structurally the same request/
response. Deliberately **no** per-learner ownership check, unlike
Batch 11's resume/history endpoints — Admin already has systemic
curation authority elsewhere (any Document, any Fact), so this lets an
Admin promote any eligible message system-wide, not just one from a
conversation they personally started.

Two supporting API changes, both real ripples from exposing a
promotable message id, not scope creep: `AskQuestionResult` gained
`assistant_message_id` (and `AskQuestionResponseSchema` a matching
`message_id`) — without it, a just-received live answer would have no
id to promote until a reload/re-fetch happened; `MessageSchema`
(Batch 11's own history schema) gained `id` for the same reason,
covering a message loaded from history instead.

GUI (`apps/web/src/routes/ask/+page.svelte`): a "Promote to Fact" text
button appears under any eligible assistant answer, but only when
`getCurrentIdentity()?.roles.includes('Admin')` (same check Nav.svelte's
own Admin-only group uses) — clicking it opens an inline form
(topic + editable, pre-filled content textarea) rather than navigating
away. New page-scoped `.btn-link` class — no existing shared
link-styled button in `app.css` to reuse for a single caller.

Tests: `TestFindById` (contract + SQLAlchemy integration);
`TestPromoteMessageToFact` (7 cases: chunk-sourced promotes,
general-knowledge promotes, indexing enqueued, Admin-edited content is
what's actually saved — not the Message's own content, unknown id,
learner message rejected, Fact-sourced answer rejected) in
`apps/conversation/tests/test_promote_message_to_fact.py`;
`TestPromoteMessageToFactEndpoint` (6 cases, including a Redis
reachability guard mirroring `test_facts_endpoints.py`'s own, since a
successful promote enqueues real Celery indexing) in
`test_conversation_endpoints.py` — the FACT-sourced-answer 409 case is
covered only at the use-case level (a fake makes it trivial to
construct; reproducing it through the real integration stack would
need a Qdrant match confident enough to be flaky for no added
coverage).

Next real step: Session 3 (Final Analytics + Integration + Deployment)
— see below. No further batches currently planned for Vertical B; the
three-item "Pending / Next Steps" list from Batch 09 (Admin
document-upload GUI, Resume conversation, Promote-to-Fact) is now
fully done.

### Session 3 — Final Analytics + Integration + Deployment

Whatever's still worth adding to Analytics once the above is live
(candidates already on this list below), then Integration Domain
(Milestone 9) and Deployment (Milestone 10), both still fully ⬜, no
work started on either. Scope confirmed via AskUserQuestion
(2026-08-26): start with Analytics (Batch 13 — raw attempt-list
endpoint — then pagination/sorting/filtering, then a chart, then the
Identity `name` field), before touching Integration or Deployment.

**Batch 13 — ✅ done 2026-08-26.** Raw attempt-list endpoint
(`GET /analytics/quiz-attempts`), the first of the four Analytics
standing items picked up this session. `ListAllQuizAttempts` existed at
the composition-root level since Batch B but had never been reachable
over HTTP.

Confirmed via AskUserQuestion: the raw list should resolve each
`learner_id` to a display email, the same way Batch D's
`GetAllStudentsProgress` already does — keeps the two Admin Analytics
reads consistent, and an id-only table would be less useful to an
Admin than one with an email. This changed the use case's own shape,
not just its wiring: `ListAllQuizAttempts` now takes `ListAllIdentities`
as a second dependency (mirroring `GetAllStudentsProgress`'s own
constructor), and returns a new `QuizAttemptRecord` DTO (every
`QuizAttempt` field, flattened, plus `student_email`) instead of the
raw aggregate — same "attach an email, don't make the caller resolve
it" reasoning, and the same fallback-to-raw-`learner_id` behavior for a
deleted Identity.

New `QuizAttemptRecordResponseSchema`/`AllQuizAttemptsResponseSchema`
in `apps/api/schemas/analytics.py` (kept separate from the existing
`QuizAttemptResponseSchema`, which has no `learner_id`/`student_email`
since it's only ever returned for the calling identity's own attempt).
New `GET /analytics/quiz-attempts` in `apps/api/routers/analytics.py`,
`require_admin`-gated — an individual attempt row is more granular
than the rollup, so the access rule is at least as strict, never
looser. No new domain exceptions, no `errors.py` changes.

Tests: `TestListAllQuizAttempts` rewritten for the new signature/return
shape (email-resolution + fallback cases added, mirroring
`test_get_all_students_progress.py`); `TestListAllQuizAttemptsEndpoint`
(3 cases: 401 missing token, 403 non-admin, 200 happy path with email
+ attempt fields asserted) added to `test_analytics_endpoints.py`.

**Batch 14 — ✅ done 2026-08-26.** Pagination/sorting/filtering on both
Admin Analytics reads — the second and third Analytics standing items
(Batch D's own deferred sub-scope, plus extending the same treatment to
Batch 13's new endpoint), confirmed via two rounds of AskUserQuestion.

Scope: both `GET /analytics/students-progress` and
`GET /analytics/quiz-attempts` got the treatment, not just
students-progress — settling the pattern once rather than redoing this
design next batch. Query style: `page`/`page_size` (not `offset`/
`limit`) — more natural for a GUI table with page-number controls.
Filters: `topic` (exact match) and `student_email` (case-insensitive
substring) on both; `passed` (exact match) additionally on the raw
attempt list, since students-progress is already a rollup with no
single pass/fail per row.

The real design wrinkle, surfaced before writing any code: the
students-progress GUI already grouped its flat (student, topic) rows
by student client-side, with expand/collapse. Paginating by raw row
risked splitting one student's topics across two pages. Confirmed via
AskUserQuestion: **paginate by student**, not by row — `page_size`
counts students, and a page always carries every topic for each
student on it. This turned into more than a query-param change:
`GetAllStudentsProgress`'s result shape changed from a flat list of
(student, topic) rows to a list of `StudentProgressGroup` (one entry
per student, nested `topics: list[StudentTopicRollup]`, plus
pre-summed `total_attempted`/`total_passed`/`total_failed`) — which
also meant the GUI's own client-side grouping (`analytics/+page.svelte`'s
`SvelteMap` regrouping, added as an earlier follow-up) could be deleted
entirely; the API now does that work. `ListAllQuizAttempts` needed no
such reshaping — each row already is its own paging unit, so it just
gained the same request/pagination-metadata shape.

Both use cases now take an optional `*Request` dataclass (defaulting to
"page 1, no filters, default sort") instead of a bare `execute()`,
matching `GetMyProgressByTopic`'s existing request-dataclass
convention. `sort_by` is a `Literal` per endpoint (`student_email`/
`total_attempted`/`total_passed`/`total_failed` for students-progress;
`completed_at`/`student_email`/`topic`/`score_percentage` for the raw
list, defaulting to `completed_at` descending — most-recent-first is
the natural default for an attempt log, unlike the rollup's
alphabetical-by-email default) — FastAPI/Pydantic reject an unlisted
value with a 422 automatically. `page_size` is capped at 100
(`Query(le=100)`) to keep an Admin from accidentally requesting an
unbounded response.

Response schemas: new `StudentTopicRollupResponseSchema`/
`StudentProgressGroupResponseSchema` replace the old flat
`StudentTopicProgressResponseSchema` for students-progress;
`AllQuizAttemptsResponseSchema` gained `page`/`page_size`/
`total_items`/`total_pages`. Both `total_items`/`total_pages` count
the endpoint's own paging unit — students for one, rows for the other
— not a shared definition.

GUI (`apps/web/src/routes/analytics/+page.svelte`): topic/student-email
filter inputs, clickable sortable column headers (▲/▼ indicator,
click again to flip direction), Previous/Next pagination with a
"Page X of Y (N students)" label. The old client-side `SvelteMap`
grouping is gone — the page renders exactly the `StudentProgressGroup`
list the API returns. No GUI was added for the raw
`GET /analytics/quiz-attempts` list itself — no page currently renders
it (Batch 13 wired the endpoint without a GUI consumer), so there was
nothing existing to retrofit; it's ready for a future page the same
way `build_list_all_quiz_attempts` sat ready for Batch 13 itself.

Tests: both use-case test files gained filter/sort/page cases
(topic-narrows, student_email-substring-match, default-sort-order,
sort_dir reversal, and — for students-progress specifically — a
"paging never splits one student's topics" case). Endpoint tests
gained two new classes, `TestGetAllStudentsProgressPagingFilterSort`
and `TestListAllQuizAttemptsPagingFilterSort` (filter narrowing, page
totals, invalid `sort_by` / oversized `page_size` both returning 422).

**Batch 15 — ✅ done 2026-08-26.** Chart/visualization on the Admin
Analytics page — the fourth and last of the four Analytics standing
items, confirmed via two rounds of AskUserQuestion: Chart.js over
hand-rolled SVG/CSS bars (this project's first charting dependency —
no existing library in `apps/web/package.json` to reuse), showing
"pass rate per topic, across all students" (the most actionable single
Admin visual — "which topics are students struggling with?") over
per-student attempt counts or a single overall pass/fail split.

New, deliberately simple `GetTopicPassRates` use case
(`apps/analytics/use_cases/get_topic_pass_rates.py`) — the first read
in this domain with **no** cross-domain dependency: it aggregates by
topic only, across every student, so there's no `learner_id`/email to
resolve. Also the first unpaginated Admin read, on purpose — the
number of distinct topics is small and bounded by what exists in
Knowledge, unlike student or attempt counts. `pass_rate` is a plain
float percentage (`passed / attempted * 100`); a topic with zero
attempts never appears, rather than showing a misleading 0%.

New `GET /analytics/topic-pass-rates`, `require_admin`-gated for
consistency with the rest of this page even though the payload itself
(topic aggregates only) isn't personal data. `build_get_topic_pass_rates`
in `apps/analytics/composition.py` is the only Analytics `build_*`
function besides the two Batch 13/D ones with a docstring explicitly
calling out *why* it has no cross-domain dependency, given the pattern
the other two established.

`apps/web/package.json` gained its first runtime dependency,
`chart.js` — **`npm install` needs to be run locally** to actually
fetch it and update `package-lock.json`; this session's shell can't
reach the mounted repo to run it. GUI
(`apps/web/src/routes/analytics/+page.svelte`): a bar chart above the
existing filters/table, one bar per topic, y-axis 0-100%. Chart.js
owns the `<canvas>` imperatively (it isn't a Svelte component), so
it's built/rebuilt via `$effect` (re-running when the canvas mounts or
the data changes, destroying the previous instance first) rather than
templated, with `onDestroy` cleanup. The chart section is hidden
entirely when the page is already showing its `forbidden` (403)
message, so a non-Admin never sees a "Loading chart…" that hangs
forever.

Tests: `test_get_topic_pass_rates.py` (5 cases: single-topic
computation, one-row-per-topic, 100%/0% edge cases, empty). New
`TestGetTopicPassRatesEndpoint` in `test_analytics_endpoints.py` (401,
403, 200-with-computed-rate — scoped to a throwaway topic name so the
assertion isn't polluted by other tests' attempts against shared
topics like "Mars").

With Batch 15, 3 of the 4 Analytics items confirmed at Session 3's
kickoff were done (raw attempt list, pagination/sorting/filtering,
chart). Batch 16 (below) closes the fourth and last.

**Batch 16 — ✅ done 2026-08-30.** Identity gains a `display_name`
field — the last of the four Session 3 kickoff items, and the biggest:
it touches the domain aggregate, persistence, three use-case-layer
entry points, and three GUI surfaces, not just Analytics. Confirmed via
two rounds of AskUserQuestion: required at registration (not optional),
a single `display_name` field (not separate first/last name fields),
editable from all three of the registration form, `/me` self-edit, and
Admin-edit-any-identity.

New `DisplayName` value object
(`domains/identity/src/value_objects/display_name.py`) — a frozen
dataclass with a validating `from_string` (non-empty after strip,
`MAX_LENGTH = 100`) plus a deliberate non-validating `empty()` factory
used *only* as `Identity.__init__`'s/`Identity.create()`'s constructor
default. That default is the key design decision this batch made
before writing any code: making `display_name` a true required
constructor argument (matching "Required at registration" literally)
would have broken every one of the ~20+ unrelated test fixtures across
the codebase (Analytics, Assessment, `domains/identity` and
`apps/identity` tests) that construct an `Identity` without one.
Surfaced as a follow-up AskUserQuestion rather than either silently
picking an approach or grinding through a 20-file diff; the resolution
— default at the aggregate, enforce at the use-case/HTTP boundary — is
the same shape `IdentityMustHaveAtLeastOneRoleError` uses elsewhere in
this aggregate (an invariant checked at the door, not baked into every
possible construction path). New `DisplayNameChanged` event and
`Identity.change_display_name()` mirror `EmailChanged`/`change_email()`
exactly — no domain service needed, unlike `change_password`, since
there's no "must differ"/"must verify" rule for a display name.

`RegisterIdentityRequest.display_name` is a required field (no
default) — this is the one real place "display name is required" is
actually enforced, via `DisplayName.from_string()` in
`RegisterIdentity.execute()`. New `ChangeDisplayName` use case
(`apps/identity/use_cases/change_display_name.py`), shaped like
`ChangePassword` minus the domain service, shared by both new HTTP
endpoints — access control lives at the HTTP layer, not the use case,
matching this codebase's established convention for other dual-access
use cases.

Persistence: `IdentityModel.display_name` (`String(100)`, not
nullable) plus `identity_mapper.py`'s three functions
(`to_model`/`apply_to_model`/`to_domain`) updated the same way every
other scalar field on this model already is. New migration
`0013_add_display_name_to_identities.py`: add nullable, backfill every
existing row from `split_part(email, '@', 1)` (so pre-existing
identities get *some* real name instead of an empty string), then
tighten to NOT NULL — three steps because, unlike a brand-new column
with a fixed default, there was no single literal value that made sense
for every existing row. `scripts/seed_admin.py` (a real production
entry point, not a test fixture) now also requires `SEED_ADMIN_NAME`
and passes a real `DisplayName.from_string(...)` — it deliberately
does *not* rely on `Identity.create()`'s `DisplayName.empty()` default,
since the seeded Admin is a real identity, not a throwaway.

Two new endpoints in `apps/api/routers/identity.py`, sharing one
`ChangeDisplayNameRequestSchema` body: `POST
/identities/me/change-display-name` (self-service, resolves the target
from the caller's own bearer token via `get_current_identity`, same
pattern as `GET /me`) and `POST
/identities/{identity_id}/change-display-name` (Admin-only,
`require_admin`-gated). `RegisterIdentityRequestSchema`,
`IdentityResponseSchema`, `PendingIdentityResponseSchema`, and
`AdminIdentityResponseSchema` all gained a `display_name` field.

**Disclosed fix, not folded in silently:** requiring `display_name` on
`RegisterIdentityRequestSchema` broke every `apps/api/tests/*.py` file
that registers a throwaway identity as a fixture for an unrelated
endpoint test (analytics, conversation, documents, facts, assessment,
roles, lock/unlock, list-all/list-pending, activate/deactivate, delete,
authenticate, `/me`, change-password, register itself — 18 files, 48
call sites) with a 422 it didn't have before. This is the HTTP-layer
counterpart to the blast-radius question already asked and answered for
the aggregate layer — expected fallout from the "required at the
use-case/HTTP boundary" decision, not a new design fork — so it was
fixed directly (a `"display_name"` key added to every affected
registration payload) rather than re-litigated.

GUI: `/register` gained a required "Display name" text field
(alongside email/password/role). `/me` gained an inline edit (a
"Display name: … [Edit]" row that swaps to an input + Save/Cancel,
calling the new self-service endpoint and then refreshing the shared
`current-identity` store so Nav and the page itself both pick up the
new name without a full reload); the welcome heading now reads
`display_name` (falling back to email only if empty, e.g. for
pre-Batch-16 test fixtures). `/admin`'s identity table gained a
"Display name" column with the same inline edit pattern per row, wired
to the Admin-only endpoint.

Tests: `test_change_display_name.py` (use-case level: changes the
name, returns the event, no-op when unchanged, 404 for an unknown id,
`InvalidDisplayNameError` for a blank name) and
`test_change_display_name_endpoint.py` (self-service success, missing
token 401, empty-name 422, Admin-changes-another success, non-admin
403, unknown id 404). `test_register_identity.py` and every affected
`apps/api/tests/*.py` file updated for the new required field.

**Real gap this batch exposed in `apps/api/tests/conftest.py`'s
`engine` fixture, not caused by this batch's own code:** that fixture
calls `Base.metadata.create_all(db_engine)` against a persistent
`astrolearn_test` database rather than running Alembic migrations (see
the fixture's own Batch-18 docstring for why — speed, and not wanting a
hermetic test suite to depend on migration state). `create_all()` only
creates tables that don't exist yet; it never alters an existing
table's columns. Every batch before this one only ever added *new*
tables, so the gap never mattered. Batch 16 is the first to add a
column to a table (`identities`) that already existed in the test
database from prior runs, so `create_all()` silently kept the stale
schema and every Postgres-backed `apps/api` test failed with
`UndefinedColumn: identities.display_name`. Fixed by dropping the
stale `astrolearn_test` database and letting `create_all()` build it
fresh — not a code change, since the fixture's create-all approach is
still the right call for speed. Two real snags along the way, both
environment-specific, not code: (1) the Postgres service is named
`astrolearn-postgres` in this project's `docker-compose.yml`, not
`db` — `docker compose exec db ...` fails with "service is not
running" and looks like a Postgres problem when it's actually a wrong
service name; (2) `DROP DATABASE` alone left the suite with 261 skipped
(not failed) tests, because dropping the database entirely (not just
its stale schema) made the `engine` fixture's connection probe fail
with `OperationalError`, which `conftest.py` deliberately treats as
"Postgres isn't reachable, skip" rather than a hard failure — the fix
needed a follow-up `CREATE DATABASE astrolearn_test;` (documented in
the root `conftest.py`'s own docstring, which already called this out
as a one-time manual step) before `create_all()` had anything to build
tables into. Working command sequence:
`docker exec astrolearn-postgres psql -U postgres -c "DROP DATABASE astrolearn_test WITH (FORCE);"`
then `docker exec -it astrolearn-postgres psql -U postgres -c "CREATE DATABASE astrolearn_test;"`.
Worth remembering for the *next* batch that adds a column to an
existing table — the fix will be the same drop-and-recreate, not a
code change to the fixture itself, unless this keeps recurring, at
which point migrating the fixture to run Alembic becomes worth
reconsidering.

- **Identity has a `display_name` field**, as of Batch 16
  (2026-08-30) — required at registration, editable at `/me` and by an
  Admin. Was: "Batch D's Admin Analytics table identifies students by
  email only — there is no first/last name anywhere on the `Identity`
  aggregate to show instead." Analytics itself still resolves and
  displays `student_email`, not `display_name` — revisit whether the
  Admin Analytics table should show the new field too, as a smaller
  follow-up, not part of this batch's scope.

### Session 3 — Integration Domain (Milestone 9)

With Analytics fully closed out (Batches 13-16), scope moved to
Integration Domain next, per Session 3's own original ordering.
Milestone 9 had never been scoped beyond `Domain Model.md`'s one-line
description ("NASA APIs, external content, third-party integrations")
— confirmed via three rounds of AskUserQuestion (2026-08-30): start
with NASA's Astronomy Picture of the Day (APOD) API over the Image &
Video Library search or Mars Rover Photos; embed it as a card on the
existing `/topics` page rather than a new standalone route; cache the
daily result in Postgres (refresh once/day) with an Admin-only manual
refresh button, rather than calling NASA live on every page load; start
on NASA's public `DEMO_KEY` (works with no signup, ~30-50 req/hour)
rather than requiring a real registered key (1,000/hour,
https://api.nasa.gov) up front. Batch plan: 17 (port + real adapter),
18 (cache persistence + use cases), 19 (endpoints), 20 (GUI), each with
its own three-part close per Prashant's preference (same rhythm as
Analytics Batches 13-16, not one close at the end).

**Batch 17 — ✅ done 2026-08-30.** `ApodClient` port + `NasaApodClient`
real adapter — the first slice of this domain, mirroring
`domains/ai_intelligence`'s lean shape (a `ports/` package and an
`exceptions/` package only, no aggregates/value objects — there's no
business invariant here beyond "did the call to NASA succeed," same
reasoning `LLMClient`'s own docstring gives). `ApodEntry` is a plain
frozen dataclass (`entry_date`, `title`, `explanation`, `image_url`,
`media_type`) — `media_type` kept because NASA's APOD occasionally
publishes a video for the day instead of an image, and a caller needs
to know which one it got.

New runtime dependency: `httpx` (not the existing dev-only `httpx2`,
which is FastAPI's `TestClient` dependency, not meant for the app's own
outbound calls) — confirmed via AskUserQuestion, since NASA's APOD API
has no official Python SDK the way Groq/Gemini do, and no
general-purpose HTTP client was already a runtime dependency.
`NasaApodClient.fetch_today()` calls `GET
https://api.nasa.gov/planetary/apod`, same "no retries, no rate-limit
backoff" minimalism as `GroqLLMClient`, broad-catching whatever `httpx`
raises (connection, timeout, HTTP status, malformed JSON) into one
`ApodProviderError` so nothing above the adapter layer needs to import
`httpx`'s own exception types.

New `IntegrationSettings` (`infrastructure/config/settings.py`):
`nasa_api_key` defaults to the literal string `"DEMO_KEY"` — unlike
`AuthSettings.secret_key`, a missing value here has one obvious, safe,
NASA-published fallback, so (unlike Groq/Gemini's required keys) this
one doesn't need to fail loudly at startup if `.env` doesn't set it.
`INTEGRATION__NASA_API_KEY` in `.env`/`.env.example` swaps in a real
key later with no code change.

`FakeApodClient` (`domains/integration/tests/fakes/`) mirrors
`FakeLLMClient`'s queue-based shape for Batch 18's upcoming use-case
tests. No dedicated unit test for `NasaApodClient` itself, matching
this project's existing precedent — `GroqLLMClient`/`GeminiLLMClient`
aren't unit-tested against a live network either; the fake is what
downstream use-case tests exercise instead.

**Batch 18 — ✅ done 2026-08-31.** `ApodCacheRepository` port +
Postgres persistence, plus the `GetAstronomyPictureOfTheDay`/
`RefreshAstronomyPictureOfTheDay` use cases — the caching layer this
domain needs so a page load doesn't call NASA's API on every request.

`CachedApod` (`domains/integration/src/repositories/`) is a plain
frozen dataclass (`entry: ApodEntry`, `cached_at: datetime`) —
deliberately *not* a full aggregate with a synthetic id, unlike
`CachedQuizQuestion`. That heavier shape earns its keep there because
`CachedQuizQuestion` has a different lookup key (`source_fact_id`)
than any synthetic identity concept would suggest; here, the natural
key and the only lookup key are the same thing (`entry.entry_date`),
so a synthetic id would exist only to satisfy convention, not to do
anything real. Same lean-domain precedent Batch 17 already set for
this domain (mirroring `domains/ai_intelligence`'s ports+exceptions-only
shape).

`ApodCacheRepository.save()` is a true upsert — look up by
`entry_date`, insert if missing, overwrite in place if found — unlike
`SqlAlchemyCachedQuizQuestionRepository.save()`'s insert-only,
no-op-on-repeat contract. Necessary because `RefreshAstronomyPictureOfTheDay`
must be able to overwrite an already-cached day's entry, which
`CachedQuizQuestion`'s write-once-per-Fact semantics never needed to
support. `ApodCacheModel` follows this project's usual synthetic-UUID-id
convention anyway (`id` primary key alongside the real `entry_date`
unique+indexed business key), same as `IdentityModel.email` and
`CachedQuizQuestionModel.source_fact_id` — kept for stylistic
consistency even where the domain layer itself has no use for it.
`explanation` is `String(3000)`, matching `ChunkModel.content`'s
existing precedent for this codebase's longest bounded text columns.
Migration `0014` creates the table fresh (first batch for this domain
to need one — Batch 17 had no persistence).

`GetAstronomyPictureOfTheDay.execute()` — no Request dataclass, same
convention `ListAllIdentities.execute(self)` already established for
use cases with nothing for a caller to parameterize; "today" is
computed internally (`datetime.now(UTC).date()`, not bare
`date.today()` — see disclosed fix below), not passed in. Checks the cache
first; on a hit, returns the cached entry without touching the client
at all (verified in tests via `FakeApodClient.call_count == 0`); on a
miss, calls `ApodClient.fetch_today()`, wraps the result in a new
`CachedApod`, saves it, and returns it — same cache-check-then-fetch
sequencing `GenerateQuiz`'s own cache lookup already uses.
`RefreshAstronomyPictureOfTheDay.execute()` skips the cache check
entirely — it always calls the client and always overwrites — since
its whole reason to exist is the Admin's manual "get me a fresh one"
action.

Both use cases wired via `apps/integration/composition.py`, following
`apps/ai_intelligence/composition.py`'s `build_llm_client()` pattern:
`build_apod_client()` takes no `Session` (an outbound HTTP call has no
database unit-of-work to join), reading `INTEGRATION__*` settings
directly; `build_apod_cache_repository(session)` does take one, same
as every other SQL repository in this codebase.

Tests (`apps/integration/tests/`) cover: cache hit skips the client;
cache miss calls the client and populates the cache; a cache entry for
a *different* date (e.g. yesterday) is correctly treated as a miss for
today; refresh always calls the client even with an existing cache
entry; refresh overwrites both a stale and an already-fresh cached
entry; refresh populates the cache from empty. All against
`FakeApodClient`/`InMemoryApodCacheRepository` — no network, no
database, no live NASA quota spent.

**Disclosed fix (2026-08-31):** `scripts.verify`'s ruff check flagged
9 real `DTZ011` errors — every `date.today()` call I'd written (the use
case and both test files) uses the host machine's local timezone
implicitly, which ruff flags because it can disagree with UTC around a
day boundary. Fixed by switching every occurrence to
`datetime.now(UTC).date()`, matching the explicit-UTC convention this
project already uses everywhere else `datetime.now()` appears (e.g.
`cached_at`, right next to the fixed line). Not caught before this
because `mypy`/tests alone don't run ruff's lint rules — worth
remembering to run `scripts.verify` (not just `pytest`) before calling
a batch done, same lesson Batch 16's B008 catch already taught.

**Batch 19 — ✅ done 2026-08-31.** `GET /integration/apod` +
`POST /integration/apod/refresh` — the first time this domain is
reachable over HTTP.

Access rules, per the AskUserQuestion-confirmed design: the GET is open
to any authenticated identity (`dependencies=[Depends(get_current_identity)]`,
gate-only, same pattern `require_admin` already uses when an endpoint
needs proof-of-login but not the caller's own identity value) — viewing
the `/topics` card is a learner-facing action, same rule
`GET /analytics/quiz-attempts/me/progress` already follows. The refresh
POST is `require_admin`-gated, per the original scoping decision
(forcing a live NASA fetch is an operational action, not something an
ordinary learner needs).

`ApodResponseSchema` (`apps/api/schemas/integration.py`) uses NASA's own
field vocabulary (`date`/`title`/`explanation`/`url`/`media_type`), not
`ApodEntry`'s internal names (`entry_date`/`image_url`) — same
"the HTTP boundary has its own vocabulary" reasoning every other
`*ResponseSchema` in this codebase already follows. Both endpoints
return the same schema; they differ only in whether the cache is
checked first.

`ApodProviderError` mapped to `502 Bad Gateway` in `errors.py` — the
first non-4xx mapping in this codebase's error handlers. Every prior
mapped domain exception was the *caller's* request being wrong in some
way (bad value, missing resource, wrong role); this is the first case
where the caller's request to *this* API is fine and the fault is a
downstream dependency (NASA's API) failing, which is exactly what 502
means.

**Disclosed fix — real network calls in tests (2026-08-31):** writing
this batch's endpoint tests surfaced a real gap: unlike AI Intelligence
(which already has `AI_PROVIDER__SKIP_LLM_CALLS` +`StubLLMClient` to
keep `pytest` off live provider quota), Integration had no equivalent —
every test run would have made a real call against NASA's shared,
rate-limited `DEMO_KEY`. Fixed by mirroring that exact pattern:
`IntegrationSettings.skip_apod_calls` (default `false`) +
`StubApodClient` (`infrastructure/integration/`), wired into
`build_apod_client()` the same way `build_llm_client()` wires in
`StubLLMClient`. `.env.test` sets `INTEGRATION__SKIP_APOD_CALLS=true`;
`.env.example` documents the flag, defaulted `false` for real manual
use. Not part of the original Batch 17-20 plan — only became visible
once there was an actual HTTP endpoint to write a real test against.

**Disclosed fix — apps/api/tests/conftest.py's `session` teardown
(2026-08-31):** the shared teardown that deletes every table's rows
between tests (added incrementally, once per domain, as each one went
live over HTTP) never gained an `ApodCacheModel` line — Batch 18 added
the table but nothing yet exercised it over HTTP to expose the gap.
Left unfixed, a cached row from one test would look like a legitimate
cache hit to the very next test calling `GET /integration/apod` (the
table's business key is `entry_date`, i.e. "today," so this leak would
have been more consequential than most — silently changing test
behavior, not just leaving harmless orphan rows). Fixed by adding
`db_session.query(ApodCacheModel).delete()` alongside every other
table's cleanup.

**Disclosed fix — root `conftest.py`/`.env.test` not bind-mounted into
`api` (2026-08-31):** running the new tests via `docker compose exec
api uv run pytest ...` made real calls to NASA's live API (visible in
the container logs, including a real 429 on the second call) despite
`.env.test` setting `INTEGRATION__SKIP_APOD_CALLS=true` on the host.
Root cause: `docker-compose.override.yml`'s `api` service never
bind-mounted the root `conftest.py` (which loads `.env.test`'s values
as real env vars at collection time) or `.env.test` itself — same
"checked-in file, only ever baked into the image at build time" gap
this file's own comments already describe for every `apps/<domain>/`
addition, just for two root-level files instead of a package. Fixed by
adding `./conftest.py:/app/conftest.py` and
`./.env.test:/app/.env.test` to the `api` service's volumes. Worth
remembering: this gap was silent for every prior batch because no
earlier domain's tests made a real outbound network call that a
stale `.env.test` could fail to suppress — Analytics/Assessment/
Conversation's Postgres-only tests would have shown a *wrong database*
symptom immediately (loud), while this one silently spent live API
quota (quiet) until a human actually read the test output closely.

**Batch 20 — ✅ done 2026-08-31.** APOD card on `/topics`, closing out
Milestone 9's four-batch plan — GUI only, no backend changes.

Placed as its own `card stack` above the existing "Browse by topic"
card, per the AskUserQuestion-confirmed design (embedded on an existing
page, not a new route). Loads independently via its own `loadApod()` +
`apodErrorMessage` state, the same "each section fails on its own,
never blanks the whole page" pattern this page's topics/facts split
already established — now applied a third time.

The Admin-only "Refresh" button checks
`getCurrentIdentity()?.roles.includes('Admin')`, the exact same
client-side check `Nav.svelte` and `ask/+page.svelte`'s own
Promote-to-Fact button already use — a client-side convenience only
("don't show a button a non-Admin would just get a 403 from"), never
the real access control, which stays server-side
(`require_admin` on `POST /integration/apod/refresh`).

`media_type` branches the display: an `image` renders directly
(`<img>`, with `alt={apod.title}`); anything else (NASA's APOD
occasionally publishes a video for the day) renders a plain link
instead of attempting to embed a video player — no video-embedding
requirement was ever part of this batch's scope, and a plain link degrades
safely regardless of the video host's embedding policy.

**Milestone 9 (Integration Domain) — ✅ fully closed 2026-08-31.**
Batches 17-20 each got their own three-part close per Prashant's
confirmed preference for this domain. End-to-end vertical slice: NASA
APOD port + adapter (17) → Postgres cache + use cases (18) → HTTP
endpoints (19) → GUI card with Admin refresh (20). Two real
infrastructure gaps surfaced and were fixed along the way, both
disclosed at the time and left permanently fixed rather than worked
around: `docker-compose.override.yml` was missing bind mounts for
`apps/integration`, root `conftest.py`, and `.env.test` (same
"add the next `apps/<domain>/` here too" gap this file's own comments
already describe for every earlier domain); and root `conftest.py`'s
`.env.test` override used `setdefault` instead of direct assignment,
which silently failed to protect the real dev database and real Groq
quota when tests ran inside Docker (see this milestone's own incident
writeup near the top of this file for the full story — a real,
consequential bug, not a footnote). `INTEGRATION__NASA_API_KEY` stays
on NASA's public `DEMO_KEY` per Prashant's explicit choice to keep it
rather than register a real key, accepting the shared ~30-50 req/hour
rate limit as a known, expected condition rather than something to fix.

### Session 3 — Deployment (Milestone 10)

With Milestone 9 closed and the Dockerfile audit's two real bugs fixed
(see "Pre-Deployment Dockerfile audit" above), scope moved to
Deployment itself. Same "never scoped beyond a one-line description"
starting point Integration was in before Batch 17 — settled via two
rounds of AskUserQuestion (2026-09-08).

**Round 1 — what does "Deployment" mean here.** Initial answer: a live
public demo, $0/month budget (same constraint LightYear-AI's own
CLAUDE.md already holds). Real free-tier research done for every piece
of the stack (Render/Fly.io for compute, Neon/Supabase for Postgres,
Upstash/Redis Cloud for Redis, Cloudflare R2/Backblaze B2 for object
storage, Qdrant Cloud vs. `pgvector`-on-Neon for vectors) — confirmed
via live web search, not assumed from training data, given how fast
free-tier terms change (Fly.io dropped its free tier entirely in
October 2024; Supabase tightened its pause-after-inactivity window in
February 2026). Two real code gaps surfaced by actually reading the
adapters, not guessed: `QdrantVectorStoreClient.__init__` only accepts
bare `host`/`port` (no `api_key`/HTTPS — Qdrant Cloud requires both),
and `CacheSettings` is bare `host`/`port` too (no TLS/password —
Upstash requires `rediss://` + a token). `MinioObjectStorageClient`
needed no equivalent fix — it already takes an arbitrary
`endpoint`/`access_key`/`secret_key`/`secure`, so swapping MinIO for
R2 would have been config-only.

**Round 2 — Prashant pulled back from live hosting entirely**, across
all four remaining provider-choice questions: "Let's drop the hosting
idea. Just we do integration with Git Action." Scope narrowed to CI
only — no hosting, no live URL, none of the Qdrant/Redis auth code
changes above (those were only needed for hosted providers). The
research above stays here for whenever hosting is picked back up, but
nothing from it was acted on.

**Batch 01 — ✅ done 2026-09-08.** `.github/workflows/ci.yml` — this
repo's first CI pipeline, ever. Confirmed via AskUserQuestion: real
Postgres/Redis/MinIO/Qdrant service containers in the backend job
(GitHub Actions `services:`), not just letting the suite's own
skip-if-unreachable fixtures skip everything the way a bare `pytest`
run does without Docker — the whole point of adding CI is to catch the
class of bug those fixtures otherwise hide (schema drift, real
persistence round-trips, real endpoint behavior), the same class of
bug this project has hit for real more than once (Batch 16's
`display_name` column, this session's `original_filename` column).

Two jobs, mirroring the repo's own two-toolchain split
(`Dockerfile.api`/`Dockerfile.web` never share a build): `backend`
(ruff → mypy → `alembic upgrade head` → pytest, against real service
containers) and `frontend` (prettier + eslint → svelte-check →
vitest, in `apps/web`). Every service image/port/credential in the
backend job's `services:` block matches `docker-compose.yml`'s own
values exactly — provably the same stack local dev runs, not a
parallel definition that could quietly drift from it.

Deliberately **three separate steps** (ruff / mypy / pytest) instead
of one `uv run python -m scripts.verify` call, even though that script
already aggregates ruff+mypy+pytest+six infra verifiers into a single
local command — wrapping them here would hide *which* gate failed
behind one job status in the Actions UI. Postgres's `POSTGRES_DB` is
created directly as `astrolearn_test`, not `astrolearn` — a CI runner
has no real database to protect, but this still satisfies root
`conftest.py`'s own fail-fast assertion (added after the 2026-08-31
data-loss incident), keeping this workflow honest about running
against the same guarded path local dev does. `apps/web/.env` is
generated from `.env.example` at job start, since `svelte-check`
statically resolves `$env/static/public` at check time — without a
real file present, `PUBLIC_API_BASE_URL` reads as undefined and every
file importing it fails, unrelated to any real type error.

**Not yet verified end-to-end** — this workflow has not run on GitHub
yet (needs a push to trigger it). **How to test:**

```
git add .github/workflows/ci.yml docs/development/MASTER_PROGRESS.md
git commit -m "ci: add GitHub Actions workflow (backend + frontend)"
git push
```

Then check the Actions tab on GitHub for both jobs going green. Locally,
the closest equivalent is `uv run python -m scripts.verify` (backend)
plus `npm run lint && npm run check && npm run test` from `apps/web`
(frontend) — not identical (that script includes six infra verifiers
this workflow doesn't run), but the closest single local command to
what CI now checks on every push.

**Git commit hint:** given above.

**Disclosed fix, found running this workflow's `frontend` job for
real (2026-09-08):** `npm run lint` failed with one real error —
`svelte/no-navigation-without-resolve` on `apps/web/src/routes/topics/
+page.svelte`'s APOD "Watch today's video" link (Batch 20). Not a bug
in that batch's own code — this rule (part of `eslint-plugin-svelte`'s
recommended config, already enabled in `eslint.config.js` before this
session) had simply never been run against this file until CI's
`npm run lint` step ran for the first time; `svelte-check`/`vitest`
both passed cleanly. False positive, confirmed: `resolve()` only
type-checks this app's own internal SvelteKit routes and can't wrap an
arbitrary external URL, and `apod.url` is NASA's own external video
link, not a route in this app. Fixed with a scoped
`eslint-disable-next-line` plus an explanatory comment on that one
line — not a blanket rule disable, since the rule is doing its job
correctly everywhere else.

**Second disclosed fix, found on the same first real CI run
(2026-09-08):** the `backend` job's `Initialize containers` step
failed outright — `minio/minio:latest` printed its own CLI help text
and exited instead of starting, producing `Error: Failed to initialize
container minio/minio:latest`. Root cause: GitHub Actions' `services:`
block has no `command:` key (only `image`/`env`/`ports`/`options`),
and the official MinIO image does nothing useful without an explicit
`server /data` command — unlike `docker-compose.yml`'s own `minio`
service, which works today only because Compose's `command:` key has
no such gap. Confirmed as a known, longstanding GitHub Actions
limitation (community discussion #26688, still open as of this
writing), not a mistake in how this workflow was written. Fixed by
moving MinIO out of `services:` entirely and starting it as a plain
`docker run -d ... minio/minio:latest server /data --console-address
":9001"` step instead, followed by a `curl`-based wait-loop step (30
retries, 2s apart) before anything else in the job runs — a normal
`docker run` accepts a command like any other, `services:` containers
don't. Postgres/Redis/Qdrant stayed as real `services:` entries; none
of their images need a runtime command argument the way MinIO's does.

**Third disclosed fix, same first real CI run:** `frontend` job's
`npm run test` step failed too, separately from the MinIO issue —
`vitest --run` reported all 14 real tests passing (4 test files, the
`server` project) but then crashed with an "Unhandled Error":
`browserType.launch: Executable doesn't exist ... chrome-headless-shell`.
Root cause: `vite.config.ts` defines a second Vitest project, `client`
(`vitest-browser-svelte`-driven Svelte component tests, running through
a real Chromium via Playwright) — even though zero files currently
match that project's `src/**/*.svelte.{test,spec}.ts` glob, Vitest
still spins up the browser pool to check for matches, which requires
Chromium's binary to actually be present. A dev machine that's run
this before has it cached; a fresh GitHub Actions runner doesn't.
Fixed by adding an `npx playwright install --with-deps chromium` step
before `npm run test` — `--with-deps` also pulls in the OS-level
libraries Chromium needs, which a bare `ubuntu-latest` runner has
neither. Not a workaround to skip the `client` project: if a real
`*.svelte.test.ts` file gets added later, CI should already be able to
run it, same as local dev can.

**Fourth disclosed fix, next CI run:** `backend` job's `alembic
upgrade head` step failed — `pydantic_core.ValidationError: 2
validation errors for ApplicationSettings: ai_provider.groq_api_key /
ai_provider.gemini_api_key — Field required`. Both are required fields
on `AIProviderSettings` with no default (`infrastructure/config/
settings.py`); `.env.example` ships them as empty strings, which
`pydantic-settings` accepts as a real (if empty) value — but this
workflow's `env:` block was hand-built from `.env.example`'s shape
rather than copied from it, and simply never set either key at all.
Pydantic treats "key never set" as a genuine validation failure, not a
falsy default. Fixed by adding both as empty strings; harmless since
`AI_PROVIDER__SKIP_LLM_CALLS=true` means neither is ever actually read.
Checked every other settings section
(`app`/`persistence`/`ai_provider.provider`/`conversation.
confidence_threshold`/`auth.secret_key`) for the same class of gap
before pushing again — no other required field is missing.

**Verified end-to-end 2026-09-08** — both jobs (`backend`: ruff, mypy,
alembic, pytest against real Postgres/Redis/MinIO/Qdrant containers;
`frontend`: prettier, eslint, svelte-check, vitest) went green on the
next push, all four disclosed fixes holding together. This repo's
first working CI pipeline.

### Batch 21 (Knowledge Domain) — Document.original_filename ✅ done 2026-08-31

Small, single-batch fix, not part of Milestone 9 — raised by Prashant
after noticing the Admin Documents GUI showed a real, readable title
for HTML documents ("Black Holes - NASA Science") but a raw UUID for
TEXT/PDF documents. Root cause (confirmed via investigation, not
guessed): `Document.title` is genuinely `None` for those — it's
best-effort extracted metadata (`infrastructure/extraction/multi_format_document_extractor.py`),
and plain text has no metadata concept at all while many real-world
PDFs simply lack a `/Title` field. HTML looks fine only because
`trafilatura` reliably finds a `<title>`/JSON-LD title for real web
pages — a coincidence of source richness, not a difference in upload
method or a distinct code path. The GUI's `document.title ?? document.id`
fallback was working exactly as written; there was just nothing better
than `id` to fall back to.

Fix: `Document` gains `original_filename` — the filename the
uploader's browser actually sent, always known at upload time (`POST
/documents` already 422s on a missing filename) and therefore required
on `Document.create()`, same "always known at creation, so required"
reasoning `display_name` becoming required on `Identity.create()`
already established in Batch 16. The plain constructor keeps it
optional (`None` default), for the same "nothing real to reconstruct"
reason `title`'s own default already exists — a Document uploaded
before this field existed has no original filename to recover.

`UploadDocument.execute()` already received `request.filename` (used
today only to resolve `source_format`/`object_key`'s extension, then
discarded) — now also threads it into `Document.create()`. Migration
`0015` adds a nullable `original_filename` column with **no backfill**:
unlike `display_name`'s migration (which could derive a placeholder
from `email`), there is no proxy data anywhere for a Document's real
original filename, so existing rows stay `NULL` and keep falling back
to `id`, exactly as before — only new uploads benefit going forward.
`DocumentResponseSchema` exposes the field; the GUI's two `title ?? id`
fallback sites (the table cell and the delete-confirmation label)
became `title ?? original_filename ?? id`.

Blast radius: 8 existing `Document.create()` call sites across 7 test
files needed an `original_filename=` kwarg added (mechanical fix, same
"expected fallout from a decision already made" pattern Batch 16's
48-call-site `display_name` fix already established) —
`tests/infrastructure/background/test_process_document_task.py`,
`tests/infrastructure/persistence/test_sqlalchemy_document_repository.py`,
`tests/infrastructure/persistence/test_sqlalchemy_chunk_repository.py`,
`apps/knowledge/tests/test_delete_document.py` (two call sites),
`apps/knowledge/tests/test_process_document.py`,
`domains/knowledge/tests/aggregates/test_document_creation.py` (two
call sites), `domains/knowledge/tests/repositories/test_document_repository_contract.py`.
New tests added (not just fixed): `UploadDocument` records the
original filename; a reconstructed Document (plain constructor)
defaults it to `None`; the SQLAlchemy repository round-trips it; the
`POST /documents` endpoint returns it.

### Pre-Deployment Dockerfile audit — ✅ done 2026-09-08

Prashant asked to close out anything genuinely pending before starting
Milestone 10 (Deployment). Auditing `Dockerfile.api` against every
domain/script it's supposed to ship surfaced two real bugs, both hidden
by dev mode (`docker-compose.override.yml`'s bind mounts paper over
both) and only visible on a plain, non-override build — exactly the
build Deployment will actually use.

**Bug 1 — `apps/integration/` was never added to `Dockerfile.api`'s
`COPY` list.** Every other domain (Knowledge, AI Intelligence,
Assessment, Analytics) got its own `COPY apps/<domain>/ apps/<domain>/`
line when it started being imported by `apps/api`; Conversation and
Integration both missed it — same gap
`docker-compose.override.yml`'s own comments already call out
repeatedly for its bind mounts, just never carried over to this file.
A production build would have failed with `ModuleNotFoundError: No
module named 'apps.integration'` the moment
`apps/api/routers/integration.py` imported it. Fixed: both missing
`COPY` lines added, with a comment pointing at this write-up.

**Bug 2 — `scripts/` was deliberately excluded from the image**, per
this file's own original comment ("not scripts/, tests/, or
apps/web"). That decision was wrong in practice: `README.md`'s
documented step 4 (seed the first Admin) is `docker compose exec api
uv run python -m scripts.seed_admin` — a command that, per this audit,
has likely never actually worked inside Docker, dev or prod, since
`scripts/` existed nowhere the container could see it. Confirmed live
by Prashant running exactly that command and getting
`ModuleNotFoundError: No module named 'scripts'`. His current real
Admin account already exists and logs in fine (seeded before this bug
was discovered, or recovered separately after the 2026-08-31 data-loss
incident) — so this wasn't an active outage, but any *fresh*
deployment (new database, no existing Admin) would hit this
immediately with no way to create its first account. Confirmed via
AskUserQuestion: bake `scripts/` into the image (matches the README as
documented) over rewriting the README to say "run on the host
instead" — `COPY scripts/ scripts/` added. Deliberately *not* added to
`docker-compose.override.yml`'s bind mounts alongside it:
`seed_admin.py` is a one-shot operational script, not something edited
in the live-reload loop the way `apps/`/`domains/`/`infrastructure/`
are, so the image copy is the only place it needs to exist.

**Verified end-to-end 2026-09-08** — Prashant ran the plain,
non-override build against both fixes: `astrolearn-ai-api` built clean
(300.9s, full rebuild since Dockerfile.api changed), `alembic upgrade
head` ran with no `ModuleNotFoundError` on `apps.integration`, and
`uv run python -m scripts.seed_admin` ran and correctly reported
"Admin identity already exists for admin@example.com; nothing to do"
— the idempotent no-op path, proving `scripts/` now resolves inside
the container and the command is safe to re-run against a database
that already has an Admin. Both Dockerfile bugs are confirmed fixed,
not just theoretically patched. **How to test (for reference / a
future fresh environment):**

```
docker compose -f docker-compose.yml up -d --build api
docker compose exec api uv run alembic upgrade head
docker compose exec -e SEED_ADMIN_EMAIL=admin@example.com \
  -e SEED_ADMIN_PASSWORD=change-me -e SEED_ADMIN_NAME=Admin \
  api uv run python -m scripts.seed_admin
```

All three should succeed with no `ModuleNotFoundError` — confirms both
fixes hold in the actual build Deployment will ship.

**Git commit hint:**

```
git add Dockerfile.api docs/development/MASTER_PROGRESS.md
git commit -m "fix(docker): add missing apps/integration and scripts/ to Dockerfile.api

Two real gaps found auditing the image before Milestone 10:
- apps/integration/ was never added to the COPY list (only bind-mounted
  in dev override) - a plain build would ModuleNotFoundError on it.
- scripts/ was deliberately excluded, but README's documented
  seed_admin workflow depends on it existing inside the container -
  that workflow has likely never worked as written until now."
```

- **Learning Domain (Milestone 6)** — not started. `Domain
  Interactions.md`'s own Example 2 sketch ("Assessment → Learning →
  Analytics") assumed this domain would exist before Analytics did;
  Analytics ended up built first and reports directly instead (see
  Analytics Batch-01's own docstring for that call). Revisit whether
  Learning is still needed, and if so, what's left for it once it
  exists.
- **Batch D (Admin Analytics), deferred sub-scope** — pagination/
  sorting/filtering shipped in Batch 14, chart/visualization shipped in
  Batch 15 (both 2026-08-26). Fully closed out.
- **Docs sync (2026-08-14)** — root `README.md` and
  `docs/development/DEVELOPER_WORKFLOW.md` were both out of date
  (README had no run instructions at all; DEVELOPER_WORKFLOW.md's own
  "Future Enhancements" section still listed Docker Compose/migrations/
  running FastAPI as *not yet* documented, despite all three being in
  daily use since Batch-29 through -32). Both refreshed with the real,
  current commands — Docker Compose, `alembic upgrade head`,
  `scripts.seed_admin`, backend `pytest`/`scripts.verify`, and the
  `apps/web` `format`/`check`/`lint`/`test` sequence. Worth a periodic
  re-check going forward so these don't drift stale again the way they
  did this time.

## Architecture Decision Records

| ADR | Decision | Status |
|-----|----------|--------|
| ADR-001 | Business domains independent of infrastructure | ✅ Accepted |
| ADR-002 | Long-running processes are event-driven | ✅ Accepted |
| ADR-003 | Workers execute jobs, not business logic | ✅ Accepted |
| ADR-004 | Modular monolith first | ✅ Accepted |
| ADR-005 | Vertical slice architecture | ✅ Accepted |
| ADR-006 | Shared kernel only once ≥3 domains need it | ✅ Accepted |
| ADR-007 | Infra capabilities expose one public API | ✅ Accepted |
| ADR-008 | Infra exceptions translated at the boundary | ✅ Accepted |
| ADR-009 | Knowledge Domain models discrete Facts (Quiz/Flashcard) | ✅ Accepted (refined same day) |
| ADR-010 | Knowledge Domain adds Document/Chunk vertical (open query) | ✅ Accepted |
| ADR-011 | Cross-talk between Fact/Topic and Document/Chunk verticals | ✅ Accepted |
| ADR-012 | New Conversation domain owns chat history | ✅ Accepted |
| ADR-013 | Document processing pipeline: extraction, chunking, async indexing | ✅ Accepted |

---

# Milestone 2 - Identity Domain

## Batch-01

- [✅] Package Structure
- [✅] Value Objects
- [✅] Entities
- [✅] Unit Tests

## Batch-02

- [✅] Identity Aggregate
- [✅] Aggregate Tests
- [✅] Production Review — completed 2026-08-06, see `LEARNING_LOG.md`
- [✅] Final Cleanup

### Production Review Findings (2026-08-06) — all resolved in Batch-03

- [✅] Invariant 4 (exactly one ActorType) not enforced — `ActorType` value
      object exists and is tested, but `Identity` aggregate has no field
      for it
- [✅] Aggregate and `LockMetadata` raise bare `ValueError` instead of the
      domain exceptions `ARCHITECTURE.md` requires (`InvalidIdentityStateError`,
      `InvalidLockMetadataError` already exist and are unused)
- [✅] `IdentityStatus` values (`PENDING/ACTIVE/LOCKED/DISABLED`) drift from
      `DOMAIN_MODEL.md`'s ubiquitous language (`Pending Verification/Active/
      Suspended/Deactivated`) — decide and align one direction
- [✅] `domains/identity/src/shared/` (enums.py, protocols.py, utils.py,
      validators.py) is empty and undocumented in `ARCHITECTURE.md` — remove
      or document
- [✅] `domains/identity/src/constants/` is empty and not in `ARCHITECTURE.md`'s
      package diagram — remove or document

## Batch-03 — Aggregate Hardening ✅ Complete (2026-08-06)

- [✅] Replace bare `ValueError` with domain exceptions across aggregate + `LockMetadata`, update tests
- [✅] Add `ActorType` to `Identity` aggregate, enforce Invariant 4
- [✅] Resolve `IdentityStatus` naming drift (`PENDING_VERIFICATION`/`DEACTIVATED`
      in code; docs updated to `Locked`/`IdentityLocked` to match the richer
      code model); remove dead `shared/`/`constants/` scaffolding
- [✅] Test Improvements — renamed tests to match, added `test_actor_type_is_set`

## Batch-04 — Domain Events ✅ Complete (2026-08-06)

- [✅] Domain Events — `DomainEvent` protocol + 9 events (IdentityRegistered,
      IdentityActivated, IdentityDeactivated, IdentityLocked, IdentityUnlocked,
      EmailChanged, PasswordChanged, RoleAssigned, RoleRevoked), one per real
      aggregate mutator; `pull_domain_events()` drain method added
- [✅] Event Tests — `tests/events/test_identity_events.py`, covering event
      content, no-op methods recording nothing, reconstruction vs. creation,
      and PasswordChanged carrying no credential material (Invariant 6)

## Batch-05 — Repository Port ✅ Complete (2026-08-06)

- [✅] Define `IdentityRepository` protocol — `save`, `find_by_id`, `find_by_email`
      only (matches today's real use cases; no speculative `list`/`delete`)
- [✅] Repository contract tests — `InMemoryIdentityRepository` fake +
      `tests/repositories/test_identity_repository_contract.py`, including an
      explicit `isinstance` check proving structural (not inheritance-based)
      Protocol conformance

## Architecture Boundary Enforcement ✅ Complete (2026-08-06)

- [✅] `tests/architecture/test_domain_boundaries.py` — AST-scans every file
      under `domains/*/src/` for forbidden infrastructure imports
      (SQLAlchemy, FastAPI, Redis, Celery, AI provider SDKs, etc.),
      mechanically enforcing ADR-001 instead of relying on review alone

## Batch-06 — Domain Services ✅ Complete (2026-08-06)

- [✅] `EmailUniquenessChecker` — enforces UC-001's "email must be unique"
      rule; constructor-injected with the `IdentityRepository` port (never a
      concrete adapter); raises `EmailAlreadyRegisteredError` (new exception)
      when violated
- [✅] Tests — `tests/services/test_email_uniqueness_checker.py`, using the
      `InMemoryIdentityRepository` fake from Batch-05

## ADR-005 Refinement ✅ Complete (2026-08-06)

- [✅] Decided: complete the Identity vertical end-to-end (one full working
      use case) as a reference before starting a second domain
- [✅] Found and resolved a real drift: ADR-005 originally showed one
      `apps/<capability>/` folder holding everything; actual code put pure
      business logic under `domains/identity/`. Updated ADR-005 to document
      the refined two-folder pattern (`domains/` = business logic,
      `apps/` = orchestration/composition, one-way dependency) as the
      accepted architecture going forward, not just for Identity

## Batch-07 — Application Layer: Register Identity end-to-end ✅ Complete (2026-08-06)

- [✅] `PasswordHasher` port — `domains/identity/src/repositories/`, next to
      `IdentityRepository`; that folder is now documented as this domain's
      outbound-ports home generally, not strictly persistence-only
- [✅] `FakePasswordHasher` + contract tests — `domains/identity/tests/repositories/`
- [✅] `apps/identity/use_cases/register_identity.py` — `RegisterIdentity`
      orchestrates `EmailUniquenessChecker` → `PasswordHasher` →
      `Identity.create()` → `IdentityRepository.save()` →
      `pull_domain_events()` for UC-001
- [✅] End-to-end test — `apps/identity/tests/test_register_identity.py`,
      exercising every layer of the Identity vertical together for the
      first time (7 tests: creation, persistence, password hashing, default
      role, event production, and email-uniqueness enforcement)
- [⏸] `composition.py` — deliberately **not built**. A composition root
      wires *real* adapters together; there are no real adapters yet (no
      SQLAlchemy-backed repository, no bcrypt-backed hasher — that's a
      future Infrastructure Adapters batch). Writing one now would only be
      able to wire fakes, which is just what the end-to-end test already
      does. Revisit once real adapters exist.

**Known simplification, tracked not hidden:** `RegisterIdentity` builds a
fresh "Student" `Role` inline on every registration rather than looking one
up, because Role/Permission management doesn't exist as its own capability
yet (no `RoleRepository`). Fine for proving the vertical works end-to-end;
needs revisiting once Role management is built.

## Batch-08 — Real Infrastructure Adapters, part 1: PasswordHasher ✅ Complete (2026-08-06)

- [✅] Decided: build real infrastructure adapters next (chosen over more
      use cases or a second domain), split into two batches — 08
      (PasswordHasher, no DB needed) and 09 (IdentityRepository, needs Postgres)
- [✅] `infrastructure/security/BcryptPasswordHasher` — real bcrypt adapter,
      satisfies `domains.identity.src.repositories.PasswordHasher`
      structurally, with no reference to that Protocol anywhere in its code
- [✅] `SecurityException` + `translate_bcrypt_exception` — first entry in
      the previously-empty `infrastructure/exceptions/translation.py`,
      following the same pattern `PersistenceException` already established
- [✅] Added `bcrypt>=4.0.1` to `pyproject.toml` — **run `uv sync` before
      verifying**
- [✅] Tests — `tests/infrastructure/security/test_bcrypt_password_hasher.py`:
      hash/verify round-trip, wrong password rejected, plaintext never
      stored, salting produces different hashes for the same password each
      time, Protocol conformance, and exception translation on a malformed
      hash
- [✅] Updated `docs/architecture/infrastructure/README.md`'s capability
      catalog to include Security

## Batch-09 — Real Infrastructure Adapters, part 2: IdentityRepository ✅ Complete (2026-08-06)

- [✅] SQLAlchemy ORM model — `infrastructure/persistence/models/identity_model.py`
      (`IdentityModel`), a separate class from the `Identity` aggregate on a
      shared `Base` (`infrastructure/persistence/models/base.py`), one
      `Base` per application rather than per domain
- [✅] `infrastructure/persistence/identity_mapper.py` — `to_model`,
      `apply_to_model`, `to_domain`; the one file that knows both the
      aggregate's shape and the ORM row's shape, kept separate from the
      repository so each file has exactly one reason to change
- [✅] `SqlAlchemyIdentityRepository` implementing `IdentityRepository` —
      `infrastructure/persistence/sqlalchemy_identity_repository.py`,
      2.0-style `select()`/`session.get()`, save() decides insert vs.
      update by primary-key lookup
- [✅] `translate_sqlalchemy_exception` — second entry in
      `infrastructure/exceptions/translation.py`, same `NoReturn` pattern
      as Batch-08's bcrypt translator
- [✅] `apps/identity/composition.py` — the composition root deferred twice
      before now built for real, wiring `SqlAlchemyIdentityRepository` +
      `BcryptPasswordHasher` into `RegisterIdentity`
- [✅] Integration tests —
      `tests/infrastructure/persistence/test_sqlalchemy_identity_repository.py`,
      against the real Postgres configured in `.env`; skips the whole
      module (not a failure) if that database isn't reachable. Covers
      Protocol conformance, save/find_by_id/find_by_email round-trips,
      save() updating rather than duplicating an existing row, and
      lock-metadata round-tripping

**Known simplification, tracked not hidden:** `IdentityModel` stores roles
as an embedded JSON snapshot (id, name, description per role), not
normalized `roles`/`permissions` tables with foreign keys — consistent
with Batch-07's simplification (no `RoleRepository` exists yet, so a fully
relational Role/Permission schema would model a capability that isn't a
real use case). Revisit together once Role/Permission management becomes
its own vertical.

`sqlalchemy` and `psycopg[binary]` were already present in `pyproject.toml`
(added when the `infrastructure/persistence/` engine/session scaffolding
was first built) — no dependency change needed for this batch.

---

## Identity Vertical — Reference Slice Complete (2026-08-06)

Registration (UC-001) now runs start to finish against real infrastructure:
real bcrypt hashing, a real Postgres-backed repository, wired through a real
composition root. This was the explicit goal set before Batch-07 — one
fully real vertical slice as a working reference before starting a second
domain or extending Identity further.

---

## Batch-10 — Authenticate Identity (UC-003) ✅ Complete (2026-08-07)

- [✅] `InvalidCredentialsError` — new domain exception
      (`domains/identity/src/exceptions/identity_exceptions.py`), raised for
      *both* "no such email" and "wrong password" so a caller can't
      distinguish the two and enumerate registered emails
- [✅] `AuthenticationService` — second domain service
      (`domains/identity/src/services/authentication_service.py`), same
      constructor-injected-ports discipline as `EmailUniquenessChecker`.
      Deliberately does **not** check `is_active` — that invariant already
      lives on `Identity.record_login()`, so `AuthenticateIdentity` reuses
      it instead of checking status twice
- [✅] `apps/identity/use_cases/authenticate_identity.py` — `AuthenticateIdentity`
      orchestrates `AuthenticationService.authenticate()` →
      `Identity.record_login()` → `IdentityRepository.save()` →
      `pull_domain_events()` for UC-003
- [✅] `apps/identity/composition.py` — added `build_authenticate_identity()`
      alongside `build_register_identity()`, both real-adapter composition
      functions now live side by side
- [✅] Tests —
      `domains/identity/tests/services/test_authentication_service.py`
      (credential matching, the "same error either way" property, and
      proof that a non-Active identity still authenticates here since that
      check is delegated) and
      `apps/identity/tests/test_authenticate_identity.py` (full stack,
      including the not-Active case raising via `record_login()`)

**Known simplification, tracked not hidden:** `record_login()` doesn't
record a domain event yet. `USE_CASES.md` already marks `IdentityAuthenticated`
as an "optional future audit event" for UC-003 — consistent with the
project's standing rule of not building events before a real use case
needs them. `AuthenticateIdentityResult.events` exists on the result shape
regardless (matching `RegisterIdentityResult`), and is simply empty today.

---

## Batch-11 — Activate Identity (UC-009) ✅ Complete (2026-08-07)

- [✅] `IdentityNotFoundError` — new domain exception for by-id lookups
      that come back empty; distinct from `InvalidCredentialsError`
      (which deliberately hides whether an email is registered) since
      by-id operations already target a known identity, so there's no
      enumeration risk to protect against
- [✅] `apps/identity/use_cases/activate_identity.py` — `ActivateIdentity`,
      the simplest use case yet: find by id → `Identity.activate()` →
      save → `pull_domain_events()`. No domain service — "does this id
      exist" isn't cross-aggregate business logic the way UC-001/UC-003's
      rules are, so it's handled directly in the use case
- [✅] `apps/identity/composition.py` — added `build_activate_identity()`;
      all three `build_*` functions now live side by side
- [✅] Tests — `apps/identity/tests/test_activate_identity.py`: activates a
      Pending identity, persists it, returns `IdentityActivated`, raises
      `IdentityNotFoundError` for an unknown id, raises
      `InvalidIdentityStateError` for a Locked identity (aggregate's own
      existing rule, not re-implemented here)
- [✅] `scripts/verify_identity_vertical.py` — new runnable script, **not**
      part of the pytest suite: walks Register → Activate → Authenticate
      (success) → Authenticate (wrong password, expected failure) through
      the real composition root against real Postgres + real bcrypt, with
      per-step console output. Cleans up the row it creates. Deliberately
      excluded from `scripts/verify.py`'s "all" list, since it's the first
      verification step that requires a live database — every existing
      `verify_*.py` step (including `verify_persistence.py`) is safe to
      run with no database connected at all. Run on demand:
      `uv run python -m scripts.verify_identity_vertical`

Building this script first (before Batch-11's code) is what surfaced the
need for `ActivateIdentity` in the first place: Authenticate requires an
Active identity, and there was no real use case to get one there — only a
direct aggregate call the script had to work around. Once `ActivateIdentity`
existed, that workaround was deleted from the script.

---

## Roadmap Checkpoint (2026-08-07)

Prashant asked for a direction check against the project's own roadmap
docs (`docs/architecture/roadmap/`, `docs/architecture/domains/README.md`,
`docs/engineering/journey/Milestones.md`). Findings, for reference:

- We're in Release 1.0 (Foundation), Engineering Story 05 (Domain
  Development, "in progress"). Story 04 (Application Foundation — FastAPI,
  real HTTP endpoints, Alembic migrations) is still "planned": nothing
  built so far is reachable outside a Python script or pytest.
- Identity is 1 of 8 catalogued domains (Domain Model.md), and 3 of its 11
  catalogued use cases (Register, Authenticate, Activate).
- No GUI technology is decided anywhere in the docs — Technology Stack.md
  has no frontend section at all.

**Decisions made:** keep extending Identity before starting Story 04's API
layer or a second domain. Defer the GUI technology choice — a REST API
underneath works with any frontend, so nothing is blocked by leaving it
open.

**Scope confirmed (2026-08-07, same session):** this project stays
**local-only** — no cloud hosting, no production deployment target.
Release Roadmap's "Deployment" milestone and Release 3.0's distributed-
platform items (independent scaling, service extraction) are learning
exercises to reason about at most, not things we'll actually stand up.
The finish line Prashant described: full use-case coverage across all 8
catalogued domains, Story 04's API layer (FastAPI, real endpoints,
Alembic) built and running locally, and — last, once the API exists — a
lightweight GUI (React or similar) wired up against it. Everything
between here and there (Redis, Qdrant, MinIO, Celery) gets introduced
locally, one real use case at a time, the same way Postgres and bcrypt
were: not installed speculatively ahead of a use case that needs them.

---

## Batch-12 — Change Password (UC-004) ✅ Complete (2026-08-07)

- [✅] `PlainPassword` value object — new, closes a real gap: both UC-001
      and UC-004 have always declared "password must satisfy security
      policy" as a business rule, but nothing enforced it until now (any
      string, including an empty one, was hashed and stored). Minimum
      length only (8 chars), no complexity rules — matches current
      password-guidance consensus (length over arbitrary complexity).
      `__repr__`/`__str__` mask the value so it can never leak into logs
- [✅] Three new exceptions — `InvalidPasswordPolicyError`,
      `CurrentPasswordIncorrectError`, `NewPasswordMustDifferFromCurrentError`.
      `CurrentPasswordIncorrectError` is deliberately distinct from
      `InvalidCredentialsError`: Change Password already knows which
      identity it's acting on, so there's no enumeration risk to hide
      behind a generic message the way login has to
- [✅] `RegisterIdentity` retrofitted to route `request.password` through
      `PlainPassword.from_string()` before hashing — UC-001's own
      declared rule, silently unenforced until this batch
- [✅] `PasswordChangeService` — third domain service. Only needs
      `PasswordHasher` (not the repository — Change Password already has
      the Identity in hand). Verifies the current password, and rejects a
      new password matching the current one by *re-verifying* the new
      plaintext against the old hash — checking hash equality directly
      would never work, since bcrypt salts every hash
- [✅] `apps/identity/use_cases/change_password.py` — `ChangePassword`
      orchestrates find-by-id → `PasswordChangeService` →
      `Identity.change_password()` → save → `pull_domain_events()`
- [✅] `apps/identity/composition.py` — added `build_change_password()`
- [✅] `scripts/verify_identity_vertical.py` — extended to Change Password
      → re-authenticate with the new password → confirm the old password
      is now rejected
- [✅] Tests — `test_plain_password.py`, `test_password_change_service.py`,
      `test_change_password.py`, plus a new policy-rejection test added
      to `test_register_identity.py`

---

## Batch-13 — Lock Identity (UC-008) + Unlock companion ✅ Complete (2026-08-07)

- [✅] `LockReason.from_string()` — wires up `InvalidLockReasonError`,
      which had existed since early sessions but was never actually
      raised anywhere. Direct enum construction (`LockReason(value)`)
      still works and still raises a plain `ValueError`, unchanged, so no
      existing test broke; `from_string` is the new boundary-facing entry
      point, matching the convention every other domain string-backed
      value (`Email`, `RoleName`, ...) already follows
- [✅] `apps/identity/use_cases/lock_identity.py` — `LockIdentity`. Sets
      `locked_at` itself (`datetime.now(UTC)`), never trusts a caller-
      supplied timestamp. Every real rule (only Active can be locked,
      locking twice is a no-op) already lived on `Identity.lock()`
- [✅] `apps/identity/use_cases/unlock_identity.py` — `UnlockIdentity`, an
      **uncatalogued companion**, not its own numbered UC. Necessary
      because `Identity.activate()` explicitly refuses a Locked identity
      ("must be unlocked before activation") — without this, `LockIdentity`
      would have no way to ever be reversed through the application layer
- [✅] `apps/identity/composition.py` — `build_lock_identity()`,
      `build_unlock_identity()`
- [✅] `scripts/verify_identity_vertical.py` — extended: lock the identity,
      confirm login is rejected (`InvalidIdentityStateError`, not
      `InvalidCredentialsError` — a locked account with the *correct*
      password gets a specific, informative error, unlike an unknown
      email or wrong password), unlock, confirm login works again
- [✅] Tests — `test_lock_reason.py` (`from_string` success/failure),
      `test_lock_identity.py`, `test_unlock_identity.py`

---

## Batch-14 — Get Identity Details (UC-011) ✅ Complete (2026-08-07)

- [✅] `apps/identity/use_cases/get_identity_details.py` — `GetIdentityDetails`,
      the simplest use case yet and the first read-only one: no domain
      service, no `repository.save()`, no events on the result (nothing
      happened, so nothing was recorded)
- [✅] `apps/identity/composition.py` — `build_get_identity_details()`
- [✅] `scripts/verify_identity_vertical.py` — extended to a 12th step
- [✅] Tests — `test_get_identity_details.py`

**Known simplifications, tracked not hidden:** UC-011 calls its output an
"Identity Summary," implying a slimmer read-model projection; this
returns the full `Identity` aggregate instead, matching every other use
case's result shape — a real projection is worth building once something
actually consumes it (Story 04 deciding what to serialize back to a
caller). UC-011's second business rule, "Caller must be authorized," has
no way to be checked yet — there's no authenticated-caller/session
concept anywhere in the codebase; that's explicitly Story 04's job, not
something to fake here.

**Process note:** this batch was built once, reverted in full (code and
docs) because Batch-13 hadn't been committed yet, then rebuilt identically
after Batch-13's commit landed. No design changed between the two passes.

---

## Batch-15 — Deactivate Identity (UC-010) ✅ Complete (2026-08-07)

- [✅] `apps/identity/use_cases/deactivate_identity.py` — `DeactivateIdentity`,
      same minimal shape as Activate/Lock/Unlock (no domain service).
      `Identity.deactivate()` works from *any* status (Pending, Active, or
      Locked) straight to Deactivated, unlike `lock()` which requires
      Active — a deliberate difference, not an inconsistency: deactivation
      is a terminal administrative action that should always be possible
- [✅] `apps/identity/composition.py` — `build_deactivate_identity()`
- [✅] `scripts/verify_identity_vertical.py` — extended to 14 steps: ends
      by deactivating and confirming login is rejected afterward
- [✅] Tests — `test_deactivate_identity.py` (from Pending, from Active,
      persistence, event, not-found)

---

## Identity Vertical — Seven Use Cases Complete (2026-08-07)

Register, Authenticate, Activate, Change Password, Lock, Unlock (uncatalogued
companion), Get Identity Details, Deactivate — all real, all sharing one
composition root, all exercised together in `verify_identity_vertical.py`'s
14-step walkthrough against real Postgres and bcrypt. Every use case built
at this effort level (find-by-id-or-simple-lookup, delegate to the
aggregate or a domain service, persist, return) is now done. What's left
in `USE_CASES.md`'s catalogue — Verify Identity (UC-002) and Reset
Password (UC-005) — both need a verification-token capability that
doesn't exist yet, a meaningfully bigger scope. Assign/Revoke Role
(UC-006/007) need real Role management (no `RoleRepository` — tracked
since Batch-07). Next decision: build the token capability, build Role
management, or treat Identity as reference-complete and start Story 04
(API layer) or a second domain.

---

## Identity Domain — Pending/Missing Use Cases (2026-08-07)

Decision: move to Story 04 (API layer) now rather than closing these
first — they don't block an API, and the API is what makes Identity
actually usable. Tracked here so they aren't forgotten, not because
they're scheduled next.

| UC | Use Case | Why it's pending |
|----|----------|-------------------|
| UC-002 | Verify Identity | Needs a verification-token capability (generate, store, expire, redeem a token) that doesn't exist anywhere in the codebase yet |
| UC-005 | Reset Password | Same blocker as UC-002 — a reset token is the same capability, different redemption path |
| UC-006 | Assign Role | Needs a real `RoleRepository`; roles currently live as embedded JSON on `IdentityModel` (tracked since Batch-07/09), no standalone Role management exists |
| UC-007 | Revoke Role | Same blocker as UC-006 |

Also tracked, uncatalogued: `USE_CASES.md`'s "Future Use Cases" list (MFA,
SSO, Social Login, Passwordless Auth, API Key Management, Service Account
Authentication, Device Registration, Session Management) — explicitly
future scope, no UC numbers assigned, not pending work.

Full detail on each also lives in `domains/identity/docs/USE_CASES.md`'s
catalogue table, kept in sync with this section.

---

## Batch-16 — Story 04 kickoff: FastAPI skeleton + first endpoint ✅ Complete (2026-08-07)

- [✅] Added `fastapi`, `uvicorn[standard]`, `email-validator` (runtime) and
      `httpx` (dev, needed by FastAPI's `TestClient`) to `pyproject.toml` —
      **run `uv sync` before testing/running the API**
- [✅] `apps/api/main.py` — the FastAPI app. `lifespan` calls the same
      `initialize_application()`/`shutdown_application()` every script
      already uses (`infrastructure.bootstrap`) — no separate, API-only
      init path. `GET /health` added as a dependency-free liveness check.
      Run locally: `uv run uvicorn apps.api.main:app --reload`
- [✅] `apps/api/dependencies.py` — `get_db_session()`, a per-request
      `Session` dependency. No transaction wrapper needed here:
      `SqlAlchemyIdentityRepository.save()` already commits internally
      (Batch-09), so this dependency's only job is closing the session
      afterward
- [✅] `apps/api/errors.py` — one exception handler registered for the
      whole `IdentityDomainError` hierarchy, mapping each concrete
      exception to an HTTP status (409/404/401/422, 400 fallback) with
      the reasoning written out per-exception in the module docstring.
      Same "one seam" idea as `infrastructure/exceptions/translation.py`,
      one level up
- [✅] `apps/api/schemas/identity.py` — `RegisterIdentityRequestSchema`
      (Pydantic, HTTP-shape validation only) and `IdentityResponseSchema`
      (`from_identity()` classmethod), a deliberately thin projection
      (id/email/actor_type/status/created_at) — the "Identity Summary"
      read-model UC-011 called for but never built, since this is the
      first place anything outside a script/pytest serializes an Identity
- [✅] `apps/api/routers/identity.py` — `POST /identities` (UC-001,
      Register Identity), the only endpoint wired this batch. Thin:
      parse → `build_register_identity(session)` → execute → project.
      No business logic; exceptions fall through to the app-wide handler
- [✅] Tests — `apps/api/tests/test_register_endpoint.py`, real FastAPI
      `TestClient` against real Postgres via a test-scoped engine/session
      (dependency-overridden, not the app's own global session factory).
      Same skip-if-unreachable pattern as Batch-09's repository
      integration tests. Covers 201 success, 409 on duplicate email, 422
      on a policy-violating password, and the DB-free health check

**Fixed after initial write-up (2026-08-07, same day):** running on Python
3.14 surfaced two real mypy errors in `apps/api/errors.py` — Starlette's
`add_exception_handler` types its handler contravariantly as
`Callable[[Request, Exception], ...]`, so a handler typed for the
narrower `IdentityDomainError` (and a lookup dict keyed by
`type[IdentityDomainError]`) is a genuine type error, not a 3.14
artifact. Fixed by widening `identity_domain_error_handler`'s parameter
to `Exception` and `_STATUS_BY_EXCEPTION`'s key type to `type[Exception]`
— the body never relied on any `IdentityDomainError`-specific attribute,
so nothing about the runtime behavior changed. Separately, this
Starlette version renamed `HTTP_422_UNPROCESSABLE_ENTITY` to
`HTTP_422_UNPROCESSABLE_CONTENT` (same numeric code, 422) — updated to
clear a deprecation warning in the pytest run. A second warning
(`StarletteDeprecationWarning` about `httpx` vs `httpx2`) was initially
left alone as cosmetic, then fixed properly once confirmed `httpx2` is a
real, actively maintained package (Pydantic took over stewardship,
v2.9.1 as of last month) rather than something speculative — swapped the
dev dependency from `httpx>=0.28.0` to `httpx2>=2.9.0` in `pyproject.toml`.

**Scope note:** only Register Identity got an endpoint this batch — the
other seven use cases (Authenticate, Activate, Change Password, Lock,
Unlock, Get Identity Details, Deactivate) each get their own endpoint one
batch at a time, same discipline as every other part of this project.

---

## Batch-17 — Authenticate endpoint ✅ Complete (2026-08-07)

- [✅] `apps/api/schemas/identity.py` — `AuthenticateIdentityRequestSchema`
      (email, password). Deliberately no `min_length` on password unlike
      `RegisterIdentityRequestSchema` — a login attempt with a short
      password should fail as "wrong credentials" (401), not "malformed
      request" (422); password *policy* only applies when setting a
      password, not when presenting one
- [✅] `apps/api/routers/identity.py` — `POST /identities/authenticate`
      (UC-003), same thin shape as `register_identity`. Returns the same
      `IdentityResponseSchema` projection as registration — no
      session/token concept exists yet, so a successful login just
      returns the authenticated Identity, not faking a token that isn't
      real yet
- [✅] `apps/api/tests/conftest.py` — new file: extracted the
      `engine`/`session`/`client` fixtures out of
      `test_register_endpoint.py` once a second endpoint test module
      needed the identical real-Postgres TestClient setup. `session` is
      now also exposed on its own (not just wrapped in `client`), so a
      test can seed state directly through the domain/repository layer
      (e.g. activating an identity) when the endpoint that would do that
      HTTP-side doesn't exist yet
- [✅] `apps/api/tests/test_authenticate_endpoint.py` — 200 success (via a
      register-then-activate-directly-through-the-repository helper, since
      Activate has no endpoint yet), 401 wrong password, 401 unknown
      email, 409 for a not-yet-Active identity

**Design note:** authenticating a Pending identity through the API
surfaces as 409 (via `InvalidIdentityStateError`), already mapped in
`errors.py` since Batch-16 — no new status mapping needed this batch.

---

## Batch-18 — Alembic Migrations ✅ Complete (2026-08-07)

- [✅] Added `alembic>=1.14.0` to `pyproject.toml` — **run `uv sync`**
- [✅] `alembic.ini` at repo root — deliberately no `sqlalchemy.url` in
      the file itself; `env.py` injects the real URL from
      `infrastructure.config.get_settings().persistence.database_url`
      (the same PERSISTENCE__* settings every composition-root/script/test
      already connects with), so migrations can never silently run
      against a different database than the app
- [✅] `alembic/env.py` — `target_metadata = Base.metadata` from
      `infrastructure.persistence.Base` — the same declarative Base every
      ORM model already registers against, so a future domain's ORM
      model needs nothing Identity-specific to be picked up by Alembic
- [✅] `alembic/script.py.mako` — standard revision template
- [✅] `alembic/versions/0001_create_identities_table.py` — **hand-written,
      not autogenerated.** Autogenerate needs a live connection to diff
      against; this session can't reach Prashant's real Postgres (the
      bash tool still can't cross this project's mounted-folder UNC
      path). Written to match `IdentityModel` column-for-column instead.
- [✅] `scripts/verify_identity_vertical.py` — removed its own
      `Base.metadata.create_all()` call. The script now assumes the
      schema is already migrated (`uv run alembic upgrade head` first)
      and fails loudly with a clear SQLAlchemy error if the table doesn't
      exist, instead of silently creating it — migrations are now the one
      source of truth for schema, not every script that happens to touch
      the database
- [✅] Both integration-test `engine` fixtures
      (`apps/api/tests/conftest.py`,
      `tests/infrastructure/persistence/test_sqlalchemy_identity_repository.py`)
      **kept** their own `Base.metadata.create_all()` — deliberately, not
      an oversight. Documented in both files: Alembic governs real
      dev/local-run schema evolution; tests build a throwaway schema
      straight from current ORM metadata for speed and independence from
      migration state. If the two ever describe a different schema,
      that's a missing migration, not a fixture bug.

**One-time step required before first use — your real dev Postgres
likely already has an `identities` table** (created by
`Base.metadata.create_all()` runs from before this batch, via the verify
script or tests). Two ways to reconcile it with Alembic, pick one:

- **Clean start (loses any rows in that table — fine, it's local/disposable
  data):** drop the table, then apply the migration for real:
  ```
  psql "$YOUR_DATABASE_URL" -c "DROP TABLE IF EXISTS identities;"
  uv run alembic upgrade head
  ```
- **Keep the table as-is (recommended — no DDL, no data loss):** the
  existing table already matches migration `0001` exactly (same model),
  so just tell Alembic it's already applied:
  ```
  uv run alembic stamp head
  ```

Either way, `uv run alembic current` afterward should show `0001` as the
applied revision. Every future schema change is a new migration from here
on (`uv run alembic revision -m "..."`, then `upgrade head`).

---

**Status: code written, working, walked through in detail, ready to
commit.** `alembic stamp head` and `alembic current` both ran
successfully against the real dev database (confirmed `0001 (head)`).
The Alembic deep-dive (env.py execution model, stamp vs. upgrade, the
revision chain, `.mako` templates, and who's responsible for schema
creation now that `create_all()` is gone from the verify script) is
recorded in `LEARNING_LOG.md`'s Session 24 entry, with a diagram at
`docs/development/diagrams/alembic-sqlalchemy-flow.svg`.

One real bug found and fixed along the way: the first `alembic.ini`
was missing `prepend_sys_path = .`, so `env.py`'s
`from infrastructure.config import get_settings` failed with
`ModuleNotFoundError: No module named 'infrastructure'` — Alembic
doesn't add the working directory to `sys.path` the way `python -m`
does, so it couldn't see this project's own packages. Fixed by adding
that setting; documented inline in `alembic.ini` so it isn't a mystery
later.

---

## Batch-19 — Activate endpoint ✅ Complete (2026-08-07)

- [✅] `apps/api/routers/identity.py` — `POST /identities/{identity_id}/activate`
      (UC-009). No request body, path param only, same thin shape as
      the other two endpoints
- [✅] **Real gap found and fixed while wiring it:** the path param was
      first typed `str`, which would let a malformed id (e.g.
      `/identities/not-a-uuid/activate`) reach `IdentityId.from_string()`
      and raise `InvalidIdentityIdError` — a plain `ValueError`, not an
      `IdentityDomainError`, so `errors.py`'s app-wide handler doesn't
      cover it and it would have surfaced as an unhandled 500. Fixed by
      typing the param `UUID` instead, so FastAPI/Pydantic rejects a
      malformed id with a 422 before the use case ever runs — no new
      exception-handler mapping needed
- [✅] `apps/api/tests/test_activate_endpoint.py` — 200 success, 404
      unknown id, 422 malformed id
- [✅] `apps/api/tests/test_authenticate_endpoint.py` — `_register_and_activate`
      now calls the real `POST /identities/{id}/activate` endpoint
      instead of reaching into `SqlAlchemyIdentityRepository` directly —
      the workaround flagged in Batch-17/Session 22 as temporary is gone

---

## Batch-20 — Deactivate + Lock + Unlock endpoints ✅ Complete (2026-08-07)

- [✅] `apps/api/routers/identity.py` — three new endpoints:
      `POST /identities/{id}/deactivate` (UC-010, no body),
      `POST /identities/{id}/lock` (UC-008, body: reason + locked_by),
      `POST /identities/{id}/unlock` (companion to UC-008, no body).
      All three follow the `UUID`-typed path param pattern established
      in Batch-19 (malformed id -> automatic 422, not an unhandled 500)
- [✅] `apps/api/schemas/identity.py` — `LockIdentityRequestSchema`.
      `reason` is typed as the domain's own `LockReason` enum (same
      pattern as `actor_type` on registration) — an invalid reason
      string is rejected by Pydantic with a 422 before the endpoint body
      even runs, no extra exception mapping needed. No `locked_at`
      field — the use case sets that itself, request can't override it
- [✅] Tests — `test_deactivate_endpoint.py` (200, works from Pending
      without activating first — the HTTP-level proof of
      `deactivate()`'s deliberately-no-precondition rule, 404, 422),
      `test_lock_unlock_endpoints.py` (lock 200/409-not-Active/
      422-bad-reason/404, unlock 200/404)

Planned as one batch since all three are mechanically identical to
Batch-19's Activate endpoint — no new design decisions, just repeating
the pattern three more times.

---

## Batch-21 — Get Identity Details endpoint ✅ Complete (2026-08-07)

- [✅] `apps/api/routers/identity.py` — `GET /identities/{identity_id}`
      (UC-011). The first GET endpoint: read-only, no body, `UUID`-typed
      path param same as every other by-id endpoint. `IdentityNotFoundError`
      -> 404 via the app-wide handler
- [✅] **Gap made explicit, not fixed:** `GetIdentityDetails`' own
      docstring already flagged UC-011's "caller must be authorized" rule
      as unenforced (no authenticated-caller/session concept exists yet).
      This endpoint is the first place that gap becomes reachable over
      HTTP — any caller who knows or guesses a valid id can fetch its
      details. Documented directly in the endpoint's own docstring rather
      than silently shipping it; not fixed here, since authorization is
      its own capability, not a placeholder check to bolt on
- [✅] Tests — `test_get_identity_details_endpoint.py` (200 with correct
      body, 404 unknown id, 422 malformed id)

---

## Batch-22 — Change Password endpoint ✅ Complete (2026-08-07) — Identity API surface complete

- [✅] `apps/api/schemas/identity.py` — `ChangePasswordRequestSchema`.
      Same asymmetry as `RegisterIdentityRequestSchema` vs.
      `AuthenticateIdentityRequestSchema`: `current_password` has no
      `min_length` (it's presented, like a login credential — wrong
      should read 401, not 422); `new_password` only rules out an empty
      string at the schema boundary, real policy stays in the domain
      (`PlainPassword.from_string()`)
- [✅] `apps/api/routers/identity.py` — `POST /identities/{id}/change-password`
      (UC-004). Most exception paths of any endpoint so far, all already
      covered by the existing app-wide handler — no new mapping needed:
      404 (unknown id), 401 (wrong current password —
      `CurrentPasswordIncorrectError`), 422 ×2 (weak new password,
      new-password-same-as-current)
- [✅] Tests — `test_change_password_endpoint.py`. The success test goes
      further than "200 returned": it activates the identity and proves
      the *new* password authenticates while the *old* one now gets
      rejected with 401 — actual behavior change, not just a status code

**All eight Identity use cases built in `apps/identity/` are now
reachable over HTTP** (Register, Authenticate, Activate, Deactivate,
Lock, Unlock, Get Identity Details, Change Password). Still pending, as
tracked since Batch-16 (see `USE_CASES.md`'s catalogue): Verify Identity
and Reset Password (need a verification-token capability), Assign/Revoke
Role (need real Role management) — neither blocks anything built so far.

---

## Roadmap Checkpoint — Admin-Approval Direction (2026-08-07)

Long discussion on what comes before the GUI. Landed on: self-registered
Students land in `PENDING_VERIFICATION` (already true today) and an
**Admin manually approves them** — no email/SMTP infrastructure needed
(none exists — checked `infrastructure/config/settings.py`, no SMTP
section at all), simpler than a token-based email-verification flow, and
a better fit for a small, local, single-admin educational app than a
stranger-facing public signup flow. This fully replaces the earlier
token/email "Verify Identity" (UC-002) plan.

That decision, plus the standing "no real session/authorization exists"
gap flagged since Batch-21, expands into three batches before the GUI:

- **Batch-23** (this one) — minimal session/auth: login issues a token,
  a dependency resolves the caller from it
- **Batch-24** — Admin bootstrap + authorization: one seeded Admin
  identity, a `require_admin` dependency, lock down
  Activate/Lock/Unlock/Deactivate to Admin-only
- **Batch-25** — list-pending-identities: the query an Admin actually
  needs to see who's waiting for approval (`IdentityRepository` only has
  `save`/`find_by_id`/`find_by_email` today — nothing to list by status)

Frontend decision made alongside this: **SvelteKit** — Prashant already
knows React, so a different reactivity model (compiled, no virtual DOM)
teaches more than another JSX-based framework would; mature and
lightweight enough to fit the project's own "lightweight framework"
framing from the original scope note.

---

## Batch-23 — Minimal session/auth capability ✅ Complete (2026-08-07)

- [✅] Added `pyjwt>=2.9.0` to `pyproject.toml` — **run `uv sync`**
- [✅] **Breaking config change — action required:** `infrastructure/config/settings.py`
      gained a new required `AuthSettings` section (`secret_key`,
      `algorithm`, `access_token_expire_minutes`) on `ApplicationSettings`.
      `get_settings()` will now fail at startup for *any* script, test,
      or the API itself until `.env` has `AUTH__SECRET_KEY` (and
      optionally `AUTH__ALGORITHM`, `AUTH__ACCESS_TOKEN_EXPIRE_MINUTES`)
      set. `.env.example` updated with the new keys and a one-liner to
      generate a real secret (`python -c "import secrets; print(secrets.token_urlsafe(32))"`).
      **Add this to your real `.env` before running anything.**
- [✅] `infrastructure/security/jwt_token_service.py` — `JwtTokenService`
      (`issue_token`/`decode_token`) and `InvalidSessionTokenError`.
      Deliberately does **not** implement a domain port the way
      `BcryptPasswordHasher` does — the Identity domain has no business
      reason to know sessions exist; this lives in infrastructure and is
      used directly by `apps/api/`, never by `domains/identity` or
      `apps/identity`. Stateless (the signed token itself is the only
      session record — no session table), so it can't be revoked before
      expiry; documented as a tracked simplification, acceptable for a
      local single-admin learning project
- [✅] `apps/api/dependencies.py` — `get_token_service()` and
      `get_current_identity()`. The latter is the actual auth gate: three
      distinct failure modes (invalid/expired token; a forged token whose
      `sub` claim isn't a valid UUID — same class of gap Batch-19 fixed
      for the `{identity_id}` path param, here reachable through a
      token's payload instead; token names an identity that no longer
      exists) all collapse into the same generic 401, same
      no-enumeration principle `InvalidCredentialsError` already follows
- [✅] `apps/api/schemas/identity.py` — `TokenResponseSchema`
      (`access_token`, `token_type`, `identity`)
- [✅] `apps/api/routers/identity.py` — `POST /identities/authenticate`
      now returns `TokenResponseSchema` instead of just identity details;
      new `GET /identities/me`, the first protected endpoint — no id in
      the path or body, the caller is entirely determined by their token
- [✅] Tests — `tests/infrastructure/security/test_jwt_token_service.py`
      (hermetic unit tests: round-trip, wrong key, expired, malformed),
      `apps/api/tests/test_me_endpoint.py` (200 success, 401 missing/
      malformed/wrong-key/unknown-identity token), updated
      `test_authenticate_endpoint.py` for the new response shape plus a
      token round-trip test through `/me`

**Real bug caught and fixed while building this, not after:** a
module-level `HTTPException` singleton reused across every 401 response
would have its `__cause__`/`__traceback__` mutated by every `raise ...
from exc` — unsafe under concurrent async requests. Replaced with a
`_unauthorized()` factory function that builds a fresh exception each
time.

---

**Post-Batch-23 fixes (2026-08-07):** `.env.example` had carried stale
flat-style keys (`APP_NAME`, `POSTGRES_HOST`, ...) since before this
session that never actually matched `env_nested_delimiter="__"` —
rewritten to match the real `.env` convention exactly
(`APP__NAME`, `PERSISTENCE__HOST`, ...), including the Redis/MinIO/Qdrant
sections that were missing the corresponding real-config names entirely.
Also fixed 8 `InsecureKeyLengthWarning`s in the JWT tests — the literal
test secret keys were under PyJWT's 32-byte recommended minimum for
HS256; lengthened them, which is both the fix and the actually-correct
practice (not a suppression).

---

## Batch-23b — Self-serve role selection ✅ Complete (2026-08-07)

Prashant's scalability question (how do Parent/Teacher fit in later)
surfaced a real gap: `RegisterIdentity` always hardcoded the "Student"
role regardless of what the caller asked for — `ActorType` was already
caller-supplied, but the actual role never was.

- [✅] `domains/identity/src/exceptions/identity_exceptions.py` —
      `RoleNotEligibleForSelfRegistrationError`, raised when a
      self-registering caller requests a role outside the safe subset
- [✅] `apps/identity/use_cases/register_identity.py` —
      `SELF_SERVE_ROLES = frozenset({"Student", "Parent", "Teacher"})`
      (Admin deliberately excluded — self-registration choosing its own
      privilege level would defeat the whole point of the Admin-approval
      model). `RegisterIdentityRequest.requested_role: str = "Student"` —
      defaults preserve every existing call site's old behavior
      unchanged, nothing breaks by omitting it
- [✅] `apps/api/schemas/identity.py` — `SelfServeRole` enum (Student/
      Parent/Teacher only) on `RegisterIdentityRequestSchema`, giving an
      automatic 422 for "Admin" or anything else at the HTTP boundary,
      before the use case's own check (defense-in-depth, not redundant —
      the use case is reachable from things that aren't this API too)
- [✅] `apps/api/errors.py` — `RoleNotEligibleForSelfRegistrationError`
      mapped to 422
- [✅] Tests — domain-level (`test_register_identity.py`: defaults to
      Student, accepts Student/Parent/Teacher, rejects Admin, rejects an
      unrecognized role) and HTTP-level (`test_register_endpoint.py`:
      same coverage, plus confirms omitting the field still works)

**Known gap, tracked not hidden:** `IdentityResponseSchema` still doesn't
expose role at all — an Admin reviewing the pending queue (Batch-25) has
no way yet to see what role someone claimed at signup, which is exactly
the information that review is supposed to be based on. Batch-25's
listing needs to surface role, not just identity/email/status.

---

## Batch-24 — Admin bootstrap + authorization

**Goal:** an Admin identity can now exist (seeded, never registered) and
five endpoints that used to be reachable by anyone are now Admin-only.

- [✅] `scripts/seed_admin.py` — new. Creates exactly one Active Admin
      identity, straight through the domain layer (`Identity.create()` +
      `.activate()`), never through HTTP — there is no request body
      anywhere that can produce an "Admin" role
      (`RegisterIdentity.SELF_SERVE_ROLES`, Batch-23b, excludes it).
      Idempotent (`find_by_email()` guard first). Reads
      `SEED_ADMIN_EMAIL`/`SEED_ADMIN_PASSWORD` straight from
      `os.environ`, deliberately not from `ApplicationSettings` — adding
      required settings fields for a one-off bootstrap script would
      repeat the Batch-23 breaking-change pain for every other script
      and test.
- [✅] `apps/api/dependencies.py` — `require_admin`, layered on top of
      `get_current_identity` (Batch-23): resolves the caller, then
      checks `"Admin" in {role.name for role in identity.roles}`. 403,
      not 401 — the caller has already proven who they are by this
      point (a valid token resolving to a real identity); the problem is
      "not allowed," not "who are you," so collapsing it back into 401
      would be actively misleading (unlike `get_current_identity`'s own
      deliberate 401-for-everything, which protects against
      enumeration).
- [✅] `apps/api/routers/identity.py` — `dependencies=[Depends(require_admin)]`
      added to `activate`, `deactivate`, `lock`, `unlock`, and
      `GET /{identity_id}`. The last one closes the exact gap flagged in
      Batch-21: before this, any caller who knew or guessed a valid
      identity id could fetch that identity's details. `register`,
      `authenticate`, `GET /me` stay open (self-service, must work
      before/without an Admin existing). `change-password` stays open
      too, for now — it already requires knowing the current password,
      which is its own form of proof; tightening it to "self-or-admin"
      is a real future improvement, not silently done here.
- [✅] `apps/api/tests/conftest.py` — new `admin_token` fixture: creates
      an Active Admin identity directly (same pattern as
      `seed_admin.py`), then logs in through the real
      `POST /identities/authenticate` endpoint for a real bearer token —
      so the fixture doubles as a check that the seeded identity can
      actually log in, not just that it exists.
- [✅] Every test that called `/activate` (or another now-protected
      endpoint) without auth updated to pass `admin_token`:
      `test_activate_endpoint.py`, `test_deactivate_endpoint.py`,
      `test_lock_unlock_endpoints.py`,
      `test_get_identity_details_endpoint.py`,
      `test_authenticate_endpoint.py`'s `_register_and_activate`,
      `test_me_endpoint.py`'s `_register_activate_and_login`,
      `test_change_password_endpoint.py`'s success test.
- [✅] New coverage per protected endpoint: missing token → 401, and
      (for activate and GET details) a non-admin caller's own valid
      token → 403 — proving `require_admin` actually discriminates, not
      just that `get_current_identity` runs first.

**Known gap, tracked not hidden:** `change-password` is not yet
self-or-admin gated — anyone who knows the current password can change
it regardless of whose identity it is. Acceptable for now (current
password is itself a real credential check), but not the same guarantee
`require_admin` gives the other five endpoints.

---

## Batch-25 — List pending identities

**Goal:** an Admin can finally *see* the approval queue — every identity
sitting in PENDING_VERIFICATION, role included, so there's something
real to approve or reject.

- [✅] `domains/identity/src/repositories/identity_repository.py` —
      `find_by_status(status: IdentityStatus) -> list[Identity]` added
      to the port. Named around the general concept ("identities in a
      status"), not `find_pending()`, since the shape is reusable (e.g.
      a future "list locked identities" view) — but still only added now
      because a real use case needs it today, not speculatively. Port's
      previous "only three ops exist" framing retired; it's four now,
      each still driven by an actual use case.
- [✅] `infrastructure/persistence/sqlalchemy_identity_repository.py` —
      real implementation, `ORDER BY created_at ASC` (oldest-waiting
      first). `domains/identity/tests/repositories/in_memory_identity_repository.py`
      got the matching fake (Protocol satisfaction requires it now).
- [✅] `apps/identity/use_cases/list_pending_identities.py` — new
      `ListPendingIdentities`, no request object at all (unlike every
      other use case here — "give me everyone PENDING_VERIFICATION"
      needs no caller input, the status filter is the use case's own
      fixed concern). Same query-use-case shape as `GetIdentityDetails`:
      no domain service, no `save()`, no events.
- [✅] `apps/api/schemas/identity.py` — new
      `PendingIdentityResponseSchema`, deliberately separate from
      `IdentityResponseSchema` rather than that schema plus a field:
      `IdentityResponseSchema` stays role-less everywhere else on
      purpose (Batch-23b's own "known gap" note), but role visibility is
      the entire point of this endpoint. `roles: list[str]`, matching
      `Identity.roles: frozenset[Role]`'s real (multi-role-capable)
      shape, even though self-registration only ever assigns one today.
- [✅] `apps/api/routers/identity.py` — `GET /identities/pending`,
      Admin-only (`require_admin`, same as Batch-24's five), registered
      before `GET /{identity_id}` (same static-before-dynamic ordering
      as `GET /me`).
- [✅] Tests: use-case level (`apps/identity/tests/test_list_pending_identities.py`
      — only-pending filtering, empty case, role survives the round
      trip) and HTTP level (`apps/api/tests/test_list_pending_endpoint.py`
      — pending-vs-active filtering, `roles` present in the response,
      401 with no token, 403 for a non-admin caller) plus repository
      contract/integration coverage for `find_by_status` (ordering,
      filtering, empty result) in both
      `domains/identity/tests/repositories/test_identity_repository_contract.py`
      and `tests/infrastructure/persistence/test_sqlalchemy_identity_repository.py`.

**Known gap, tracked not hidden:** this is a list, not yet a *queue*
workflow — no pagination, and no way for an Admin to act on an entry
from this response (approving still means a separate `POST .../activate`
call with the id copied over). Fine for now: the GUI, once it exists,
is exactly what turns "here's a list" into "click to approve."

---

## Batch-26 — SvelteKit project scaffold

**Goal:** get a working SvelteKit + TypeScript project running locally
at `apps/web/`, with nothing built yet beyond the default welcome page —
learn the tooling before building any real screen, same one-concept-
at-a-time approach every backend batch has followed.

- [✅] `apps/web/` created via `npx sv create apps/web` — template
      **minimal**, type checking **TypeScript**, add-ons **prettier**,
      **eslint**, **vitest** (unit + component testing). Deliberately
      skipped: `playwright` (nothing to e2e-test yet), `tailwindcss` (a
      styling decision, not a scaffolding one), `sveltekit-adapter` (the
      project's standing local-only/no-hosting rule makes the default
      dev adapter sufficient), `drizzle`/`better-auth` (both would open
      a second, competing data-access/auth path against the database or
      session model — the GUI's only backend contact must be the FastAPI
      HTTP API, never the database directly, and auth already lives in
      `JwtTokenService`), `mdsvex`/`paraglide`/`storybook`/`ai-tools`/
      `experimental` (not applicable to this project).
- [✅] `npm install` + `npm run dev` confirmed working — welcome page
      rendered at `http://localhost:5173/`.
- [✅] `.gitignore` — new Node/SvelteKit section: `node_modules/`,
      `.svelte-kit/` (generated build cache, same role as `__pycache__/`),
      `.env.local`/`.env.*.local` (Vite's per-machine env override
      convention), `npm-debug.log*`.

No application code yet — `src/routes/+page.svelte` is still the
generated default. That's the point of this batch: prove the toolchain
before spending any of it on a real screen.

---

## Batch-27 — Login page + /me checkpoint (first real GUI screen)

**Goal:** the first real, end-to-end round trip through the browser —
log in via the SvelteKit GUI, land on a page that proves the returned
token actually works against the real API.

- [✅] `infrastructure/config/settings.py` — new `CorsSettings`
      (`allowed_origins`, defaulted to `http://localhost:5173`, comma-
      separated + parsed via `allowed_origins_list`, same
      str-field-plus-derived-property pattern as
      `PersistenceSettings.database_url`). Added to `ApplicationSettings`
      as `cors`, with a default instance — non-breaking, unlike
      `AuthSettings.secret_key`, since a missing/default CORS origin
      isn't a security hole the way a missing signing secret would be.
      `.env.example` updated with the optional `CORS__ALLOWED_ORIGINS`.
- [✅] `apps/api/main.py` — `CORSMiddleware` registered from that
      setting. Without this, apps/web's browser-based requests never
      reach a route handler at all — the browser's same-origin policy
      blocks them first, before any application code runs.
      `allow_credentials` left at its default `False` on purpose: the
      GUI authenticates via a bearer token it attaches itself
      (`Authorization` header, Batch-23), never a cookie the browser
      would send automatically.
- [✅] `apps/web/.env.example` — new `PUBLIC_API_BASE_URL`. The `PUBLIC_`
      prefix is required for SvelteKit to expose a var to browser-side
      code at all (`$env/static/public`); anything without it stays
      server-only.
- [✅] `apps/web/src/lib/api/client.ts` — `apiFetch()`, the one shared
      place every future screen makes an HTTP call from, and `ApiError`
      (carries the HTTP status, not just a message, so callers can
      branch on it — used by `/me`'s 401 handling below).
- [✅] `apps/web/src/lib/auth/session.svelte.ts` — the reactive bearer-
      token store (`getToken`/`setToken`/`clearToken`/`isLoggedIn`),
      backed by `localStorage` so a page reload doesn't silently log
      someone out. A `.svelte.ts` file (not plain `.ts`) because it uses
      Svelte 5's `$state` rune — those only compile inside
      `.svelte`/`.svelte.js`/`.svelte.ts` files.
- [✅] `apps/web/src/routes/login/+page.svelte` — calls
      `POST /identities/authenticate`, stores the token, navigates to
      `/me`.
- [✅] `apps/web/src/routes/me/+page.svelte` — calls
      `GET /identities/me` with the stored token; this is the page that
      actually proves the round trip works, not the login page itself.
      A 401 here (expired/forged/stale token — `get_current_identity`'s
      three collapsed failure modes, Batch-23) clears the token and
      bounces back to `/login` instead of showing a dead page.
- [✅] `apps/web/src/routes/+page.svelte` — one added link to `/login`.
- [✅] Tests: `tests/infrastructure/config/test_settings.py` and
      `apps/api/tests/test_cors.py` (settings parsing + a real CORS
      preflight-request check) on the backend;
      `apps/web/src/lib/api/client.spec.ts` (mocked-`fetch`, plain Node)
      and `apps/web/src/lib/auth/session.svelte.test.ts` (real
      `localStorage`, hence the `.svelte.test.ts` naming that routes it
      to vite.config.ts's Playwright-backed vitest project) on the
      frontend.
- [✅] `scripts/run_uvicorn_and_web.py` — new dev-only launcher, starts
      both `uvicorn` and `npm run dev` together with prefixed,
      concurrently-streamed output, Ctrl+C stops both. Deliberately
      **not** added to `scripts/verify.py`'s "all" suite — every
      `VERIFICATIONS` entry is a one-shot check that runs and returns; a
      dev server never exits on its own, so it would hang the suite
      forever on that step (same reasoning `verify_identity_vertical.py`
      already documents for why *it* stays out of that suite too).

Verified end to end by Prashant: browser login → `/me` showing the real
Admin identity's email and `ACTIVE` status; `uv run pytest` (450 passed)
and `npm run test` (11 passed, including the Playwright-backed
`session.svelte.test.ts`) both green; full `uv run python -m
scripts.verify` suite green.

---

## Batch-28 — Admin pending-approval screen

**Goal:** the screen Batch-24 (`require_admin`) and Batch-25
(`GET /identities/pending`, with roles) were built specifically to
support — an Admin sees who's waiting for approval and activates them
from the GUI, no id-copying required.

- [✅] `apps/web/src/lib/api/authed-client.ts` — new `authedFetch()`,
      layered on top of Batch-27's `apiFetch`. Attaches the stored
      bearer token and centrally handles a 401 (clear token, redirect to
      `/login`) — extracted now because this is the *second* page that
      needs that exact logic (Batch-27's `/me` had it inline first);
      `/me` refactored to use it too, so there's exactly one place it
      lives. A 403 is deliberately **not** handled centrally — "logged
      in but not allowed" means different things on different pages, so
      that decision stays with the caller.
- [✅] `apps/web/src/routes/pending/+page.svelte` — new. Lists pending
      identities in a table (email, actor type, requested role,
      registered date) with a per-row **Activate** button
      (`POST /identities/{id}/activate`). No client-side "am I an
      Admin" check before rendering — `require_admin` is the only real
      enforcement, so the page just reacts to whatever the server
      returns: data (200), an in-page "Admin access required" message
      (403), or a redirect to `/login` (401, via `authedFetch`).
- [✅] `apps/web/src/routes/me/+page.svelte` — added a link to
      `/pending`.
- [✅] Tests: `apps/web/src/lib/api/authed-client.spec.ts` — token
      attachment, the no-token short-circuit, 401 handling, and (the
      important negative case) confirms a 403 is passed through
      untouched rather than silently handled the same way a 401 is.
- [✅] Picked up a real `eslint-plugin-svelte` rule along the way:
      `svelte/no-navigation-without-resolve`, which requires every
      internal `goto()`/`<a href>` to go through SvelteKit's `resolve()`
      (`$app/paths`) rather than a raw string — type-checks the route
      exists and correctly prefixes any base path. Fixed across
      `authed-client.ts`, `+page.svelte`, `login/+page.svelte`, and
      `me/+page.svelte`.

**Known gap, tracked not hidden:** no component-level render tests for
either `.svelte` page this batch — only the pure-logic `authedFetch` is
tested. A heavier lift (mocking `authedFetch` inside a rendered
component, asserting DOM output) not judged worth the time yet at two
screens; revisit once there are enough screens that a visual regression
would be easy to miss by eye.

Verified end to end by Prashant: `npm run lint`, `uv run pytest` (450
passed), and `npm run test` (15 passed) all green.

---

## Batch-29 — Postgres in Docker Compose

**Goal:** first step of the Dockerization direction flagged at Batch-28's
close — replace the manual, no-volume `docker run` with a
`docker-compose.yml` that actually persists data across restarts.
Scope deliberately limited to Postgres alone; the API and web app join
Compose in later batches.

- [✅] `docker-compose.yml` (new, repo root) — one `postgres:16` service,
      a named volume (`postgres_data:/var/lib/postgresql/data` — the
      actual fix; everything else in the file is convenience on top of
      it), and a `pg_isready` healthcheck (nothing depends on it yet,
      but it's what a future `api` service's
      `depends_on: postgres: condition: service_healthy` will need).
      Credentials come from `${PERSISTENCE__*}` — Compose auto-reads the
      repo-root `.env` for variable substitution, so nothing is
      duplicated between `.env` and this file; same "config belongs only
      in `.env`" rule the Python side already follows.
- [✅] `.env.example` — comment added noting these values now have two
      consumers (`ApplicationSettings` and Compose's Postgres image),
      not one.

**Root cause confirmed, not just guessed:** Prashant's actual command
in use was `docker run -d -p 5432:5432 -e POSTGRES_PASSWORD=postgres
-e POSTGRES_DB=astrolearn postgres` — no `-v` at all, so every container
recreation started from empty storage. That's the exact mechanism behind
the `relation "identities" does not exist` incident several sessions
back.

Verified end to end by Prashant: `docker compose up -d` (image pulled,
network + volume + container created), `alembic upgrade head` +
`seed_admin.py` against the new container, `pytest` (450 passed). Then
the actual persistence proof — `docker compose restart postgres`
followed by `pytest` again (450 passed, no reseed needed) — and
`docker ps` confirming the healthcheck reports `(healthy)`.

---

## Batch-30 — FastAPI backend in Docker Compose

**Goal:** second step of the Dockerization direction — the API now runs
as a `docker compose` service, not just Postgres.

- [✅] `.dockerignore` (new, repo root) — keeps `.venv/`, `apps/web/`,
      caches, and `.git/` out of the build context. `README.md`
      deliberately kept in (not excluded via a blanket `*.md`) since
      `pyproject.toml`'s `readme = "README.md"` field means `uv sync`
      needs it present.
- [✅] `Dockerfile.api` (new, repo root) — `python:3.14-slim`, `uv`
      copied in from Astral's own distributable image rather than `pip
      install uv`, dependencies (`uv sync --frozen --no-dev`) installed
      before source code for layer-cache efficiency, dev-only deps
      (pytest/mypy/ruff) excluded from the runtime image. Named
      `Dockerfile.api`, not a bare `Dockerfile`, since `apps/web` gets
      its own Dockerfile in a later batch — avoids a rename later.
- [✅] `docker-compose.yml` — new `api` service: builds from
      `Dockerfile.api`, `env_file: .env` (loads the full settings surface
      — `AUTH__*`, `CORS__*`, everything), with one explicit override:
      `PERSISTENCE__HOST: postgres`. `depends_on: postgres:
      condition: service_healthy` — waits for the real healthcheck
      (Batch-29), not just "the container process is running."
- [✅] `.env.example` — documents the `PERSISTENCE__HOST` override
      explicitly, warning against "fixing" it to `postgres` in a real
      `.env` (that would break local, non-Docker `uv run uvicorn` runs
      instead — `localhost` is correct there).

**Known gap, tracked not hidden:** no live-reload inside the container —
editing code requires `docker compose build api` + `docker compose up -d
api` to see the change, unlike the local `uv run uvicorn --reload`
workflow. A real, natural next improvement (bind-mount source over the
image), deliberately deferred so this batch stayed scoped to "the API
runs in Docker Compose at all," not "the API is a great Docker *dev*
experience." Also still true: migrations are a manual step
(`uv run alembic upgrade head`), not auto-run on container start —
unchanged from every prior batch, on purpose.

Verified end to end by Prashant: `docker compose up -d --build`, then
`curl http://localhost:8000/health` against the *containerized* API
returning `{"status":"ok"}`.

---

## Batch-31 — SvelteKit web app in Docker Compose

**Goal:** third and final step of the Dockerization direction — the web
app now runs as a `docker compose` service too. `docker compose up -d
--build` alone starts the entire stack: Postgres, API, web.

- [✅] `apps/web/vite.config.ts` — swapped the scaffold's default
      `adapter-auto` for `@sveltejs/adapter-node`. adapter-auto only
      knows how to target specific hosting platforms (Vercel, Netlify,
      Cloudflare) by detecting their env vars at build time — inside a
      generic Docker container it has nothing to detect and fails the
      build outright. adapter-node instead produces a small standalone
      Node server (`node build`), which is exactly what a container
      needs.
- [✅] `Dockerfile.web` (new, repo root) — two-stage build. Stage 1
      (`node:22-slim`) runs `npm ci` + `npm run build` with the full
      toolchain; stage 2 copies only the built `build/` output. This
      project has no runtime `dependencies` in `package.json` (Vite
      bundles everything), so the final image needs no `npm install` at
      all — just `node` and the output directory. Named `Dockerfile.web`
      to match `Dockerfile.api`'s precedent.
- [✅] `docker-compose.yml` — new `web` service, port `3000:3000`
      (adapter-node's default — deliberately different from Vite dev's
      `5173`; both stay valid, one per run mode). `depends_on: api`
      (no `service_healthy` — the browser calls the API directly at
      runtime, not this container at startup, so there's no
      startup-order race to guard against here the way there was for
      `api → postgres`).
- [✅] `.dockerignore` — the old blanket `apps/web/` exclusion (fine when
      only Postgres/API were containerized) removed; `.env`/`.env.*`
      anchored to the repo root (`/.env`) instead of matching anywhere,
      so `apps/web/.env` stays includable — `Dockerfile.web` needs it
      present at build time, since `PUBLIC_API_BASE_URL` gets baked into
      the client JS bundle by `vite build`, not read when the container
      starts. Safe to include: `PUBLIC_`-prefixed vars are meant to ship
      to the browser, unlike the root `.env`'s secrets, which still never
      enter any image.
- [✅] `CORS__ALLOWED_ORIGINS` (`.env`, `.env.example`) — widened to
      `http://localhost:5173,http://localhost:3000`. The web app now
      runs at two different origins depending on launch mode (`npm run
      dev` vs. the `web` Compose service), and the API needs to accept
      browser requests from either.

**Design note carried over from Batch-30, worth restating:**
`PUBLIC_API_BASE_URL=http://localhost:8000` did *not* need to change to
a Docker service name the way `PERSISTENCE__HOST` did. That override
existed because Postgres and the API talk to each other *container to
container*, inside the Docker network. This value is different — it's
read by JavaScript running in the user's own browser, which hits the
api container's *published* port from outside Docker entirely, exactly
as it would without Docker at all. Same "does this call cross the
Docker network, or not" question, opposite answer.

**Known gap, tracked not hidden:** same shape as Batch-30's — no
live-reload inside the container; editing code requires `docker compose
build web` + `docker compose up -d web`. `scripts/run_uvicorn_and_web.py`
(Batch-27) remains the fast local edit loop for both api and web; this
Dockerfile's job was proving the built app runs in Compose at all, not
building a pleasant Docker dev experience.

Verified end to end by Prashant: `docker compose up -d --build`, then
confirmed in a browser at `http://localhost:3000` — full login flow
against the containerized API, no CORS errors. Also spot-checked the
:3000 vs :8000 distinction directly: `curl localhost:8000/health` →
`{"status":"ok"}` (JSON API), `curl localhost:3000/health` → SvelteKit's
own rendered 404 *page* (HTML) — expected, since `/health` isn't a page
route in `apps/web/src/routes/`, and this server renders pages for every
path, not JSON for unmatched ones.

---

## Batch-32 — Docker live-reload dev overlay

**Goal:** fix the rebuild-per-edit cost from Batch-30/31's deliberately
simple Dockerfiles — Prashant flagged that rebuilding an image for every
code change burns real time and CPU unnecessarily for a project this
size. `docker compose up -d --build` (the default invocation established
since Batch-29) should support editing code without a rebuild.

- [✅] `docker-compose.override.yml` (new, repo root) — Compose
      auto-merges this into `docker-compose.yml` whenever it's present,
      no `-f` flag needed, so it's active by default. For `api`: bind-
      mounts `apps/api`, `apps/identity`, `domains`, `infrastructure`
      over the image's baked-in copies, and replaces the CMD with a
      `--reload` variant scoped via `--reload-dir` to just those
      directories (so uvicorn's watcher never touches `.venv/`). For
      `web`: targets `Dockerfile.web`'s `build` stage instead of the
      minimal final stage (the build stage already has the full Vite/
      Svelte toolchain `npm run dev` needs), bind-mounts `apps/web`,
      protects the container's own `node_modules/` from being shadowed
      by the host's via an anonymous volume, and runs `npm run dev
      --host 0.0.0.0` instead of the built app — which moves the web
      app back to port `:5173` (Vite's dev default) while this overlay
      is active, distinct from `:3000` for the plain built image.
- [✅] `docker-compose.yml` — usage comment updated to explain the
      auto-merge and how to opt out (`docker compose -f
      docker-compose.yml up -d --build` for the plain, immutable build
      Batch-30/31 verified).
- [✅] `Dockerfile.api` / `Dockerfile.web` — "known simplification"
      comments updated: still true for the base file alone, resolved by
      the override when it's in play.

**Design note:** nothing about the images built by `Dockerfile.api` /
`Dockerfile.web` changed — the override only changes what a *running
container* sees (bind-mounted host files instead of the COPY'd
snapshot) and how it's started (reload-enabled command). A rebuild is
only needed when an actual dependency changes
(pyproject.toml/uv.lock, package.json/package-lock.json), never for an
ordinary source edit.

Verified end to end by Prashant: `docker compose up -d --build`, then
`docker compose logs -f api` while editing `apps/api/main.py` — showed
WatchFiles detecting the change and uvicorn restarting automatically,
no rebuild. Same for `web`: `docker compose logs -f web` while editing
`apps/web/src/routes/+page.svelte` — showed Vite's HMR update firing
directly, no restart even needed.

---

## Roadmap Checkpoint — Closing out Identity Domain before Knowledge Domain

Prashant noticed `/register` didn't exist in the GUI despite the backend
endpoint being complete and tested since Batch-16, and asked to review
*all* pending Identity Domain work (backend and frontend both) and close
it out before starting the Knowledge Domain. Review found: backend is
functionally complete (all nine use cases have endpoints, correctly
gated self-service vs. admin-only); the real gaps were three missing GUI
screens (register, change-password, an admin reject action — the last
turned out to need no new backend, since `Identity.deactivate()` already
works from any status) plus one genuinely bigger deferred feature, real
Role management (`RegisterIdentity`'s own comment already flags every
self-registration creates a fresh `Role` row instead of reusing a shared
one, and there's no admin-facing assign/revoke capability yet).

Scoped as: Batch-33 (register page), Batch-34 (change-password page),
Batch-35 (reject action), Batch-36+ (real Role management — bigger,
closer to a small second domain slice than a gap-fill). Batch-36+
deliberately stays out of this closing pass and remains tracked,
deliberate future work, same treatment live-reload got between
Batch-30/31 and Batch-32.

---

## Batch-33 — /register self-serve signup page (+ Batch-33b: expose own roles on GET /me)

**Goal:** the actual gap Prashant spotted — `POST /identities` (UC-001)
has been complete and tested since Batch-16; nobody had built the form.

- [✅] `apps/web/src/routes/register/+page.svelte` (new) — email,
      password, and a role `<select>` restricted to the same
      Student/Parent/Teacher set the backend enforces (Batch-23b). No
      `actor_type` field — the schema already defaults it to `USER`, the
      only sensible value for a human-filled form. Uses `apiFetch`, not
      `authedFetch` — no token exists yet at signup.
- [✅] On success, redirects to `/login?registered=1` rather than
      attempting an auto-login — a freshly-registered identity is always
      `PENDING_VERIFICATION` regardless of claimed role, so logging in
      immediately would just fail.
- [✅] `login/+page.svelte` — reads that flag (`$app/state`'s
      `page.url.searchParams`) and shows "an admin needs to approve your
      account" instead of letting the first real login attempt fail with
      an unexplained error. Register/log-in links added to both pages
      and the root welcome page.

**Batch-33b, found during Prashant's own verification pass:** logging in
as a Student surfaced that `/me` linked to the Admin-only `/pending`
page for *every* logged-in caller, not just Admins — harmless
(`require_admin` still returned 403 to non-admins) but bad UX, a link
that only ever dead-ends for most users. Root cause: `GET /me`'s
response (`IdentityResponseSchema`) never included `roles`, a deliberate
Batch-23b decision ("role isn't every caller's business") — so the
client had no way to know who it was even talking to.

- [✅] `IdentityResponseSchema` gains `roles: list[str]`. Kept consistent
      with the original Batch-23b reasoning by distinguishing *whose*
      roles are exposed, not whether roles are exposed at all:
      `IdentityResponseSchema` (via GET /me) only ever returns a
      caller's *own* roles, resolved from their own bearer token;
      `PendingIdentityResponseSchema` (via GET /pending) exposes
      *someone else's*, still gated by `require_admin`. Same field name,
      two different authorization stories, kept as two schemas so that
      distinction stays explicit rather than implied.
- [✅] `me/+page.svelte` — the "Pending approvals" link now only renders
      `{#if identity.roles.includes('Admin')}`.
- [✅] Tests updated: `test_me_endpoint.py` asserts a fresh
      self-registration's `/me` comes back `roles: ["Student"]`;
      `test_register_endpoint.py`'s Parent/Teacher test now checks the
      response body's `roles`, not just the status code (closing a
      "known gap" that test class's own docstring used to flag).

Verified end to end by Prashant: registered a new Student, saw the
"awaiting approval" message, admin-activated it, logged in as both the
new Student and the Admin — the Student no longer sees "Pending
approvals," the Admin still does.

---

## Batch-34 — change-password page

**Goal:** the second GUI gap from the Identity Domain review — GUI for
POST /identities/{id}/change-password (UC-004), complete and tested
since Batch-22 but never given a screen.

- [✅] `apps/web/src/routes/change-password/+page.svelte` (new) — on
      mount, calls `authedFetch('/identities/me')` purely to resolve the
      caller's own `identity_id` (the endpoint needs it in the URL path)
      and to gate the page behind login, same as every other protected
      screen.
- [✅] The actual submit deliberately uses plain `apiFetch`, not
      `authedFetch`. `change_password` is intentionally an open endpoint
      (see apps/api/routers/identity.py's own docstring) — a correct
      *current* password is its own proof — so a 401 from it means
      `CurrentPasswordIncorrectError`, never a dead session token.
      `authedFetch` treats *every* 401 as "the stored token is dead,"
      which would have silently logged the caller out and redirected to
      `/login` on a simple wrong-password typo, losing the error
      message entirely. Routing this one call around that shared
      helper keeps the 401 as an ordinary in-page `ApiError`.
- [✅] `me/+page.svelte` — added an unconditional "Change password" link
      (no role gating, unlike "Pending approvals" — every identity, any
      role, may change their own password).

Verified end to end by Prashant: successful change with a follow-up
login using the new password, and a wrong-current-password attempt
correctly shown inline instead of bouncing to `/login`.

---

## Batch-35 — reject action on the pending-approvals page

**Goal:** the third GUI gap from the Identity Domain review — an admin
needs a way to turn down a pending signup, not just approve it.

- [✅] `apps/web/src/routes/pending/+page.svelte` — added a "Reject"
      button next to "Activate." No new backend: reuses
      `POST /identities/{id}/deactivate`, since `Identity.deactivate()`
      already works from any status (no "must currently be X"
      precondition, unlike `activate()`), so calling it on a
      `PENDING_VERIFICATION` identity is a legitimate, already-tested
      transition, not a repurposing of an endpoint meant for something
      else. Guarded by a `confirm()` prompt.
- [✅] `activatingId` renamed to `busyId`, shared across both buttons — a
      row can only be doing one of Activate/Reject at a time.

**Real gap found during Prashant's own verification, not planning:**
after rejecting a pending signup, the identity (a) could never
re-register with the same email (`EmailUniquenessChecker` blocks on any
existing row, regardless of status), (b) saw the exact same generic
login error a still-pending person sees ("Only active identities can log
in" — `record_login()` doesn't distinguish status), and (c) had no
recovery path at all — a rejected identity drops off `/pending`
permanently, with no screen to reactivate or remove it. Discussed at
length rather than immediately coded; produced a full state-machine
review (see below) and three follow-up batches, deliberately kept
separate from Batch-35 itself since they're a materially different,
larger scope (new delete capability, a whole new admin screen) than "add
a button that calls an existing endpoint."

**State machine, finalized:** `PENDING_VERIFICATION` and `DEACTIVATED`
are the only states delete is ever allowed from — `ACTIVE`/`LOCKED` must
be deactivated first, no direct shortcut. This falls out naturally
rather than needing a special case: `LOCKED → DEACTIVATED` is already a
legal transition (`deactivate()` has no precondition), so every path to
deletion already passes through `DEACTIVATED`. `DEACTIVATED → ACTIVE`
(reactivate) already works today via the existing `activate()` method —
only `LOCKED` blocks it — so "admin un-rejects someone" needs zero new
backend, only a GUI entry point that isn't `/pending` (a rejected
identity isn't `PENDING_VERIFICATION` anymore, so it's invisible to
every screen that exists today).

Scoped as three follow-up batches:
- **Batch-36** — per-status login messages (`record_login()`'s one
  generic "Only active identities can log in" splits into
  pending-vs-deactivated-vs-locked specific text)
- **Batch-37** — `DeleteIdentity`: `delete()` on `IdentityRepository`
  (the port's own docstring already flagged this as deliberately
  unbuilt until a real use case needed it — that day arrived), the SQL
  adapter, a use case with the `PENDING_VERIFICATION`/`DEACTIVATED`-only
  guard, admin-only endpoint
- **Batch-38** — admin GUI to reach a rejected/deactivated identity and
  choose Reactivate or Delete

Verified end to end by Prashant: reject removed the entry from
`/pending`, confirm dialog worked as expected. The onward gaps were
raised by Prashant directly after testing, not missed by review — noted
here as the reason this batch's docs run longer than usual.

---

## Batch-36 — per-status login messages

**Goal:** first of three follow-up batches from Batch-35's state-machine
review — a caller hitting the "can't log in" wall should know *why*,
not just that they can't.

- [✅] `Identity.record_login()` — the single generic
      `InvalidIdentityStateError("Only active identities can log in.")`
      split into three branches: `PENDING_VERIFICATION` → "still
      awaiting admin approval," `LOCKED` → "locked, contact an admin to
      unlock," `DEACTIVATED` → "deactivated, contact an admin." A
      defensive fallback keeps the old generic message for any future
      status added without a matching branch. Same exception type, same
      409 at the HTTP boundary (`errors.py` maps by type, not message)
      — only the text changes, so the frontend needed zero changes; the
      login page already renders whatever message the API sends.
- [✅] `domains/identity/tests/aggregates/test_identity_state.py` — three
      new tests, one per status message.
- [✅] `apps/api/tests/test_authenticate_endpoint.py` — the pending-409
      integration test now also asserts the specific response text, not
      just the status code.

**Caught while updating tests, not by inspection:** two existing tests
in `test_identity_validation.py` (`test_record_login_pending_identity_raises`,
`test_record_login_deactivated_identity_raises`) asserted the *exact
old* generic message for both the pending and deactivated cases. Had
these been left alone while only adding new tests elsewhere, they'd
have kept passing as false confirmations of behavior that no longer
existed — a reminder that a message-text change needs a repo-wide check
for every place that pinned the old text, not just the one place the
change was made.

Verified end to end by Prashant: pending and rejected identities now see
distinct, specific messages on a failed login attempt.

---

## Batch-37 — DeleteIdentity capability

**Goal:** second of three follow-up batches from Batch-35's
state-machine review — a real `delete()`, closing the gap
`IdentityRepository`'s own docstring predicted ("added when a real use
case needs it, not speculatively"). Without it, a rejected identity
permanently occupies its email with no way for that person to try
again.

- [✅] `IdentityRepository.delete(identity_id)` — new port method, takes
      an id not an aggregate (deletion doesn't need the aggregate's
      state), idempotent (no-op if the row doesn't exist — same stance
      `deactivate()`/`unlock()` already take).
- [✅] `InMemoryIdentityRepository` and `SqlAlchemyIdentityRepository` —
      both implement it; the SQL adapter follows the same
      try/rollback/`translate_sqlalchemy_exception` pattern every other
      write path already uses.
- [✅] `DeleteIdentity` (new use case, no numbered UC — same honest
      naming precedent as `UnlockIdentity`) — the actual guard lives
      here, not on the repository or the aggregate: raises
      `InvalidIdentityStateError` unless status is
      `PENDING_VERIFICATION` or `DEACTIVATED`. No `*Result` dataclass,
      unlike every sibling use case — `execute()` returns `None`
      honestly, since there's no aggregate left to hand back once
      deletion succeeds.
- [✅] `DELETE /identities/{id}` (new endpoint) — admin-only, 204 on
      success, 404/409 via the existing app-wide error handler.
- [✅] Tests at every layer: repository contract tests (including "delete
      frees the email"), use-case tests (pending/deactivated succeed;
      active/locked raise and leave the row untouched), and a full API
      integration test walking the actual motivating scenario end to
      end — register, reject, delete, then successfully re-register with
      the same email.

**Real friction, surfaced by Prashant trying to actually use this from
the outside (not from more code review):** with no admin GUI yet
(that's Batch-38), verifying this meant hand-crafting curl commands —
and there's currently no way to *find* a rejected identity's id at all.
`GET /identities/pending` only ever returns `PENDING_VERIFICATION`
identities; once something is `DEACTIVATED`, it's invisible to every
endpoint except `GET /identities/{id}`, which needs the id you're
looking for in the first place. Interim workaround given directly:
query Postgres itself (`docker compose exec postgres psql ...`) to find
the id by email, since the API has no lookup-by-email or "list all"
capability today. This is exactly the discoverability problem Batch-38
needs to solve, now with a concrete example of why it matters rather
than an abstract "GUI would help."

**Open, unresolved as of this entry:** Prashant reported the Postgres
volume appearing wiped after a `docker compose up -d --build`. The
named `postgres_data` volume (Batch-29) is specifically designed to
survive rebuilds — only `docker compose down -v` or an explicit
`docker volume rm` should remove it. Not yet reproduced or explained;
flagged here rather than assumed-fine, to revisit if it recurs.

Verified end to end by Prashant via the manual psql-lookup + curl flow
described above.

---

## Batch-38a — design system + navbar/layout shell

**Goal:** Prashant's screenshots of the welcome/login/register pages
showed literal unstyled browser defaults (Times New Roman headings, no
color, no spacing) — this project had no stylesheet at all before this
batch. Asked for something "nicer and colorful" with a nav bar, role-
aware dashboards, and a future mindset. Scoped as three steps rather
than one giant batch, to keep each one independently reviewable:
38a (this one, the visual/navigation shell), 38b (backend capability the
admin screen needs), 38c (the admin screen itself).

- [✅] `apps/web/src/app.css` (new) — this project's first stylesheet.
      CSS custom properties (indigo/violet accent palette, spacing
      scale) plus a small set of reusable classes (`.btn`, `.field`,
      `.card`, `.table`, `.alert`, `.badge`) — deliberately hand-rolled,
      not a component library (Tailwind/Bootstrap), same "learn the
      pieces by hand" reasoning already applied to the hand-written API
      client instead of a generated one.
- [✅] `$lib/auth/current-identity.svelte.ts` (new) — a single shared
      store for "who's logged in, what are their roles," loaded once by
      the root layout rather than every page independently calling
      GET /me. Mirrors `session.svelte.ts`'s established pattern
      (function exports, not a raw exported `let`; a `.svelte.ts` file
      because it uses `$state`).
- [✅] `$lib/components/Nav.svelte` (new) — one shared nav bar: brand
      link home, role-aware links ("Pending approvals" only for callers
      whose own roles include "Admin," same rule `/me` applied since
      Batch-33b, now centralized), "Change password," and a real
      "Log out" button available from every page — previously only
      `/me` had one.
- [✅] `+layout.svelte` — imports the stylesheet, renders `Nav`, wraps
      page content in a consistent `.page` container, loads the current
      identity once on mount (client-only `onMount`, consistent with
      every other data fetch in this app so far — not a new pattern).
- [✅] `login`/`register`/root `+page.svelte` — restyled with the shared
      classes; root page dropped the leftover SvelteKit scaffold text
      and its now-redundant Log in/Register links (Nav has them). Login
      also now calls `refreshCurrentIdentity()` right after `setToken()`
      — without it, Nav wouldn't reflect a successful login until the
      next full page reload, since the layout only fetches once on its
      own mount, not on every client-side navigation.
- [✅] `me`/`change-password` — both simplified to read the shared
      identity store instead of each doing their own GET /me call;
      `me` lost its now-redundant nav-style links and logout button.
- [✅] `pending` — same logic, restyled (Reject is now visually a danger
      button, roles shown as badges).
- [✅] `current-identity.svelte.test.ts` (new) — covers the cheaply
      testable branch (no stored token); the token-present/fetch
      branches would need fetch-mocking this project hasn't introduced
      yet, noted as a reasonable future addition rather than skipped
      silently.

Verified by Prashant visually across all restyled pages.

**Feedback for Batch-38b**, given directly after review: (1) color-code
identity status (Active/Pending/Locked/Deactivated) instead of the
current neutral `.badge` styling — status should be visually
scannable, not just textual. (2) light astronomy-themed background
imagery on the welcome and login pages, to make the project's actual
subject visible before any real content exists. Both purely visual;
folded into Batch-38b ahead of the backend "list all identities" work,
which shifts to Batch-38c. Admin dashboard screen itself becomes
Batch-38d.

---

## Batch-38b — status color-coding + astronomy background imagery

**Goal:** direct visual feedback after Batch-38a's screenshots review —
color-code identity status, and replace the plain light background with
something that actually looks like an astronomy project.

- [✅] `$lib/status.ts` (new) — `statusBadgeClass()`, one shared mapping
      from an Identity's `status` string to a color-coded badge class
      (green Active, amber Pending, orange Locked, gray Deactivated).
      Used by `/me` today; the admin dashboard (Batch-38d) will lean on
      it more once it lists many identities across every status in one
      table at once.
- [✅] `app.css` — four `.badge-*` status classes.
- [✅] First pass: a pure-CSS starfield (`.hero`/`.hero--tall`/
      `.starfield`), applied only to welcome/login via a per-page
      wrapper. Prashant's follow-up feedback: (1) wanted a real
      astronomy illustration, not a CSS gradient, applied to *every*
      page including `/register` (which the wrapper approach never
      covered), and (2) wanted it full-page, not a small hero band.
- [✅] Reworked to match: the background moved from a per-page `.hero`
      wrapper to `body` itself (`background-image`,
      `background-attachment: fixed`, `background-size: contain` —
      settled on `contain` over the initial `cover` after Prashant
      reported the image being cropped; `contain` shows the whole image
      letterboxed against `background-color: #0d0b21`, which closely
      matches the image's own night-sky tone so the letterboxing blends
      rather than reading as empty space). `.hero`/`.hero--tall`/
      `.starfield` removed, replaced by a simpler `.center-viewport`
      utility (just vertical centering, no background of its own).
- [✅] `.card` — now translucent + blurred (`rgba(255,255,255,0.96)` +
      `backdrop-filter: blur(8px)`) rather than solid white, so text
      stays legible over a busy image instead of looking like a flat
      cutout pasted on top of it.
- [✅] `Nav.svelte` — solid white bar replaced with a translucent dark
      blurred bar + light text, to read as floating over the backdrop
      rather than as a disconnected strip across a space image.
- [✅] `register/+page.svelte` — gained the `.center-viewport` treatment
      it never had in the first pass, closing the exact gap Prashant
      flagged ("registration page has no background").

**Known limitation, not hidden:** the source image can't be copied into
the project by Claude directly (no binary file-write/shell access in
this session) — Prashant placed it at
`apps/web/static/images/hero-astronomy.png` himself. Flagged at the
time, alongside a concern about the image's own baked-in text/labels
competing with each page's heading on busier screens (the admin table,
forms) — worth revisiting if it feels cluttered once the admin
dashboard (Batch-38d) exists to judge against.

Verified by Prashant after the `cover` → `contain` fix.

---

## Batch-38b follow-ups — nav/GUI polish round

**Goal:** a batch of small, real usability issues Prashant found using
the redesigned GUI, addressed together rather than as separate batches
since none needed a design decision on its own.

- [✅] Nav link hover — changed from a faint brightening to a solid,
      obviously-"selected" light-blue background (`#8ecdf7`); Log out
      converted from `.btn.btn-secondary.btn-sm` to the same
      `.nav__link` class as every other nav item, so hover/visual
      treatment is identical across all of them, not just the `<a>`s.
- [✅] Role badges — new `$lib/role.ts` (`roleBadgeClass()`), same shape
      as `$lib/status.ts`; `.badge-role-student` (pink) /
      `.badge-role-admin` (blue) added to `app.css`. Applied on `/me`
      (moved up beside "Welcome, {email}" instead of its own row lower
      down) and on `/pending`'s roles column.
- [✅] Scroll-freeze bug — reported after login, on pages with real
      content to scroll (`/me`, `/pending`). Root cause: `backdrop-filter:
      blur()` on `.card` and `.nav`, combined initially with
      `background-attachment: fixed` on `body`, forced the browser to
      recompute the blur against a changing background on every scroll
      frame. Fixed in two steps: first removed `background-attachment:
      fixed`; when the freeze still showed up on admin's longer pages,
      traced it to `blur()` itself being expensive regardless of `fixed`
      — removed `backdrop-filter: blur()` from both `.nav` and `.card`
      entirely, replaced with a near-opaque solid background. Same look,
      no ongoing recompute cost.
- [✅] Nav bar layout — two separate reports: (1) an Admin's extra
      "Pending approvals" link wrapped "Log out" onto its own second row
      (`flex-wrap: wrap` → `nowrap` + horizontal scroll fallback,
      `.nav__inner` widened from the 720px content column to 1100px so
      it fits without scrolling on a normal desktop width); (2) the
      brand text "AstroLearn AI" wrapped onto two lines under the same
      squeeze (`white-space: nowrap` + `flex-shrink: 0` fixed it,
      telescope emoji moved in front of the wordmark for a more typical
      icon-then-name order).
- [✅] Nav bar position — "hidden when I scroll down" — `.nav` changed to
      `position: sticky; top: 0`, safe to do now that the blur cost
      above is gone (blur + pinned positioning together is what made the
      *earlier* freeze bug expensive; a solid background has no such
      cost). Background opacity later nudged down from 0.94 to 0.75 per
      Prashant's request, so the astronomy image reads through the bar a
      little rather than sitting under a near-solid strip.

No backend changes in this round — GUI-only.

---

## Batch-38c — backend "list all identities" endpoint

**Goal:** close the exact gap Batch-37's manual testing hit — `/pending`
only ever returns PENDING_VERIFICATION identities, so there was no way
through the app itself to find a DEACTIVATED (rejected) identity's id;
Prashant had to fall back to a direct `psql` query. This is the read
side the admin dashboard (Batch-38d) will list from.

- [✅] `IdentityRepository` port — new `find_all() -> list[Identity]`,
      alongside the existing `find_by_status()`. A separate method, not
      four `find_by_status()` calls glued together: cheaper, and a
      caller that genuinely wants one status keeps using the more
      specific method.
- [✅] `InMemoryIdentityRepository.find_all()` — dict values, sorted by
      `created_at` ascending, same ordering convention `find_by_status`
      already uses.
- [✅] `SqlAlchemyIdentityRepository.find_all()` — same query as
      `find_by_status`, minus the `WHERE status = ...` clause; same
      `ORDER BY created_at ASC`.
- [✅] `ListAllIdentities` use case (new,
      `apps/identity/use_cases/list_all_identities.py`) — no request
      object, no domain service, no `save()`, no events; same shape as
      `ListPendingIdentities`, wired via `build_list_all_identities()` in
      `composition.py`.
- [✅] `AdminIdentityResponseSchema` (new, in `schemas/identity.py`) —
      field-identical to `IdentityResponseSchema` and
      `PendingIdentityResponseSchema` today, kept as a third schema for
      the same reason those two are separate from each other: each
      represents a distinct authorization story (own roles vs. someone
      else's roles in the pending queue vs. someone else's roles across
      *every* status), even though the fields currently match.
- [✅] `GET /identities` (new, Admin-only via `require_admin`) — shares
      its path with `POST /identities` (registration); no route conflict
      since FastAPI dispatches on HTTP method before path pattern.
- [✅] Tests at every layer: repository contract (`TestFindAll` in both
      `test_identity_repository_contract.py` and
      `test_sqlalchemy_identity_repository.py`), use case
      (`test_list_all_identities.py`), and API integration
      (`test_list_all_identities_endpoint.py` — 200 across mixed
      statuses, roles/status included in the response, 401 with no
      token, 403 for a non-Admin caller).

**Not yet run:** `mcp__workspace__bash` has been unable to reach the
UNC-mounted project path for this entire session (`UNC paths are not
supported`), so `pytest` hasn't actually been executed against this
change from this side — Prashant needs to run it locally to confirm
before this batch is considered closed.

Verified by Prashant (Ruff/MyPy/Pytest/config/logging/persistence/
bootstrap all green) — closed and committed.

---

## Batch-38d — admin dashboard screen + welcome page polish

**Goal:** the screen Batch-38c's `GET /identities` was built for, plus a
round of GUI polish that landed alongside it.

- [✅] New `/admin` page — lists every identity via `GET /identities`;
      Reactivate (reuses `POST /activate`, legal since
      `Identity.activate()` already allows `DEACTIVATED -> ACTIVE`) and
      Delete on DEACTIVATED rows, Delete on PENDING_VERIFICATION rows,
      ACTIVE/LOCKED shown read-only for now (deactivate/lock/unlock GUI
      is real future work, not silently skipped).
- [✅] Nav gained an "Admin dashboard" link, visible to Admin roles.
- [✅] `.table-scroll` utility — the admin table's 6 columns were wide
      enough to spill action buttons outside the card's border; now
      scrolls horizontally within the card instead.
- [✅] `html { overflow-y: scroll }` + `.center-viewport .card` pinned to
      a fixed max-width — fixed two related sizing bugs: viewport width
      silently differing between pages with/without a scrollbar, and
      `.card` shrink-to-fitting a different width depending on which
      optional banner text happened to be showing (e.g. /login's
      post-registration notice).
- [✅] Welcome page — card is now draggable (pointer events + `transform`
      offset) and collapsible (accordion minimize/expand), so the
      astronomy illustration can actually be seen; fixed Re-center/
      toggle buttons not responding (pointerdown on the card was
      capturing the pointer before the button's own click could fire);
      more expressive copy — cursive gradient heading, emoji, offerings
      broken into a short centered list instead of one run-on sentence.

Verified by Prashant — closed and committed.

---

## Batch-39a — RoleRepository port + roles table + adapter

**Goal:** the piece `RegisterIdentity`'s own comment has flagged since
Batch-07/09 — every self-registration constructs a brand-new `Role`
object inline because there's no `RoleRepository` to look one up from.
First of four sub-batches for real Role management (39a repository, 39b
AssignRole/RevokeRole use cases + endpoints, 39c retrofit
RegisterIdentity to reuse shared roles, 39d admin GUI) — scoped this way
because the full feature is closer to a small second vertical than a
single gap-fill.

- [✅] `RoleRepository` port (new,
      `domains/identity/src/repositories/role_repository.py`) —
      `save`/`find_by_id`/`find_by_name`/`find_all`. `find_by_name` is
      the one this feature actually needs day to day (an Admin thinks in
      role names, not ids); `find_all` is for Batch-39d's catalog.
      Permissions deliberately not persisted yet — `Role.permissions`
      stays in-memory-only, since nothing assigns one yet.
- [✅] `InMemoryRoleRepository` (test fake) + `RoleModel`/`role_mapper.py`
      /`SqlAlchemyRoleRepository` (real adapter) — same three-place
      pattern `IdentityRepository` already established.
- [✅] `roles` table (Alembic `0002_create_roles_table.py`, chained after
      `0001`) — `id`, `name` (unique), `description`, `created_at`.
      Deliberately does *not* touch `identities.roles` (still an
      embedded JSON snapshot) — giving the Role catalog a real home is
      this sub-batch's whole scope; making `IdentityModel.roles`
      reference it relationally is a separate, bigger change nothing
      asks for yet.
- [✅] Tests: repository contract (in-memory) + SQLAlchemy integration
      (real Postgres, skipped if unreachable) — save/find_by_id/
      find_by_name/find_all, rename-updates-not-duplicates.

Verified by Prashant (`alembic upgrade head` + `pytest` both green) —
closed and committed.

---

## Batch-39b — AssignRole/RevokeRole use cases + endpoints

**Goal:** UC-006/UC-007, blocked since Batch-07/09 on a real
`RoleRepository`, unblocked by Batch-39a. `Identity.assign_role()`/
`revoke_role()` already existed on the aggregate with the right
invariants and already fired `RoleAssigned`/`RoleRevoked` — this batch
is the use cases and endpoints around them, not new aggregate logic.

- [✅] `RoleNotFoundError` (new domain exception) — a Role lookup miss by
      name, same reasoning as `IdentityNotFoundError` (a specific, known
      name, no enumeration risk). Mapped to 404 in `errors.py`, alongside
      newly-mapping `IdentityMustHaveAtLeastOneRoleError` -> 409 (was
      never mapped before — nothing reachable could raise it over HTTP
      until RevokeRole existed).
- [✅] `AssignRole`/`RevokeRole` use cases (new,
      `apps/identity/use_cases/{assign_role,revoke_role}.py`) — both
      resolve the Identity by id and the Role by *name* (an Admin thinks
      in names, not ids — same reasoning `RoleRepository.find_by_name`
      was built around), then delegate to the aggregate method that
      already existed. Wired via `build_assign_role()`/`build_revoke_role()`
      in `composition.py` — the first `build_*` functions here needing
      two repositories at once.
- [✅] `POST /identities/{id}/assign-role` and `POST /identities/{id}
      /revoke-role` — Admin-only via `require_admin`, same pattern as
      activate/deactivate/lock/unlock. Shared `RoleActionRequestSchema`
      (`{role_name: str}`) for both.
- [✅] Tests: use case (in-memory, both repositories faked) and API
      integration (real Postgres) — including a 403 for a non-Admin
      caller and a 409 for revoking an Identity's last role.

**Known limitation, carried over from Batch-39a's own docstring, not
new here:** `Role.__eq__` compares by `RoleId`. `RegisterIdentity` still
builds its own throwaway `Role` per self-registration, so a self-
registered identity's "Student" role and this catalog's "Student" row
are *different* ids sharing a name. Until Batch-39c retrofits
registration, assigning a catalog role a self-registered identity's own
ad-hoc role already matches *by name* adds a second, distinct role
rather than recognizing it as held; revoking a self-registered
identity's own role by catalog name is a silent no-op rather than an
actual revoke. Verified directly in this batch's own test suite (see
`test_returns_409_when_revoking_the_last_role`'s docstring) so it's
demonstrated, not just described. Resolves itself once Batch-39c ships.

Verified by Prashant (`pytest` green) — closed and committed.

---

## Batch-39c — retrofit RegisterIdentity to reuse shared roles

**Goal:** the placeholder `RegisterIdentity`'s own comment has carried
since Batch-07/09 — every self-registration built a fresh, throwaway
`Role` object inline instead of sharing one catalog row per name. Also
resolves Batch-39b's documented limitation (a self-registered identity's
role not matching the catalog by id).

- [✅] `RegisterIdentity` now takes a `role_repository: RoleRepository`
      and, after validating the requested role is self-serve-eligible,
      calls `find_by_name()` first — **find-or-create**, not
      find-or-fail: on a miss, it creates the row and saves it, rather
      than requiring an Admin to have pre-seeded the catalog. This keeps
      self-registration working standalone; the first person who
      registers as a Student is also the one who puts "Student" in the
      catalog.
- [✅] `build_register_identity()` wires a `SqlAlchemyRoleRepository`
      alongside the existing ports.
- [✅] Tests: two registrations with the same role now share one
      `RoleId` (and one catalog row) — the change's whole point, proven
      directly, not just described. Also updated `test_returns_409_when
      _revoking_the_last_role` in Batch-39b's endpoint test file: what
      was a documented 200-no-op limitation is now a genuine 409, since
      the ids actually match.

Verified by Prashant (`pytest` green) — closed and committed.

---

## Batch-39d — admin GUI for assign/revoke

**Goal:** the last piece of the Role-management arc — a real GUI on top
of Batch-39b's two endpoints, closing out Batch-39a–39d as a whole.

- [✅] `GET /roles` (new endpoint, Admin-only) — the one gap the GUI
      surfaced that the backend didn't have yet: nothing let an Admin
      *see* the catalog to pick from. `ListRoles` use case (new,
      thin pass-through to `RoleRepository.find_all()`, same shape as
      `ListAllIdentities`), `RoleResponseSchema` (new,
      `apps/api/schemas/role.py`), new `apps/api/routers/role.py`
      mounted in `main.py` — a separate router/prefix (`/roles`) from
      `identity.py`'s `/identities`, since the Role catalog is its own
      resource even though it lives in the same Identity domain. No
      "create role" endpoint — the catalog is still only populated as a
      side effect of self-registration's find-or-create (Batch-39c).
- [✅] `/admin`'s Roles column is no longer read-only: each held role
      gets a small × to revoke (`POST /revoke-role`); a per-row dropdown
      lists catalog roles the identity doesn't already hold, with an
      Assign button (`POST /assign-role`). A 409 from revoking an
      identity's last role surfaces as an in-page message, same pattern
      every other action on this page already uses.
- [✅] Tests: `ListRoles` use case (in-memory) + `GET /roles` API
      integration (200 with a role seeded by registration, 401, 403).

Verified by Prashant (`pytest` green) — closed and committed. **This
closes the full Batch-39a–39d Role-management arc.**

---

## Infrastructure fix — pytest was wiping the real dev database

**Reported by Prashant (2026-08-11):** running `uv run python -m
scripts.format; uv run python -m scripts.verify` appeared to delete the
seeded admin/student credentials.

**Confirmed, root cause:** `infrastructure/config/settings.py` hardcodes
`env_file=".env"`. `.env.test` existed in the repo since early on but
was never actually wired up anywhere — dead config, zero effect. That
means every Postgres-backed test (`apps/api/tests/conftest.py`,
`tests/infrastructure/persistence/test_sqlalchemy_*_repository.py`) has
always connected to the exact same database the real dev app uses
(`.env`'s `PERSISTENCE__DATABASE=astrolearn`) — not an isolated test
database, despite several of those test files' own docstrings assuming
otherwise (e.g. `test_sqlalchemy_identity_repository.py`: "the one test
file in the suite that isn't hermetic, deliberately"). Their teardown
does `db_session.query(IdentityModel/RoleModel/FactModel).delete()` —
correct behavior against disposable test data, but those rows *are*
`admin@example.com`, seeded students, and every real Fact once they
exist. `scripts.verify` runs `pytest` as one of its checks (see
`scripts/verify.py`'s `VERIFICATIONS` list) — so every `format`+`verify`
run, or any bare `pytest` invocation, wiped them. This bug has existed
since Batch-09/18 first added real-Postgres integration tests; it just
had nothing real to destroy until seeded accounts and GUI-added Facts
existed.

**Fix:**
- New root-level `conftest.py` — loads `.env.test` as real OS
  environment variables (via `python-dotenv`'s `dotenv_values`, already
  a transitive dependency of `pydantic-settings`) at collection time,
  before any test module's fixtures call `get_settings()`.
  Pydantic-settings' precedence is init kwargs > env vars > `env_file`,
  so this overrides `.env`'s value for any key present in `.env.test`,
  with zero changes to `settings.py` or any individual test file.
- `.env.test` now actually does something: sets
  `PERSISTENCE__DATABASE=astrolearn_test`. Every other setting
  (host/port/credentials/everything else) still comes from `.env` as
  before — only the database name differs.
- **One-time manual step, not automated by this fix:** the
  `astrolearn_test` database itself must exist before running the
  suite —
  `docker exec -it astrolearn-postgres psql -U postgres -c "CREATE DATABASE astrolearn_test;"`.
  Each test module's own `engine` fixture already builds its schema via
  `Base.metadata.create_all()` (Batch-18's deliberate choice), so an
  empty database is all that's needed — no Alembic migration against
  it.

Not yet verified by Prashant — pending a `pytest` run against the new
`astrolearn_test` database, plus confirming the real `admin@example.com`
account survives afterward.

---

## Current Task

➡ AI Intelligence Batch-02 closed. Knowledge Domain (Batch-01 through
  Batch-07) and AI Intelligence (Batch-01, Batch-02) are all done —
  see Milestone 5 and Milestone 8 below.

---

## Next Task

➡ Assessment Batch-01 — `Quiz`/`Flashcard` aggregates,
  `GenerateQuiz`/`GenerateFlashcard` use cases orchestrating Knowledge
  (Facts by topic) + AI Intelligence (`GenerateQuizQuestion`/
  `GenerateFlashcardFront`, Batch-02) — the collaboration Domain
  Interactions.md's Example 4 describes. Sequencing decision
  (2026-08-11): finish Vertical A (Fact/Topic) completely — Knowledge →
  AI Intelligence → Assessment → GUI — before starting Vertical B
  (Document/Chunk) at all. See Milestone 5's "Batch Plan" for the full
  three-domain sequence.

---

# Milestone 5 - Knowledge Domain

## Batch Plan — two parallel verticals (as of 2026-08-11)

The Knowledge Domain is two coexisting verticals (ADR-009 + ADR-010).

**Sequencing decision (2026-08-11, Prashant):** finish Vertical A
completely — bottom to top, meaning Knowledge *and* the Assessment and
AI Intelligence domains it depends on for real Quiz/Flashcard
generation (see `Domain Interactions.md` Example 4) — before starting
Vertical B's own Batch-01. Not interleaved. The plan below is expanded
accordingly: Vertical A now spans three domains/milestones, not just
Knowledge, since "Generate Quiz"/"Generate Flashcard" on a GUI button
is meaningless without Assessment (owns Quiz/Flashcard) and AI
Intelligence (owns the LLM call) actually existing.

**Vertical A — Fact/Topic (ADR-009): Quiz/Flashcard generation, full stack**

*Knowledge Domain (Milestone 5) — the Fact/Topic data itself*

| Batch | Scope | Status |
|-------|-------|--------|
| 01 | `Fact` aggregate, value objects, `FactRepository` port + in-memory fake, `AddFact`/`ListFacts` use cases | ✅ Done |
| 02 | Real persistence — `facts` table (Alembic migration), `SqlAlchemyFactRepository`, `apps/knowledge/composition.py` | ✅ Done |
| 03 | HTTP endpoints — `POST /facts` (Admin-only), `GET /facts` (any authenticated identity) | ✅ Done |
| 04 | Topic-aware querying — filter facts by topic, `GET /topics` (distinct topic list) | ✅ Done |
| 05 | Admin GUI — add-a-Fact form + full list, alongside the existing `/admin` identity screen | ✅ Done |
| 06 | Learner-facing GUI — read-only browse-by-topic screen | ✅ Done |
| 07 | Bulk Fact import — `POST /facts/bulk`, JSON upload from the Admin GUI | ✅ Done |

*AI Intelligence Domain (Milestone 8) — new domain, built from scratch here*

| Batch | Scope | Status |
|-------|-------|--------|
| 01 | Domain scaffold + LLM client — provider abstraction (Groq/Gemini, mirroring LightYear-AI's `llm_client.py` pattern, adapted as this domain's own port/adapter) | ✅ Done |
| 02 | "Generate question from a Fact" capability — the specific use case Assessment calls (phrase a Fact as a quiz question + distractors, or as a flashcard front) | ✅ Done |

*Assessment Domain (Milestone 7) — new domain, built from scratch here*

| Batch | Scope | Status |
|-------|-------|--------|
| 01 | `Quiz`/`Flashcard` aggregates, `GenerateQuiz`/`GenerateFlashcard` use cases — orchestrate Knowledge (Facts by topic) + AI Intelligence (generate question), same collaborator pattern as Question Generation elsewhere in these docs | ⬜ Planned |
| 02 | Real persistence for generated Quiz/Flashcard content | ⬜ Planned |
| 03 | HTTP endpoints — `POST /assessments/quiz`, `POST /assessments/flashcards` | ⬜ Planned |
| 04 | GUI — "Generate Quiz" / "Generate Flashcard" buttons + topic picker, learner-facing | ⬜ Planned |
| 05 | Cross-talk (ADR-011, points 1–2) — cache generated questions linked to their source Fact; no-LLM templated fallback when AI Intelligence is unavailable/quota-limited | ⬜ Planned |

**Vertical B — Document/Chunk (ADR-010) + Conversation (ADR-012): the AI chatbot phase**

Real design discussion happened 2026-08-14, grounded in a real NASA
`science.nasa.gov` HTML page (`LightYear-AI/data/raw/`) rather than a
hypothetical one — see ADR-012 (Conversation domain) and ADR-013
(extraction/chunking/async processing). Confirmed scope, more ambitious
than this table's original provisional shape: real file upload
(text/PDF/HTML, not pasted text), multi-turn conversation with stored
history, a labeled general-knowledge fallback on low-confidence
answers, and Celery/Redis background processing from the first batch
— not deferred as a later optimization. Batch numbers below are still
subject to refinement once Phase 0 (infra scaffolding) is actually
underway, but the scope itself is decided, not provisional:

| Batch | Scope | Status |
|-------|-------|--------|
| 00 | Infra scaffolding — Redis, MinIO, Qdrant in `docker-compose.yml`; `redis`/`minio`/`qdrant-client`/`celery`/`sentence-transformers`/`trafilatura`/`pypdf` added to `pyproject.toml`; a trivial adapter per service proving each connection works, same "prove the port before building on it" discipline AI Intelligence Batch-01 followed | ✅ Done 2026-08-24 (⚠️ `uv.lock` not yet regenerated — see session note below) |
| 01 | `Document`/`Chunk` aggregates + value objects/ports/in-memory fakes (Knowledge); `Document.status` lifecycle (pending/processing/ready/failed) | ✅ Done 2026-08-24 |
| 02 | Real persistence — `documents`/`chunks` tables, SQLAlchemy adapters, MinIO-backed raw file storage | ✅ Done 2026-08-24 |
| 03 | Upload endpoint (Admin-only, same access rule as `POST /facts`) — stores raw file in MinIO, creates `Document`, enqueues Celery task, returns `202 Accepted` | ✅ Done 2026-08-24 |
| 04 | Celery `ProcessDocument` task — extraction (`trafilatura` for HTML, `pypdf` for PDF, as-is for text) → chunking (~500 tokens, 50-100 overlap) → `Document.status` transitions | ✅ Done 2026-08-24 |
| 05 | AI Intelligence integration — local `sentence-transformers` embedding + Qdrant indexing over Chunks **and Facts** (ADR-011 point 4, `source_type` tagged), confidence guard (ADR-011 point 3) | ✅ Done 2026-08-25 |
| 06 | Conversation domain (ADR-012) — `Conversation`/`Message` aggregates + persistence | ✅ Done 2026-08-25 |
| 07 | AskQuestion orchestration use case + `POST /conversations/ask` (ADR-013 point 7) | ✅ Done 2026-08-25 |
| 08 | GUI — learner multi-turn chat interface (`/ask`), surfacing `answer_source` (Fact / Chunk / general knowledge) per message | ✅ Done 2026-08-25 (Admin document-upload GUI still not built — split out below) |
| 09 | Close button + real conversation memory (`/ask` live-testing feedback) | ✅ Done 2026-08-25 |
| 10 | GUI — Admin document-upload screen | ✅ Done 2026-08-26 |
| 10b | Admin document-delete action (Batch 10 live-testing feedback, not pre-planned) | ✅ Done 2026-08-26 |
| 11 | Resume conversation — `GET /conversations/{id}/messages` + `/ask` fetches history on mount, `conversationId` persisted in `localStorage` | ✅ Done 2026-08-26 |
| 12 | Promote-to-Fact workflow (ADR-011 point 5) — Admin reviews a good chat answer and promotes it into a permanent Fact (writes into Vertical A's `FactRepository`) | ✅ Done 2026-08-26 — the one batch that touches both verticals |

*(Numbering note: this table originally planned only through Batch 08,
labeling Promote-to-Fact as "08" too. Batches 09 onward were real
live-testing follow-ups, not pre-planned in this table — row numbers
above were corrected to match the actual batch numbers used in this
doc's own prose (search "Batch 09" / "Batch 10" / "Batch 11" below)
rather than left silently mismatched.)*

## ADR-009 + ADR-010 — Facts for Quiz/Flashcard, Documents/Chunks for open query

Before any code was written, the originally documented Knowledge scope
(`Domain Model.md`: Documents, Chunks, Knowledge Upload, Document
Processing) was discussed directly with Prashant. ADR-009 first
introduced a discrete **Fact** grouped under a flat **Topic** tag,
because it maps close to one-to-one onto what a flashcard/quiz question
actually is. ADR-009 initially (and incorrectly) described this as
*replacing* Documents/Chunks entirely — a follow-up discussion the same
day surfaced that open-ended learner querying ("anybody can query their
Astronomy question") is a real, near-term goal that a fixed Fact list
structurally cannot serve. ADR-010 adds Document/Chunk as a second,
coexisting vertical to cover that. Full rationale in
`docs/architecture/adr/ADR-009.md` (including its same-day Refinement
section) and `docs/architecture/adr/ADR-010.md`. `Domain Model.md`,
`Business Capability Map.md`, `Capability Ownership.md`, and
`Responsibility Matrix.md` were all updated to describe both verticals.

## Batch-07 (design) — Bulk Fact import via JSON upload

**Raised by Prashant (2026-08-12):** manually adding Facts one at a
time through the `/facts` form doesn't scale to actually populating a
knowledge base — a real content-loading path is needed.

**Design confirmed:**
- `POST /facts/bulk` (new endpoint, Admin-only — same access rule as
  `POST /facts`), body: a JSON array of `{content, topic}` objects.
- New `ImportFacts` use case, not a loop calling the existing single
  `AddFact` use case per entry — bulk-specific behavior (validation
  reporting, dedupe) belongs in its own use case, not bolted onto the
  one built for a single Fact.
- **Best-effort import:** invalid entries (empty/over-length content or
  topic) are skipped individually and reported with a reason; valid
  entries are still created. Chosen over all-or-nothing so one typo in
  a 50-Fact file doesn't block the other 49.
- **Exact-content dedupe, case-insensitive + trimmed (Prashant,
  2026-08-12):** an entry whose `content` — lowercased and stripped of
  leading/trailing whitespace before comparing — matches an
  already-existing Fact's content (same normalization applied), or
  another entry earlier in the same file, is skipped as a duplicate and
  reported. Not full fuzzy/semantic matching (see this batch's own
  "explicitly deferred" note below) — just enough normalization to
  catch copy-paste noise (a trailing space, a capitalized first letter)
  without treating two differently-worded Facts as duplicates.
  Implementation plan: call the existing `FactRepository.find_all()`
  once at the start (no new repository method needed), build an
  in-memory set of *normalized* existing content strings, and
  check/grow that set per entry — avoids a query per entry. The stored
  `Fact.content` itself stays exactly as submitted (normalization is
  only applied for the comparison, never written to the database).
- GUI: a "Bulk import" section on the Admin `/facts` page — pick a
  `.json` file, read via `file.text()` + `JSON.parse()` client-side,
  POST the parsed array directly (no multipart/file-upload handling
  needed on the backend, since it's just JSON). Result shown as a
  summary: created count, skipped entries with reasons.
- **Explicitly deferred, not part of this batch:** CSV/other formats
  (JSON only for now), fuzzy/near-duplicate detection (exact match
  only), undo/rollback of a completed import.

**Implementation (2026-08-12):**
- `domains/knowledge/src/exceptions`, value objects — unchanged; no new
  domain rule was needed, `ImportFacts` reuses `FactContent`/`Topic`'s
  existing validation per entry.
- `apps/knowledge/use_cases/import_facts.py` (new) —
  `FactImportEntry`/`SkippedFactEntry`/`ImportFactsRequest`/
  `ImportFactsResult`/`ImportFacts`. Calls `FactRepository.find_all()`
  once up front (no new repository method), builds an in-memory set of
  normalized (`.strip().lower()`) existing content strings, and grows
  that set as entries are accepted — catches duplicates against
  existing Facts *and* duplicates within the same uploaded file, in one
  pass, no per-entry query.
- `apps/knowledge/composition.py` — `build_import_facts(session)`.
- `apps/api/schemas/knowledge.py` — `ImportFactEntrySchema` (no
  `min_length=1`, unlike `AddFactRequestSchema` — an empty entry must
  reach `ImportFacts` to be skipped-and-reported, not bounce the whole
  request as a 422), `SkippedFactEntrySchema`, `ImportFactsResponseSchema`.
- `apps/api/routers/knowledge.py` — `POST /facts/bulk` (Admin-only,
  same access rule as `POST /facts`), body is a bare JSON array (not
  wrapped in an object) so the GUI can POST a parsed file's contents
  directly. Returns `200`, not `201` — this endpoint returns a summary
  report, not "the" created resource at this URI.
- `apps/web/src/routes/facts/+page.svelte` — new "Bulk import" section
  between the single-Fact form and the full list: a file input reads
  the selected `.json` file client-side (`file.text()` +
  `JSON.parse()`, with its own "not valid JSON" / "not an array" error
  messages before ever calling the API) and POSTs the parsed array
  directly. Result renders as a summary line (created/skipped counts)
  plus a table of skipped entries with their reason, using the same
  `.table`/`.table-scroll` classes as the main Fact list. The file
  input's value is reset after every attempt so re-selecting the same
  file re-fires `change`.
- Tests: `apps/knowledge/tests/test_import_facts.py` (use-case level,
  in-memory repository — creation, per-reason skipping, duplicate
  detection against existing Facts, duplicate detection within the same
  file, case-insensitive/trimmed matching, empty-file edge case);
  `apps/api/tests/test_facts_endpoints.py`'s new
  `TestBulkImportFactsEndpoint` (real-Postgres integration — success,
  mixed valid/invalid entries in one request, duplicate-of-existing,
  401, 403, empty array).

`data/facts-sample.json` (Prashant: moved into a new repo-root `data/`
folder, kept as the home for sample/seed content going forward — 25
real astronomy Facts across Solar System/planet/star/galaxy/etc.
topics, produced alongside the design discussion) is ready to use as
the first real import file via the new Bulk import section on `/facts`.

## Tracked Gaps — not covered by either vertical's current batch plan

Recorded explicitly, per Prashant's request for a full track record, not
left implicit:

- **Document/Chunk vertical's own Batch-01 design** — chunking
  strategy (size, overlap, boundary handling) and ingestion format
  (pasted text vs. real file upload vs. PDF/OCR) are real open
  questions, not yet discussed in detail. Needs its own
  architecture-before-code conversation, same as Fact/Topic got.
- **Real Knowledge Search over Facts** — Vertical A's Batch-04 only
  covers topic-filtered browsing, not keyword/full-text search over
  Fact content. No batch currently plans this.
- **Fact ↔ Chunk linking** — designed (ADR-011: shared vector index with
  `source_type` tagging, plus a promote-to-Fact workflow) but not yet
  built; lands in Vertical B's Batch-04 and Batch-07 respectively.
- **Search metadata** — depends on a real search feature existing
  first; same status as above.
- **Knowledge lifecycle beyond create** — no edit, delete, retire, or
  version-history capability for a Fact once added. Only "create" and
  "list" exist through Vertical A Batch-06.
- **Multi-topic tagging** — a Fact holds exactly one `Topic` today; no
  batch plans supporting more than one.

---

## Batch-01 — Fact aggregate + AddFact/ListFacts use cases

**Goal:** the smallest real vertical slice for a second bounded context —
same role RegisterIdentity played for Identity: prove the `domains/`/
`apps/` split (ADR-005) and a repository port work end to end for a
domain other than Identity, before building anything on top.

Design discussed with Prashant first (per his standing "architecture and
design before code" instruction): content shape is discrete, self-
contained Facts (not long-form Documents+Chunks, and not a hierarchical
Topic structure) — closest fit to what a flashcard/quiz question will
eventually be generated from one-to-one. First batch scope: create +
list only, no search yet (Knowledge Search is a named responsibility in
`docs/architecture/capabilities/Business Capability Map.md`, but nothing
uses it yet). Persistence deliberately deferred — in-memory fake first,
same order Identity followed with `InMemoryIdentityRepository` before
`SqlAlchemyIdentityRepository` existed.

- [✅] `domains/knowledge/` — mirrors `domains/identity/`'s exact shape:
      `src/{aggregates,value_objects,events,exceptions,repositories}`,
      `tests/` mirroring each.
- [✅] Value objects: `FactId` (UUID wrapper, same shape as `IdentityId`),
      `FactContent` (max 500 chars — flashcard/short-answer sized, not a
      full article), `Topic` (free-text flat tag, not a hierarchy or its
      own aggregate — same "don't model it until a use case needs it"
      stance `RoleName` took).
- [✅] `Fact` aggregate — id, content, topic, created_at. No state
      machine (a Fact simply exists once added), no revision history, no
      author/source field — none of those are asked for yet.
      `Fact.create()` records a `FactAdded` domain event; equality by id,
      not value, same convention every other aggregate/entity here
      follows.
- [✅] `FactRepository` port — `save`/`find_all` only, deliberately
      minimal (no `find_by_id`, no `find_by_topic` yet — nothing needs
      them). `InMemoryFactRepository` fake, contract-tested the same way
      `IdentityRepository`'s fake is.
- [✅] `apps/knowledge/` — `AddFact`/`ListFacts` use cases, same
      thin-orchestration shape every Identity use case follows (no
      business logic in the use case itself, all validation delegated to
      the value objects). **No `composition.py` yet** — a composition
      root's job is binding *real* adapters, and there's no real
      `FactRepository` adapter to bind until persistence exists (same
      sequencing `apps/identity/composition.py` followed, deferred twice
      early in that domain's history).
- [✅] Tests at every layer: value objects, aggregate, repository
      contract, use cases — all in-memory, no database, no HTTP.

**Deliberately not in this batch:** real Postgres persistence (a
`roles`-table-style migration + SQLAlchemy adapter), HTTP endpoints, and
any GUI — all explicitly deferred by Prashant's own scoping decision, to
be picked up in later batches once this design has proven itself.

**Closing note (2026-08-11, design-only, no code changed):** the
architecture/design conversation that followed Batch-01 clarified the
Knowledge Domain's full shape — Fact/Topic is one of two coexisting
verticals (ADR-010 adds Document/Chunk for open query), and the two
reinforce each other (ADR-011: shared vector index, cached questions,
no-LLM fallback, confidence guard, promote-to-Fact). Batch-01 itself is
unchanged and still correct as built; the new Batch-07 above (cache +
fallback) is where ADR-011 actually touches this vertical's code. See
`docs/architecture/domains/Domain Interactions.md` Examples 1, 4, 5 for
the full flow diagrams this conversation produced.

Verified by Prashant (`pytest`, 580 passed) — closed and committed.

---

## Batch-02 — Real persistence: `facts` table + `SqlAlchemyFactRepository`

**Goal:** replace Batch-01's `InMemoryFactRepository` with a real
Postgres-backed adapter, same playbook `roles` (Batch-39a) already
followed for a second, independent table.

- [✅] `infrastructure/persistence/models/fact_model.py` — `FactModel`
      ORM row (`id`, `content` `String(500)`, `topic` `String(100)`,
      `created_at`). No index on `topic` yet — deferred to Batch-04
      ("topic-aware querying"), the batch that actually needs to filter
      by it; adding the index now would be speculative schema design
      ahead of a real query.
- [✅] `infrastructure/persistence/fact_mapper.py` — `to_model`/
      `to_domain`. No `apply_to_model` — unlike `Role` (which has
      `rename()`), `Fact` has no mutator once created (Batch-01's own
      "no state machine, no revision history" design), so there's
      nothing to overwrite an existing row's columns with. `created_at`
      round-trips the aggregate's own real value (set at `Fact.create()`
      time), unlike `role_mapper.py`'s infrastructure-generated
      timestamp — `Fact.created_at` is a genuine business timestamp
      already.
- [✅] `infrastructure/persistence/sqlalchemy_fact_repository.py` —
      `SqlAlchemyFactRepository` implementing `FactRepository`
      structurally (`save`/`find_all` only, same minimal port Batch-01
      defined). `save()` still checks by primary key before inserting,
      matching every other repository's pattern here, even though
      nothing currently mutates a `Fact` after creation — cheap
      consistency, not a real need yet.
- [✅] `alembic/versions/0003_create_facts_table.py` — hand-written,
      matching `fact_model.py` column-for-column, chained after `0002`
      (roles). Doesn't touch `identities`/`roles`.
- [✅] `apps/knowledge/composition.py` — the composition root deferred
      in Batch-01 (no real adapter existed yet), now built for real:
      `build_add_fact()`, `build_list_facts()`, wiring
      `SqlAlchemyFactRepository` into both use cases. Same
      one-`Session`-per-call contract as `apps/identity/composition.py`.
- [✅] `infrastructure/persistence/models/__init__.py` and
      `infrastructure/persistence/__init__.py` — `FactModel`/
      `SqlAlchemyFactRepository` added to both public-API export lists
      (ADR-007).
- [✅] Tests — `tests/infrastructure/persistence/test_sqlalchemy_fact_repository.py`,
      same skip-if-Postgres-unreachable, module-scoped `engine`/
      per-test `session` fixture pattern as
      `test_sqlalchemy_role_repository.py`. Covers Protocol conformance,
      save/find_all round-trip, empty-result case, ordering
      (oldest-`created_at`-first), and save-twice-doesn't-duplicate.

**One-time step required, same shape as Batch-18's Alembic migration:**
run `uv run alembic upgrade head` to apply `0003` against your real dev
Postgres before the integration tests (or any real use of
`SqlAlchemyFactRepository`) will pass. `uv run alembic current`
afterward should show `0003 (head)`.

**Deliberately not in this batch:** no HTTP endpoint (Batch-03), no
topic filtering (Batch-04, and no index for it yet — see above), no
GUI. Batch-01's domain/use-case tests (in-memory) are untouched and
still pass regardless of this batch's outcome — persistence is additive,
not a replacement of the design layer underneath it.

**Fixed during review, before this batch closed:**
- Ruff caught a real test bug, not just a style nit —
  `test_sqlalchemy_fact_repository.py` had a `TestFindByIdReturnsNoneWhenNotFound`
  test that called `session.get()` directly, bypassing the repository
  entirely; it was never actually exercising `SqlAlchemyFactRepository`.
  Root cause: copy-pasted from the Role integration test's shape without
  checking that `FactRepository`'s port has no `find_by_id` at all
  (deliberately minimal, per its own docstring). Removed the whole test
  class, not just the flagged unused variable.
- The real dev Postgres already had a `facts` table before
  `alembic upgrade head` ran — same situation Batch-18 first documented
  for `identities`: the integration test's `engine` fixture calls
  `Base.metadata.create_all()`, which includes `FactModel` now, so
  running `pytest` before the migration created the table ahead of
  Alembic. Resolved with `uv run alembic stamp head` (table already
  matched `0003` exactly, since both come from the same `FactModel`) —
  no data loss, no DDL needed.

Verified by Prashant (`pytest` green, `alembic current` shows `0003
(head)`) — closed and committed.

---

## Batch-03 — HTTP endpoints: `POST /facts`, `GET /facts`

**Goal:** put Batch-02's real persistence behind a real HTTP surface,
same shape every other Identity/Role endpoint here follows.

**Access, decided explicitly at batch start (Prashant):** `POST /facts`
is Admin-only (adding a Fact is curation, same story as Role
management); `GET /facts` is open to any authenticated identity —
Facts are learning content every Student/Parent/Teacher/Admin should be
able to read, not an admin-only view. Neither endpoint is fully public.

- [✅] `apps/api/schemas/knowledge.py` — `AddFactRequestSchema`
      (`min_length=1` only at the schema boundary; the real 500/100-char
      caps live in `FactContent`/`Topic`, same defense-in-depth
      reasoning `RegisterIdentityRequestSchema.password` already
      follows), `FactResponseSchema` (thin projection + `from_fact()`).
- [✅] `apps/api/routers/knowledge.py` — `POST /facts`
      (`dependencies=[Depends(require_admin)]`), `GET /facts`
      (`dependencies=[Depends(get_current_identity)]` — the first
      *read* endpoint in this codebase that isn't Admin-only). No topic
      filtering — plain "give me everything," same first-cut shape
      `ListAllIdentities`/`ListRoles` used before any filtering existed.
- [✅] `apps/api/errors.py` — `knowledge_domain_error_handler`, a
      separate handler and status map from Identity's
      (`InvalidFactContentError`/`InvalidTopicError` → 422,
      `InvalidFactIdError` → 422 pre-mapped even though unreachable
      today). Kept separate rather than merged into
      `_STATUS_BY_EXCEPTION` — `KnowledgeDomainError` and
      `IdentityDomainError` are unrelated hierarchies.
- [✅] `apps/api/main.py` — registers the new handler and router.
- [✅] `apps/api/tests/conftest.py` — `FactModel` added to the shared
      `session` fixture's teardown, same leak-into-the-next-test risk
      `RoleModel` already needed guarding against.
- [✅] Tests — `apps/api/tests/test_facts_endpoints.py`: POST success
      (201), 401 missing token, 403 non-admin, 422 empty content, 422
      over-length content; GET success for both an Admin and a
      newly-registered Student token, 401 missing token, empty-list case.

**Fixed during review, before this batch closed:** a first draft of the
test file had two dead helper functions left over from an earlier
approach (`_register_and_login`, `_bootstrap_admin_token`) — the second
one literally `raise NotImplementedError`. Caught before handing off;
removed both, kept only the helper actually used
(`_login_a_fresh_student`).

**Deliberately not in this batch:** no topic filtering (Batch-04), no
GUI (Batch-05/06).

Verified by Prashant (`pytest` green) — closed and committed.

---

## Batch-04 — Topic-aware querying: `GET /facts?topic=`, `GET /topics`

**Goal:** let a caller filter Facts by Topic, and list every distinct
Topic in use — the two queries a topic picker/filter UI (Batch-05/06)
will need.

- [✅] `domains/knowledge/src/repositories/fact_repository.py` — port
      grows from 2 to 4 methods: `find_by_topic`, `find_all_topics`,
      each added because this batch has a real use case for it, not
      speculatively.
- [✅] `InMemoryFactRepository` + contract tests — same two methods,
      in-memory. Facts ordered oldest-first (matching `find_all`);
      topics ordered alphabetically (matching
      `SqlAlchemyRoleRepository.find_all`'s catalog ordering).
- [✅] `apps/knowledge/use_cases/list_facts_by_topic.py`,
      `list_topics.py` — two new, **separate** use cases, not `ListFacts`
      with an optional filter bolted on. `ListFacts` deliberately takes
      no request object (Batch-01's design); an optional parameter
      would break that shape for every unfiltered caller. Same
      precedent as `ListPendingIdentities` staying separate from
      `ListAllIdentities`.
- [✅] `infrastructure/persistence/models/fact_model.py` — `topic` is
      now `index=True`. Deliberately *not* added in Batch-02 (nothing
      queried by topic yet); added here, in the batch that actually
      needs it.
- [✅] `infrastructure/persistence/sqlalchemy_fact_repository.py` —
      real `find_by_topic` (`WHERE topic = :value`) and
      `find_all_topics` (`SELECT DISTINCT topic ... ORDER BY topic`).
- [✅] `alembic/versions/0004_add_index_to_facts_topic.py` — additive
      only, adds `ix_facts_topic`, touches no data/columns.
- [✅] `apps/knowledge/composition.py` — `build_list_facts_by_topic()`,
      `build_list_topics()`.
- [✅] `apps/api/routers/knowledge.py` — `GET /facts?topic=` reuses the
      *existing* route (branches internally on whether `topic` was
      supplied) rather than a new one; `GET /topics` is a genuinely new
      route. Router no longer sets `prefix="/facts"` — each route now
      declares its own full path, so Batch-03's `POST`/`GET /facts`
      paths are unchanged (`prefix + ""` and `no-prefix + "/facts"`
      produce the identical route). Both new query paths open to any
      authenticated identity, same access rule as the rest of `/facts`.
- [✅] Tests at every layer — domain contract
      (`test_fact_repository_contract.py`), use case
      (`test_list_facts_by_topic.py`, `test_list_topics.py`), SQLAlchemy
      integration (`test_sqlalchemy_fact_repository.py`), HTTP
      integration (`test_facts_endpoints.py`, extended with
      `TestListFactsByTopicEndpoint`/`TestListTopicsEndpoint`).

**Deliberately not in this batch:** no GUI (Batch-05/06). No
multi-topic tagging — a Fact still holds exactly one Topic (tracked gap,
unchanged by this batch).

Verified by Prashant (`pytest` green) — closed and committed.

---

## Batch-05 — Admin GUI: add-a-Fact form + full list

**Goal:** the first Knowledge Domain screen — an Admin can add a Fact
and see the full list, same role `/admin` played for Identity.

- [✅] `apps/web/src/routes/facts/+page.svelte` — add-a-Fact form
      (`POST /facts`) + full list (`GET /facts`, unfiltered — no topic
      filter UI, that's Batch-06's job). No client-side route guard,
      same pattern `/admin` already established — the API's 403 is what
      actually enforces Admin-only for the add form; `GET /facts` is
      open to any authenticated identity (Batch-03's access decision),
      so a non-Admin visiting this page directly sees the list load,
      only Add fails.
- [✅] `apps/web/src/app.css` — `.field` styling extended to cover
      `textarea` (first multi-line form field in the app).
- [✅] `apps/web/src/lib/components/Nav.svelte` — Facts link, Admin-gated,
      alongside Pending approvals / Admin dashboard.

**Fixed during review, before this batch closed:**
- `register/+page.svelte`'s `goto(resolve('/login') + '?registered=1')`
  tripped `svelte/no-navigation-without-resolve` — concatenating onto
  `resolve()`'s result loses the branded `ResolvedPathname` type the
  lint rule checks for. Fixed to `resolve('/login?registered=1')` —
  `resolve()` itself accepts a query string as part of its pathname
  argument, no concatenation needed at all. Unrelated to this batch's
  own code, caught while getting `npm run lint` clean.
- `Nav.svelte`'s `<style>` block had `@import` (the Google Font) placed
  *after* other rules — invalid CSS (`@import` must precede every other
  statement); Vite/PostCSS warned on every recompile without hard-failing,
  so it went unnoticed until now. Moved to the top of the block.
- **`docker-compose.override.yml` was missing an `apps/knowledge` bind
  mount.** The live-reload dev overlay (Batch-32) mounts `apps/api`,
  `apps/identity`, `domains`, `infrastructure` into the running `api`
  container — written before the Knowledge Domain existed, so
  `apps/knowledge/` was never added. Once `apps/api/main.py` started
  importing from `apps.knowledge.*` (Batch-03), the container was
  running against whatever `apps/knowledge` was baked into its image at
  build time (nothing — it didn't exist yet), causing `GET /docs` and
  every request to fail with an empty response. Fixed by adding
  `./apps/knowledge:/app/apps/knowledge` alongside the `apps/identity`
  line; `docker compose up -d` (recreate, not just restart, since the
  volume list itself changed) picked it up cleanly.

**Tracked, not chased down today:** after the container recreation
above, the first admin login attempt still failed and only succeeded
after registering a Student first — no code-level dependency exists
between the two (independent identities, independent flows), so this
is most likely first-request-after-restart timing (uvicorn/DB pool
still settling), not a real bug. Prashant's own call to revisit if it
recurs rather than chase a possibly-transient issue now.

No dedicated automated test for this page — matches the project's
existing convention (no other route under `apps/web/src/routes/` has
its own test file either, only `lib/` logic does). Verified manually:
add a Fact (appears at the top of the list without reload), over-length
content rejected with 422 inline, non-Admin sees the list but Add fails
with 403.

Verified by Prashant (manual GUI walkthrough, `npm run check`/`lint`/`test`
all clean) — closed and committed.

## Batch-06 — Learner GUI: browse-by-topic (read-only)

**Goal:** the learner-facing counterpart to Batch-05's Admin screen —
any authenticated identity can browse Facts filtered by Topic, with no
add/edit capability at all.

- [✅] `apps/web/src/routes/topics/+page.svelte` — new route. Loads the
      topic list (`GET /topics`) as a row of pill buttons plus an "All"
      option, and the Fact list for whichever is selected (`GET /facts`
      unfiltered, or `GET /facts?topic=` — Batch-04's endpoints, no new
      backend work needed). Two independent loads with separate error
      state, since the topic picker and the fact list come from
      different endpoints and can fail independently. No add form, no
      route guard — same "server enforces, client just calls" pattern
      as every other page; `GET /facts`/`GET /topics` are already open
      to any authenticated identity (Batch-03/04's access decision), so
      there's nothing here an unauthorized caller could misuse.
- [✅] `apps/web/src/app.css` — new `.topic-picker`/`.topic-pill`/
      `.topic-pill--active` classes. Deliberately not a reuse of
      `.nav__link` (also pill-shaped) — a topic pill needs a third,
      "currently selected" state that nav links have no notion of,
      since nav links aren't mutually-exclusive choices the way topics
      are.
- [✅] `apps/web/src/lib/components/Nav.svelte` — "Browse topics" link
      added outside the Admin-only block, alongside `.nav__email`, so
      every logged-in identity sees it (matching `GET /facts`/`GET
      /topics`'s own any-authenticated-identity access rule) — unlike
      Facts/Pending approvals/Admin dashboard, which stay Admin-gated.

**Tricky point:** `selectedTopic` uses `null` for "All," not an empty
string — a real `Topic` value can never be empty (`FactContent`/`Topic`'s
own validation rules that out), so `null` is unambiguous as "no filter"
and can never collide with a real topic name. `selectTopic()` also
short-circuits if the clicked pill is already selected, so re-clicking
the active filter doesn't re-fire a redundant fetch.

No dedicated automated test for this page — same existing convention as
`/facts` (no route under `apps/web/src/routes/` has its own test file).
Verified manually: topic list renders, clicking a pill filters the
table without a full page reload, "All" restores the unfiltered list,
a topic with zero Facts shows the empty-state message instead of an
empty table.

**Follow-up during review (Prashant): nav redesign, top pill row → left
sidebar.** Adding "Browse topics" pushed the horizontal top-nav
(Batch-38a) to six items in one row (email, Browse topics, Pending
approvals, Admin dashboard, Facts, Change password, Log out) and it
started visibly truncating/scrolling — a pill row doesn't scale, and
every future batch (AI Intelligence, Assessment GUIs) only adds more
links. Replaced with two shells, chosen by the same `isLoggedIn()`
check in both places so they can't drift out of sync:
- `Nav.svelte` now renders a left `<aside class="sidebar">` (grouped
  into **Learn** — Browse topics — and **Admin** — Pending approvals /
  Admin dashboard / Facts, with email/Change password/Log out pinned
  at the bottom) for any logged-in identity, or the original
  horizontal `<nav class="topbar">` (brand + Log in/Register) for a
  logged-out caller — a guest has nothing to group, so that case is
  unchanged.
- `+layout.svelte` wraps `<Nav />` + `<main class="page">` in a new
  `.app-shell` div, switching `flex-direction` (row for sidebar beside
  content, column for top bar above content) via `app-shell--sidebar`
  / `app-shell--topbar`.
- `app.css` — new `.app-shell`/`.sidebar__*`/`.topbar__*` rules; old
  `.nav__*` classes retired (only `Nav.svelte` ever referenced them).
  `.app-shell--sidebar .page` gets `min-width: 0` so a wide `.table`
  scrolls within `.table-scroll` instead of stretching the whole row
  wider than the viewport.

No mobile/responsive handling added (matches the project's current
scope — nothing else in the GUI is responsive yet either); explicit
choice, not an oversight, per Prashant.

**Second follow-up (Prashant): no current-page indicator, and the
welcome page centered oddly next to the new sidebar.**
- `Nav.svelte` — every sidebar link now compares
  `page.url.pathname` (from `$app/state`) against its own route via a
  new `isCurrent()` helper and gets a `.sidebar__link--active` class
  (persistent tinted background + left accent bar, distinct from the
  transient `:hover` state) when it matches. Exact match, not
  `startsWith()` — every route today is flat, no nested children yet.
- `apps/web/src/routes/+page.svelte` (the welcome page) — a logged-in
  caller landing on `/` (e.g. clicking the sidebar brand) now redirects
  to `/topics` on mount instead of rendering the welcome card. Two
  problems solved at once: the card no longer renders (and therefore
  can't look off-center) for a logged-in caller, and `/topics`'s own
  "Browse topics" link lighting up via the new active-state logic gives
  a logged-in caller a real, persistent "you are here." The welcome
  card (with its drag/minimize Easter egg) stays exactly as-is for a
  logged-out visitor — nothing changed there. Client-side redirect only
  (`onMount`, checks `isLoggedIn()`), consistent with this project
  having no server-enforced route guards anywhere.
- Considered and dropped: a "Home" sidebar link pointing at `/`. Since
  `/` now immediately bounces a logged-in caller to `/topics`, a
  separate "Home" entry would just be a second link to the same
  destination — left out rather than added and immediately made
  redundant.

**Third follow-up (Prashant): account email now links to `/me`.** Was
static text in `.sidebar__account`; now an `<a href="/me">`, reusing
`.sidebar__link`'s padding/hover/active styling with only size, color,
and truncation overridden (`.sidebar__email`). `/me` itself (Batch-27)
needed no changes — it already renders the caller's own email/roles/
status, just had no link pointing to it from the sidebar until now.

**Fourth follow-up (Prashant): sidebar brand mark linked to `/`, which
redirects a logged-in caller to `/topics` — so the logo always "chose"
Browse topics, reading wrong for what should be a neutral brand click.
Changed the brand's `href` to `/me` instead — an existing, neutral
"home base" (the caller's own account: email/roles/status) that isn't
any one feature tab. Login itself still lands on `/topics`, unchanged;
only the logo's own destination moved. `/me` now has two entry points
in the sidebar (the brand mark and the account email link) — considered
redundant but left as-is, since a logo-goes-home convention and an
explicit account link are both normal, expected affordances even when
they happen to point at the same place today.

Verified by Prashant (manual GUI walkthrough — active-state
highlighting, welcome-page redirect, account link, and brand link all
confirmed working; `npm run check`/`lint`/`test` all clean) — closed
and committed.

---

# Milestone 8 - AI Intelligence Domain

A new domain, built from scratch — owns the capability to generate text
from a prompt via an LLM provider (Groq/Gemini), the shared capability
Assessment (Quiz/Flashcard generation) will call. See Milestone 5's
"Batch Plan" for the full three-domain Vertical A sequence this domain
sits inside.

## Batch-01 — Domain scaffold + LLM client

**Goal:** the smallest real vertical slice for this domain — prove the
`domains/`/`apps/` split and a working `LLMClient` port end to end,
before Batch-02 ("generate a question from a Fact") builds anything on
top of it. Same role `AddFact`/`ListFacts` played for Knowledge's own
Batch-01.

**Design, confirmed with Prashant before coding:**
- Official SDKs (`groq`, `google-generativeai`), not raw HTTP — same
  choice LightYear-AI already made for its own `src/generation/
  {groq_client,gemini_client}.py`, mirrored here almost line-for-line
  in adapter form.
- A stub mode (`AI_PROVIDER__SKIP_LLM_CALLS`), mirroring LightYear-AI's
  `SKIP_LLM_CALLS` — lets the domain scaffold, tests, and manual verify
  script all work before real API keys exist, and keeps `pytest` from
  ever touching a real provider or its quota.

**Departures from Identity's/Knowledge's domain shape, and why:**
- `domains/ai_intelligence/src/ports/` (not `repositories/`) — an LLM
  provider persists nothing and owns no state of this app's; it's an
  outbound call to an external service, not a persistence port. `ports/`
  is the more accurate ADR-001 term for that. See `llm_client.py`'s own
  docstring.
- No value objects yet — a prompt is a plain `str`. No domain rule
  about prompt content/length exists yet; one would become a `Prompt`
  value object the day something actually needs it, same "add it when
  something asks for it" discipline every other value object here
  follows.
- `apps/ai_intelligence/composition.py`'s `build_*` functions take no
  `Session` — an LLM call has no database unit-of-work to participate
  in, unlike every `build_*` in `apps/identity`/`apps/knowledge`.

**Built:**
- [✅] `domains/ai_intelligence/src/ports/llm_client.py` — `LLMClient`
      Protocol, one method (`generate(prompt: str) -> str`).
- [✅] `domains/ai_intelligence/src/exceptions/` —
      `AIIntelligenceDomainError` (base), `LLMProviderError` (any
      provider failure — auth, timeout, rate limit, malformed response,
      network error, all collapsed into one exception; see its own
      docstring for why, mirroring LightYear-AI's "crude on purpose: no
      retries, no rate-limit backoff" stance).
- [✅] `domains/ai_intelligence/tests/fakes/fake_llm_client.py` —
      `FakeLLMClient`, queue-of-responses or raises-on-call, records
      every prompt received. Same role `InMemoryFactRepository` plays
      for Knowledge's use-case tests.
- [✅] `apps/ai_intelligence/use_cases/generate_text.py` —
      `GenerateTextRequest`/`GenerateTextResult`/`GenerateText`. A thin
      pass-through (prompt in, text out) — no prompt-template
      construction, no Fact-awareness; that's Batch-02's job.
- [✅] `infrastructure/ai_provider/` (new capability, ADR-007 public API
      via `__init__.py`) — `GroqLLMClient`, `GeminiLLMClient` (real
      adapters, official SDKs, broad `except Exception` translated to
      `LLMProviderError`), `StubLLMClient` (the `SKIP_LLM_CALLS`
      equivalent — implemented as a **third adapter**, not an `if`
      branch inside the other two, so the use case and every real
      adapter stay unaware a "skip" mode exists at all; only
      `composition.py` decides which adapter a given run gets).
- [✅] `apps/ai_intelligence/composition.py` — `build_llm_client()`
      (stub check first, short-circuits before looking at `provider` at
      all; `validate_settings()` already guarantees `provider` is
      `"groq"` or `"gemini"` by the time this runs), `build_generate_text()`.
- [✅] `infrastructure/config/settings.py` — `AIProviderSettings` grew
      from a single generic `api_key` field to the full Groq/Gemini
      shape (`provider`, `groq_api_key`, `groq_model`, `gemini_api_key`,
      `gemini_model`, `request_timeout_seconds`, `skip_llm_calls`),
      mirroring LightYear-AI's `.env` one-to-one, just nested under
      `AI_PROVIDER__`. `infrastructure/config/validators.py` — fails at
      `get_settings()` time if `provider` isn't `"groq"`/`"gemini"`, not
      on the first LLM call.
- [✅] `.env`/`.env.example` — new `AI_PROVIDER__*` keys, `SKIP_LLM_CALLS`
      defaulted `true` in both (no real keys exist yet). `.env.test` —
      also forces `AI_PROVIDER__SKIP_LLM_CALLS=true`, so `pytest` can
      never burn real quota even if a developer's own `.env` has real
      keys and `skip_llm_calls=false` set for manual spot-checking
      (same "tests must never touch something real by accident"
      reasoning `.env.test`'s `PERSISTENCE__DATABASE` override already
      established).
- [✅] `pyproject.toml` — `groq`, `google-genai` added as real (not
      dev-only) dependencies.

**Fixed same day, before this batch closed:** the first `pytest` run
surfaced `FutureWarning: All support for the google.generativeai
package has ended` — switched `gemini_llm_client.py` from
`google.generativeai` to `google-genai` (`from google import genai`,
`genai.Client(...)`/`client.models.generate_content(...)`, a real API
shape change, not a version bump) immediately rather than knowingly
shipping Batch-01 on a dead package. One real gotcha found in the
process: `google-genai`'s `HttpOptions.timeout` is milliseconds, not
seconds — every other timeout in this codebase (including this
constructor's own `timeout_seconds` parameter) is seconds, so the
adapter converts (`int(timeout_seconds * 1000)`) at the one point that
value crosses into the SDK. **Tracked divergence:** LightYear-AI itself
still uses `google.generativeai` (hasn't migrated) — this is one real
place AstroLearn-AI's stack now differs from the project it mirrors,
noted rather than silently drifting.
- [✅] `scripts/verify_ai_provider.py` — a manual, opt-in smoke test
      (`uv run python -m scripts.verify_ai_provider`). **Deliberately
      not added to `scripts/verify.py`'s `VERIFICATIONS` list** — unlike
      every other verifier there, this one can make a real,
      quota-consuming API call if `SKIP_LLM_CALLS=false`; wiring it into
      the default chain would mean every `scripts.format` +
      `scripts.verify` run (Prashant's own standard workflow) silently
      spent real quota.
- [✅] Tests: `apps/ai_intelligence/tests/test_generate_text.py`
      (use-case level, `FakeLLMClient` — response pass-through, prompt
      recorded correctly, `LLMProviderError` propagates).
      `test_composition.py` — asserts `build_llm_client()` returns a
      `StubLLMClient` under `pytest`, which doubles as a regression test
      for the `.env.test` quota guard itself: if that guard ever broke,
      this test would fail instead of some other test silently making a
      live network call.

**Deliberately not in this batch:** no HTTP endpoint (nothing
user-facing calls this domain directly yet — Assessment will, once it
exists). No retries/backoff/streaming (matches LightYear-AI's own
"crude on purpose" scope for its first slice). No `Prompt` value object
(tracked above, under "Departures").

Verified by Prashant (`pytest`, 509 passed) — closed and committed.
Same-day fix: `google.generativeai` → `google-genai` migration (see
`gemini_llm_client.py`'s own docstring) and a `pyproject.toml`
`filterwarnings` entry silencing a cosmetic `DeprecationWarning` from
inside `google-genai` itself (a private CPython typing internal on
Python 3.14, not this project's code — see that config entry's own
comment).

## Batch-02 — "Generate question from a Fact" capability

**Goal:** the specific use case Assessment (not yet built) will call —
Domain Interactions.md's Example 4: "for each Fact with no cached
question → AI Intelligence → LLM available → phrase the Fact as a
question + distractors."

**Scope, confirmed with Prashant before coding:** the plan text named
two distinct capabilities ("quiz question + distractors, **or** a
flashcard front") — asked explicitly whether to build one now or both;
answer was **both, as two separate use cases**, not a single
capability trying to cover both shapes.

**Design (shared by both use cases):**
- Take raw strings (`fact_content: str`, `topic: str`), not a
  `domains.knowledge.src.aggregates.Fact` — this domain has no
  dependency on Knowledge's domain layer and shouldn't need one just to
  build a prompt. The future Assessment use case that orchestrates
  "get Facts from Knowledge, generate a question for each" is the one
  place that talks to both domains.
- The correct answer is always the caller's own `fact_content`, echoed
  through unchanged — never derived from the LLM. Same "scored against
  the Fact's known-correct content, no LLM involved in scoring, ever"
  guarantee Example 4 describes; the LLM's only job is phrasing.

**Built:**
- [✅] `apps/ai_intelligence/use_cases/generate_flashcard_front.py` —
      `GenerateFlashcardFrontRequest`/`Result`/`GenerateFlashcardFront`.
      One LLM call, plain-text response, no parsing beyond
      `.strip()` — `back` is `fact_content` verbatim.
- [✅] `apps/ai_intelligence/use_cases/generate_quiz_question.py` —
      `GenerateQuizQuestionRequest`/`Result`/`GenerateQuizQuestion`. A
      real step up in complexity: the prompt asks for strict JSON
      (`{"question": "...", "distractors": ["...", "...", "..."]}`),
      and `_parse_response()` defensively parses it — strips a markdown
      code fence if the model wrapped the JSON in one anyway (common
      even when a prompt says "no markdown"), then validates the
      question is a non-empty string and distractors is a list of
      exactly 3 non-empty strings, raising `MalformedLLMResponseError`
      (new exception, see below) on anything else.
- [✅] `domains/ai_intelligence/src/exceptions` — new
      `MalformedLLMResponseError`, deliberately separate from
      `LLMProviderError`: one means "the call itself failed" (network,
      auth, timeout), the other means "the call succeeded, but what
      came back isn't usable" — a caller may reasonably want to handle
      those two differently later (e.g. retry once vs. give up), even
      though no retry logic exists yet for either.
- [✅] `apps/ai_intelligence/composition.py` —
      `build_generate_flashcard_front()`, `build_generate_quiz_question()`,
      both just wiring `build_llm_client()` into the use case, same
      pattern `build_generate_text()` already established.
- [✅] Tests: `test_generate_flashcard_front.py` (LLM response used
      verbatim as `front`, `back` always equals the caller's
      `fact_content` regardless of what the LLM returns, prompt
      contains the fact content and topic, whitespace stripped,
      `LLMProviderError` propagates) and `test_generate_quiz_question.py`
      (valid JSON parses correctly, `correct_answer` is always the
      caller's `fact_content`, a markdown-fenced response still parses,
      and five distinct malformed-response cases — invalid JSON, missing
      `question`, wrong distractor count, an empty distractor, and a
      provider-level failure — each raise the right exception). All via
      `FakeLLMClient`, no real provider ever called.

**Deliberately not in this batch:** no caching of generated questions
(ADR-011 point 1) and no no-LLM templated fallback (ADR-011 point 2) —
both explicitly Assessment's job (tracked as "Assessment Batch-05:
cache generated questions + no-LLM fallback"), not this domain's. No
HTTP endpoint (nothing user-facing calls these directly; Assessment
will). No shared `PromptBuilder` abstraction — two use cases each with
their own private `_build_prompt()` is simple enough to not need one
yet; revisit if a third prompt-building use case makes the duplication
actually annoying.

**Fixed same day, before this batch closed:** a real Groq spot-check
(`scripts.verify_ai_provider`-style manual call) returned a `question`
that was a restated statement, not an actual question — e.g. "Mars is
known for having at least one natural satellite..." instead of "How
many moons does Mars have?". Valid text (flashcard) / valid JSON
(quiz), so it passed every check that existed at the time; just not
usable as a question. Fixed in both use cases the same way:
- `_build_prompt()` in each now explicitly demands a question ending in
  "?" and shows one concrete example (the quiz prompt's example is now
  in the requested JSON shape itself, not prose).
- `GenerateFlashcardFront.execute()` and `GenerateQuizQuestion`'s
  `_parse_response()` both now also *validate* the response ends in
  "?", raising `MalformedLLMResponseError` if not — trusting the prompt
  instruction alone wasn't enough (real models don't always comply);
  the parsing/validation layer is the actual enforcement, prompt
  wording is only the first attempt.
- Two new tests (one per use case) confirm a non-question response is
  rejected rather than silently accepted.

Verified by Prashant — real Groq spot-check via
`build_generate_quiz_question()` returned a genuine question ("How
many moons does Mars have?"), three plausible distractors, and
`correct_answer` exactly the literal Fact content — closed and
committed.

---

# Milestone 9 - Assessment Domain

## Batch-01 — Quiz/Flashcard aggregates + GenerateQuiz/GenerateFlashcard use cases

**Goal:** Assessment's first batch, and the first use case in this
codebase that orchestrates two other domains at once — Knowledge
(`ListFactsByTopic`) and AI Intelligence (`GenerateQuizQuestion`/
`GenerateFlashcardFront`) — the flow
docs/architecture/domains/Domain Interactions.md's Example 4 describes,
minus that example's cache-check and no-LLM templated-fallback steps
(ADR-011 points 1-2), which stay tracked as a future "Assessment
Batch-05: cache generated questions + no-LLM fallback" batch, not part
of this first slice.

**Design, confirmed with Prashant before coding (asked in chat after an
AskUserQuestion tool call was rejected):**
1. **Aggregate shape — asymmetric, not symmetric.** `Quiz` is one
   multi-question aggregate holding many `QuizQuestion` entities;
   `Flashcard` is many independent single-card aggregates, one per
   Fact — not a matching `FlashcardSet`. Mirrors how `Topic` is already
   just a tag on `Fact` in Knowledge, not its own aggregate: a quiz is
   naturally one thing a learner takes and gets scored on as a whole; a
   flashcard is naturally one independent card reviewed on its own.
2. **Uncapped, one question/card per Fact.** No count/limit parameter.
3. **Best-effort, not fail-fast.** A Fact that fails generation (either
   `LLMProviderError` or `MalformedLLMResponseError`) is skipped and
   reported, not allowed to abort the whole batch — same pattern
   `ImportFacts` already established for Knowledge's own bulk operation.

**Built:**
- [✅] `domains/assessment/src/` — full domain scaffold: `QuizId`/
      `QuizQuestionId`/`FlashcardId` value objects (UUID wrappers, same
      shape as `FactId`); `AssessmentDomainError` base plus the three
      `Invalid*IdError`s and `QuizMustHaveAtLeastOneQuestionError` (same
      "not a smaller version of the thing, just not the thing"
      reasoning as `IdentityMustHaveAtLeastOneRoleError` — Flashcard has
      no equivalent invariant, since it's a single card per aggregate,
      not a collection); `QuizGenerated`/`FlashcardGenerated` domain
      events (same accumulate-then-drain `pull_domain_events()` pattern
      as every other aggregate); `QuizQuestion` entity (has its own id,
      but only ever reached through its owning `Quiz`, same relationship
      `Permission` has to `Role`); `Quiz`/`Flashcard` aggregates;
      `QuizRepository`/`FlashcardRepository` ports (`save` only for
      now — no read method exists yet since nothing reads a Quiz/
      Flashcard back this batch, same "add it when something asks for
      it" discipline `FactRepository` follows).
- [✅] **Deliberate departure:** no `QuestionText`/`AnswerText` value
      object wrapping the question/answer/distractor strings the way
      Knowledge wraps content in `FactContent`. That text already passes
      through validation once, at the point it's produced (Knowledge's
      `Topic.from_string`/`FactContent.from_string`, AI Intelligence's
      "?"-ending check) before Assessment ever sees it — documented in
      `domains/assessment/src/value_objects/__init__.py`'s own docstring
      as a decision, not an oversight.
- [✅] `apps/assessment/use_cases/generate_quiz.py` — `GenerateQuiz`:
      Knowledge lookup → per-Fact AI Intelligence call (best-effort
      skip on either exception type, distinct `SkipReason` per type,
      same reasoning AI Intelligence itself keeps the two exceptions
      separate) → `Quiz.create()` → `QuizRepository.save()`. Raises
      `QuizMustHaveAtLeastOneQuestionError` (not caught) if the topic
      has no Facts or every Fact fails generation — a Quiz is
      meaningless with zero questions, so this is a real error for the
      caller to handle, not a silently empty result.
- [✅] `apps/assessment/use_cases/generate_flashcards.py` —
      `GenerateFlashcards` (named plural, not matching the batch title's
      singular "GenerateFlashcard" — one call creates many independent
      aggregates, same "one call, many aggregates" naming precedent
      `ImportFacts` set over `AddFact`). Same shape as `GenerateQuiz`,
      one structural difference: no "at least one" invariant, so a topic
      where everything fails generation just returns an empty
      `flashcards` list alongside a full `skipped` list.
- [✅] `apps/assessment/__init__.py` — documents this package as the one
      place in the codebase allowed to import from two other domains'
      `apps/` layers at once, and why (`ListFactsByTopic`/
      `GenerateQuizQuestion`/`GenerateFlashcardFront` were all
      deliberately built to take/return plain values for exactly this
      reason, per their own docstrings).
- [✅] Tests: domain layer (`Quiz.create`/`Flashcard.create`/
      `QuizQuestion.create`, all three ids, both repository contracts
      against in-memory fakes, `QuizMustHaveAtLeastOneQuestionError`) and
      application layer (`test_generate_quiz.py`/`test_generate_flashcards.py`,
      wiring the *real* `ListFactsByTopic`/`GenerateQuizQuestion`/
      `GenerateFlashcardFront` against `InMemoryFactRepository`/
      `FakeLLMClient` at the boundary — same "fake only the ports" shape
      `ImportFacts`'s own end-to-end test follows one domain down):
      one-question/card-per-Fact, correct-answer/back always the Fact's
      own content, saved to the repository, per-reason skip on
      malformed response and on provider error, topic-filtering, and the
      empty/all-failed edge cases for both use cases.

**Deliberately not in this batch:** no `SqlAlchemyQuizRepository`/
`SqlAlchemyFlashcardRepository`, no `composition.py` — same "nothing
real to bind until a real adapter exists" sequencing Knowledge's own
`apps/knowledge` followed from Batch-01 to Batch-02. No HTTP endpoint,
no GUI. No caching/no-LLM-fallback (ADR-011 points 1-2, tracked above).

Verified by Prashant (`pytest` run after `scripts.format` reformatted
the new test files/use cases — no functional changes) — closed and
committed.

## Batch-02 — Persistence for generated Quiz/Flashcard content

**Goal:** replace Batch-01's `InMemoryQuizRepository`/
`InMemoryFlashcardRepository` test fakes with real Postgres-backed
adapters, same sequencing Knowledge's own Batch-01 → Batch-02 followed.

**Design decision:** `QuizModel` stores its `questions` as an embedded
JSON snapshot, not a normalized `quiz_questions` table with a `quiz_id`
foreign key. Same reasoning `IdentityModel.roles`'s own docstring
already established: nothing in this codebase queries a `QuizQuestion`
independently of its owning `Quiz` (it's an entity, not its own
aggregate — see that entity's own docstring), so a relational table
would model an access pattern no real use case needs yet. `Flashcard`
has no such nested entity, so `FlashcardModel` is a flat row, same
shape as `FactModel`.

**Built:**
- [✅] `infrastructure/persistence/models/quiz_model.py` — `QuizModel`
      (`id`, `topic` indexed from the start — unlike `facts.topic`,
      which waited for Knowledge Batch-04, Assessment already knows
      it'll need topic-scoped queries and a JSON column can't be
      cheaply indexed the way a normalized FK could — `questions: JSON`,
      `created_at`).
- [✅] `infrastructure/persistence/models/flashcard_model.py` —
      `FlashcardModel`, flat row. `source_fact_id` is a plain
      `String(36)`, not a foreign key into `facts.id` — Assessment
      takes no hard persistence dependency on Knowledge's schema, same
      boundary `Flashcard.source_fact_id: str`'s own docstring already
      keeps at the domain layer.
- [✅] `infrastructure/persistence/quiz_mapper.py` /
      `flashcard_mapper.py` — same one-file-knows-both-shapes
      convention as `fact_mapper.py`. `quiz_mapper.py`'s
      `_questions_to_json`/`_questions_from_json` are the JSON-embedding
      equivalent of `identity_mapper.py`'s `_roles_to_json`/
      `_roles_from_json`.
- [✅] `infrastructure/persistence/sqlalchemy_quiz_repository.py` /
      `sqlalchemy_flashcard_repository.py` — `save()` only, matching
      each port's own "nothing reads one back yet" scope. Same
      insert-vs-update-by-primary-key-lookup shape as every other
      repository adapter here, even though neither aggregate mutates
      after creation today.
- [✅] `alembic/versions/0005_create_quizzes_table.py` /
      `0006_create_flashcards_table.py` — hand-written, matching the
      models column-for-column, same no-live-connection-to-autogenerate
      caveat as every prior migration. **Run `uv run alembic upgrade
      head` before using these repositories against real Postgres.**
- [✅] `apps/assessment/composition.py` — `build_generate_quiz(session)`/
      `build_generate_flashcards(session)`. The one composition root in
      this codebase that wires together *two other domains'*
      composition roots at once —
      `apps.knowledge.composition.build_list_facts_by_topic(session)`
      and `apps.ai_intelligence.composition.build_generate_quiz_question()`/
      `build_generate_flashcard_front()` (no session — no DB
      unit-of-work) — alongside this domain's own real repository.
- [✅] `infrastructure/persistence/models/__init__.py` /
      `infrastructure/persistence/__init__.py` — both public APIs
      (ADR-007) extended with the two new models/repositories.
- [✅] Tests: `tests/infrastructure/persistence/test_sqlalchemy_quiz_repository.py` /
      `test_sqlalchemy_flashcard_repository.py`, same non-hermetic,
      skip-if-Postgres-unreachable pattern as
      `test_sqlalchemy_fact_repository.py` — Protocol conformance,
      save-then-reload round-trip (including the JSON `questions`
      snapshot for Quiz), and save-twice-doesn't-duplicate.

**Deliberately not in this batch:** no `find_*` methods on either
repository, no HTTP endpoint, no GUI — same "one batch, one real slice"
discipline every prior batch has followed.

Verified by Prashant (`pytest` run after `scripts.format` reformatted a
few files — no functional changes) — closed and committed.

## Batch-03 — HTTP endpoints: POST /assessments/quiz, /assessments/flashcards

**Access, decided the same way Knowledge Batch-03's own docstring
decided Facts' access:** both endpoints are open to any authenticated
identity, not Admin-only — generating study material is a learner-facing
action, not curation, same rule `GET /facts` already uses.

**Built:**
- [✅] `apps/api/schemas/assessment.py` — `GenerateForTopicRequestSchema`
      (shared by both endpoints, just `topic: str`),
      `QuizResponseSchema`/`QuizQuestionResponseSchema`,
      `FlashcardResponseSchema`, `SkippedFactResponseSchema` (same shape
      as Knowledge's `SkippedFactEntrySchema`), and the two top-level
      `GenerateQuizResponseSchema`/`GenerateFlashcardsResponseSchema`
      wrapping a result plus its `skipped` list.
- [✅] `apps/api/routers/assessment.py` — `POST /assessments/quiz` (201 —
      creates exactly one Quiz resource, same as `POST /facts`) and
      `POST /assessments/flashcards` (200 — creates a *list* of
      independent Flashcard resources, same "no single Location header
      makes sense" reasoning `POST /facts/bulk` already established).
      Both thin: parse → `build_generate_quiz`/`build_generate_flashcards`
      → execute → project.
- [✅] `apps/api/errors.py` — new `assessment_domain_error_handler` +
      status map. `QuizMustHaveAtLeastOneQuestionError` → 422 (a
      well-formed topic string that simply produces nothing generatable
      — not 404, a topic isn't a looked-up-by-id resource; not 409, no
      existing-state conflict). The three `Invalid*IdError`s mapped to
      422 too, even though unreachable through today's two endpoints —
      same "don't leave a future by-id endpoint falling through to the
      generic 400 without a real decision" reasoning the Knowledge
      handler already follows.
- [✅] `apps/api/main.py` — registered the new handler + router.
- [✅] `apps/api/tests/conftest.py` — `session` fixture teardown now also
      clears `QuizModel`/`FlashcardModel`, same leak-into-the-next-test
      guard every other table already has.
- [✅] Tests: `apps/api/tests/test_assessment_endpoints.py` — 401 with no
      token, 422 for an empty/no-Facts topic (quiz), 200 empty result
      for a no-Facts topic (flashcards), and a non-Admin authenticated
      caller succeeding at both (proving the access rule, not just that
      *an* Admin can). One deterministic "real" generation test:
      `.env.test` forces `SKIP_LLM_CALLS=true`, so a seeded Fact reaches
      `StubLLMClient`, whose canned response never satisfies the "?"
      validation — asserts the endpoint round-trips that into a 200
      with an empty result and `reason: "malformed_response"` in
      `skipped`, exercising the full real stack (HTTP → composition →
      Knowledge → AI Intelligence → back) without a live provider key.

**Deliberately not in this batch, and why no "happy path with real
generated content" test exists:** these endpoints call through to AI
Intelligence's real LLM client, and `pytest` always runs under
`SKIP_LLM_CALLS=true` — a real Quiz/Flashcard with real questions can
only be observed via a manual spot-check with a real provider key
configured (same as AI Intelligence Batch-02's own verification), not
asserted on in the test suite. No GUI yet. No caching/no-LLM fallback
(ADR-011 points 1-2, still tracked for a future "Assessment Batch-05").

Verified by Prashant (`pytest` run after `scripts.format` reformatted a
few files — no functional changes) — closed and committed.

## Batch-04 — GUI: Generate Quiz/Flashcard buttons + topic picker

**Built:**
- [✅] `apps/web/src/routes/study/+page.svelte` (new) — same `GET
      /topics` + pill-picker pattern `/topics` (Knowledge Batch-06)
      already established, minus its "All" option (generation is always
      scoped to exactly one topic — `GenerateQuiz`/`GenerateFlashcards`
      both take a single `topic: str`, nothing for "All" to mean here).
      Two independent "Generate quiz" / "Generate flashcards" buttons,
      each disabled until a topic is selected, each with its own
      loading/error/result panel — same "each async thing owns its own
      state" pattern `/topics` uses for its topic list vs. fact list, so
      generating one never blocks or clobbers the other.
- [✅] Quiz results: each question renders collapsed by default with a
      per-question "Reveal answer" toggle (correct answer + distractors
      hidden until clicked) — a small UX call beyond just wiring the
      endpoint, since a quiz that shows every answer immediately isn't
      useful as a quiz.
- [✅] Flashcard results: a grid of flip-on-click cards (front shown by
      default, click reveals `back`) rather than a static two-column
      list — closer to how a flashcard actually gets used.
- [✅] Both panels surface a `skipped` count inline, plus a shared
      "Skipped Facts" table underneath (content + reason, using a
      `SKIP_REASON_LABEL` map same as `/facts`' bulk-import summary) —
      same "the caller needs to see what was skipped, not just a
      smaller-than-expected result" reasoning the backend's own
      `SkippedFactResponseSchema` already carries through.
- [✅] `apps/web/src/lib/components/Nav.svelte` — new "Study" link in
      the sidebar's "Learn" group, right after "Browse topics".
- [✅] No new global CSS — `.question-card`/`.flashcard`/
      `.flashcard-grid` are component-scoped styles inside
      `+page.svelte` itself (Svelte's default), everything else
      (`.card`, `.topic-picker`/`.topic-pill`, `.btn`, `.alert`,
      `.table`, `.badge`) reused from `app.css` as-is.

**Deliberately not in this batch:** no persistence of which
answers/flashcards a learner has already seen or gotten right — that's
Learning Domain territory (progress tracking), not this batch's job.
No "regenerate"/history of past quizzes — `POST /assessments/quiz`
always generates a fresh one; nothing reads a previously generated Quiz
back yet (Batch-02's repositories still have no `find_*` method).

**Current task:** Assessment Batch-04 implemented, awaiting Prashant's
manual click-through (a real LLM key is needed to see actual generated
questions — under the dev `.env`'s `SKIP_LLM_CALLS` setting, every Fact
will show as skipped, same as Batch-03's own HTTP test).
**Next task (superseded, 2026-08-14):** caching/no-LLM fallback shipped
as Batch-05 — see that section below, after Batch A.

## Batch A — count parameter (max_count on quiz/flashcard generation)

**Goal:** first of four batches (A, B, C, E — D deferred to project end)
scoped out of the design discussion following Prashant's review of the
`/study` page. Replaces Batch-01's uncapped "one question/card per
Fact" default with a student-chosen `max_count`.

**Design, confirmed with Prashant via AskUserQuestion:** over-requesting
(more than the topic has Facts) caps silently to what's available,
rather than erroring — `available_count` on the result tells the
caller how many actually existed. Under-requesting takes a **random**
sample of the topic's Facts, not the first N — so generating twice on
the same topic surfaces different questions/cards.

**Built:**
- [✅] `GenerateQuizRequest`/`GenerateFlashcardsRequest` gain
      `max_count: int` (required, no default — same explicitness
      `topic` already has). `execute()` guards `max_count < 1` with a
      plain `ValueError` (the real boundary is `GenerateForTopic
      RequestSchema`'s `Field(ge=1)` at HTTP; the use-case-level guard
      exists for direct callers, e.g. tests).
- [✅] `random.sample(facts, max_count)` when the topic has more Facts
      than requested; otherwise every available Fact is used, same as
      Batch-01. `GenerateQuizResult`/`GenerateFlashcardsResult` both
      gain `available_count: int`.
- [✅] `apps/api/schemas/assessment.py` — `max_count` added to
      `GenerateForTopicRequestSchema`; `available_count` added to both
      response schemas.
- [✅] `apps/api/routers/assessment.py` — threads `request.max_count`
      through to both use cases.
- [✅] `/study` GUI — a "How many?" number input (default 5, min 1)
      shared by both Generate buttons, disabled until valid; an inline
      notice when `available_count < maxCount` ("Only N facts
      available for this topic — generated as many as possible").
- [✅] Tests: new cases for capping, random-sampling to exactly
      `max_count`, and the `ValueError`/422 guard, at both the use-case
      and HTTP layers.

**Deliberately not in this batch:** no persistence of the student's
chosen count, no per-student default. Batch D (Admin Analytics) stays
deferred to the end of the project, per Prashant's call.

## Batch-05 — cache generated questions + no-LLM fallback (ADR-011 points 1-2)

**Goal:** the one piece of cross-talk between Fact/Topic and
Document/Chunk that belongs to *this* vertical (ADR-011 points 3-5
belong to Document/Chunk, deferred to a future session). Two related
but separable things: reuse an already-phrased question/front instead
of re-calling the LLM for a Fact that's been seen before, and degrade
gracefully instead of skipping a Fact outright when the LLM is
unavailable.

**Design, confirmed with Prashant 2026-08-14** (discussed before any
code, per this project's standing rule): caching splits asymmetrically
because Quiz and Flashcard already have asymmetric shapes in this
domain (see `Quiz`'s own docstring). Flashcard is already one-Fact-
per-aggregate, but reusing the *main* `FlashcardRepository` for cache
lookups would let a fallback-produced Flashcard's low-quality content
get treated as "the real cached answer" for future generations — so
both Quiz and Flashcard instead get their own small, dedicated
memoization tables (`cached_quiz_questions`, `cached_flashcard_fronts`),
neither of which is ever written to by a fallback path. Quiz's own
`questions` stay embedded JSON, unchanged — the cache is a side table,
not a normalization of `Quiz`'s existing schema.

No-LLM fallback triggers only on `LLMProviderError` (unavailable/quota)
and only after a cache miss — `MalformedLLMResponseError` still skips
the Fact unchanged, since a template wouldn't fix a real parsing bug.
Two explicit calls confirmed via AskUserQuestion:
- **Flashcard fallback** follows ADR-011's own literal example —
  `front = "True or False: <fact.content>"`, `back = "True"` — a
  confirmed, scoped exception to `Flashcard.create()`'s usual
  `back == fact.content` invariant, only in this one degraded path.
- **Quiz fallback** keeps `QuizQuestion`'s existing 4-option shape
  (`correct_answer` stays `fact.content`, invariant untouched) with
  generic, deliberately-not-plausible placeholder distractors, since
  there's no LLM available to invent believable wrong answers.

**Built:**
- [✅] Domain layer — `CachedQuizQuestion`/`CachedFlashcardFront`
      aggregates (no domain event; a cache write isn't business-
      meaningful), their `Id` value objects, exceptions, and
      `CachedQuizQuestionRepository`/`CachedFlashcardFrontRepository`
      ports (`find_by_source_fact_id`/`save`, both present from this
      first batch since the lookup is the whole point).
- [✅] Domain tests — value object, aggregate, and repository-contract
      tests for both, plus in-memory fakes, same conventions every
      other aggregate in this domain follows.
- [✅] Infra layer — `CachedQuizQuestionModel`/`CachedFlashcardFrontModel`
      (both `source_fact_id` unique-indexed — one cache entry per Fact
      is a real schema-level invariant here, not just a query pattern),
      mappers, `SqlAlchemyCachedQuizQuestionRepository`/
      `SqlAlchemyCachedFlashcardFrontRepository`, migration `0008`.
      Integration tests included (skip-if-Postgres-unreachable, same
      pattern every other adapter test follows), including a
      duplicate-`source_fact_id`-fails-to-insert case.
- [✅] `GenerateQuiz`/`GenerateFlashcards` — per Fact: check cache →
      reuse on hit; on miss, call the LLM, use the result, and cache it
      on success; on `LLMProviderError`, build a fallback
      question/flashcard instead of skipping (never cached); on
      `MalformedLLMResponseError`, skip as before. Both use cases now
      take the new cache repository as a constructor-injected port.
      `GenerateQuizResult`/`GenerateFlashcardsResult` gain
      `cached_count`/`fallback_count`, same caller-visibility reasoning
      `available_count` (Batch A) established. `SkipReason` narrowed to
      `Literal["malformed_response"]` in both modules —
      `"llm_provider_error"` is no longer a possible skip reason now
      that it produces a fallback instead.
- [✅] `apps/assessment/composition.py` — wires the two new SQL
      repositories alongside the existing ones, same `Session`.
- [✅] `apps/api/schemas/assessment.py` — `cached_count`/`fallback_count`
      added to both response schemas.
- [✅] Use-case-level tests updated for the new behavior — notably,
      the old "every Fact fails generation via `LLMProviderError`"
      tests for both use cases changed meaning (they now assert a
      fallback question/flashcard is produced, not a skip/empty
      result) — plus new tests for cache-hit reuse (asserting the fake
      LLM client's `prompts_received` stayed empty, not just that the
      result "looked" reused), cache-write-on-success,
      fallback-not-cached, and malformed-response-still-skips.

**Deliberately not in this batch:**
- No GUI surfacing of `cached_count`/`fallback_count` on `/study` yet
  — `available_count`'s existing notice pattern is the natural place
  to extend, left as a follow-up rather than done reflexively here.
- No cache invalidation/expiry — a cached question is reused forever
  once written; revisit if a Fact's content is ever edited after
  Facts support editing (they don't yet).
- Groq model migration (see "Session 1" note above) shipped alongside
  this batch, same session, but is a fully separate concern — see its
  own entry above.

**Next task:** Session 2 — Document/Chunk vertical design discussion,
then Batch-07 (promote-to-Fact), then the real chatbox document
upload + query feature. See the "Pending / Next Steps" section near
the top of this file for the full three-session plan.

---

# Milestone 11 - Analytics Domain

## Batch-01 — QuizAttempt aggregate + record/list use cases

**Goal:** Analytics's first batch. Sparked by Prashant reviewing the
working `/study` quiz UI and asking why there was no clickable
multiple-choice, no immediate feedback, and — the part that mattered
architecturally — no progress bar or record of what a learner had done.
Clarified through a few rounds of questions: feedback should be
immediate per question (client-side, GUI concern, not this batch's
job); progress should be shown to the learner **and** recorded for
Admin; and the domain that owns recording an attempt is **Analytics**,
not Assessment (despite Assessment's own Domain Model entry listing
"Scoring") — confirmed against `docs/architecture/domains/Domain
Model.md`'s own "Analytics Domain" entry ("Owns: Reports, Dashboards,
Learning metrics, Usage insights") and `Business Capability Map.md`
("Progress reporting"), so this is a catalogued bounded context, not an
invented one. Diverges from `Domain Interactions.md`'s Example 2 sketch
("Assessment → Learning → Analytics") since the Learning Domain doesn't
exist yet — Analytics takes the reporting role directly for now.

**Design:**
- **`QuizAttempt` aggregate — deliberately small.** One record per
  completed quiz: `learner_id`, `quiz_id`, `topic`, `total_questions`,
  `correct_count`, `completed_at`. No per-question answer breakdown —
  the learner already gets immediate right/wrong feedback client-side
  at attempt time (once the GUI is redesigned); this aggregate exists
  purely for later reporting (score history), not to replay an attempt
  question-by-question. `score_percentage` is computed, not stored —
  always derivable from `correct_count`/`total_questions`, so storing
  it separately would just be a value that could drift from its source.
- **Opaque references, same boundary as `Flashcard.source_fact_id`.**
  `learner_id`/`quiz_id` are plain `str`, not `IdentityId`/`QuizId` —
  Analytics has no dependency on Identity's or Assessment's domain
  layers.
- **`QuizAttemptRepository` — three methods from day one**, not just
  `save` the way Assessment's Batch-01 ports started. Unlike
  Quiz/Flashcard (nothing read one back in their first batch),
  reporting is this domain's whole point from batch one: a learner
  viewing their own history (`find_by_learner`) and an Admin viewing
  everyone's (`find_all`) are both real, immediate use cases.

**Built:**
- [✅] `domains/analytics/src/` — full domain scaffold: `QuizAttemptId`
      value object (UUID wrapper, same shape as every other domain's
      own Id); `AnalyticsDomainError` base plus `InvalidQuizAttemptIdError`
      and `InvalidQuizAttemptError` (raised when `total_questions < 1`
      or `correct_count` falls outside `[0, total_questions]`);
      `QuizAttemptRecorded` domain event (same accumulate-then-drain
      `pull_domain_events()` pattern as every other aggregate);
      `QuizAttempt` aggregate; `QuizAttemptRepository` port.
- [✅] `apps/analytics/use_cases/record_quiz_attempt.py` —
      `RecordQuizAttempt`: takes an already-graded attempt's raw
      numbers and persists it. Does not grade anything itself — the
      caller (the `/study` GUI, once redesigned) already knows the
      score from running the interactive quiz client-side, same
      "immediate per-question feedback" decision.
- [✅] `apps/analytics/use_cases/list_my_quiz_attempts.py` —
      `ListMyQuizAttempts`: scoped to one `learner_id` supplied by the
      caller — the future HTTP layer will pass the calling identity's
      own id, never an arbitrary one.
- [✅] `apps/analytics/use_cases/list_all_quiz_attempts.py` —
      `ListAllQuizAttempts`: no request object (nothing to scope by),
      returns every attempt. Access control (Admin-only) is deliberately
      left as an HTTP-layer concern, same as every other Admin-only
      endpoint in this codebase — the use case itself has no notion of
      "who is allowed to call it."
- [✅] Tests: full domain-layer coverage
      (`test_quiz_attempt_creation.py`, `test_quiz_attempt_id.py`,
      `test_quiz_attempt_repository_contract.py` against
      `InMemoryQuizAttemptRepository`) plus end-to-end tests for all
      three use cases wired against the same in-memory fake.

**Deliberately not in this batch:** no persistence (SQLAlchemy model/
migration), no HTTP endpoints, no GUI, no redesigned interactive quiz
UI — same "one batch, one real slice" discipline every prior domain's
first batch has followed. All in-memory only, per Prashant's confirmed
"Split into batches" sequencing.

**Current task:** Analytics Batch-01 implemented, checked in by
Prashant. Batch A (Assessment's `max_count`, see above) also done.
**Next task:** superseded by the concrete Batch B/C/E plan below —
picking up here tomorrow (2026-08-14). Batch D (Admin Analytics tab)
stays deferred to the end of the project, per Prashant's call.

---

## Resume plan for 2026-08-14 — Batch B, then C, then E

**Why we stopped:** Prashant flagged the `/study` quiz is still just
"reveal the answer," not an actual multiple-choice quiz — no clickable
options, no submit button, no scoring. That's Batch B's whole job.
Session paused here on Prashant's own call (approaching the credit
limit), before any Batch B code was written. Nothing below is built
yet — this is the plan to execute tomorrow, in order.

### Batch B — interactive scored quiz + attempt submission

This batch got bigger than originally scoped: it also needs to fold in
what was going to be Analytics "Batch-02" (real persistence) and
"Batch-03" (HTTP endpoints), because the GUI can't durably record an
attempt against an in-memory-only repository that resets on every
server restart.

1. **Analytics persistence** (mirrors Assessment Batch-02 exactly):
   `infrastructure/persistence/models/quiz_attempt_model.py`
   (`QuizAttemptModel`: id, learner_id indexed, quiz_id, topic indexed,
   total_questions, correct_count, completed_at), a
   `quiz_attempt_mapper.py` (`to_model`/`to_domain`), a
   `SqlAlchemyQuizAttemptRepository` (needs `save`, `find_by_learner`,
   `find_all` — all three, since the port already declares all three),
   a hand-written Alembic migration, and `apps/analytics/composition.py`
   (`build_record_quiz_attempt`, `build_list_my_quiz_attempts`,
   `build_list_all_quiz_attempts` — the last one built now even though
   its HTTP endpoint is Batch D's job, same as `find_all` already exists
   on the repository from Batch-01).
2. **Domain addition:** `QuizAttempt` gains a `passed` property —
   `score_percentage >= 80` (Prashant's confirmed threshold). Small,
   additive, doesn't touch `create()`/`__init__`.
3. **HTTP:** `apps/api/schemas/analytics.py`
   (`RecordQuizAttemptRequestSchema`: `quiz_id`, `topic`,
   `total_questions`, `correct_count` — **`learner_id` is never in the
   request body**, it comes from `get_current_identity`, same trust
   boundary every other authenticated endpoint uses; a client must never
   be able to record an attempt as someone else). `POST
   /analytics/quiz-attempts` → 201, open to any authenticated identity
   (same "learner-facing action" rule Assessment's endpoints use).
   Register `AnalyticsDomainError` → `InvalidQuizAttemptError` (422) in
   `errors.py`/`main.py`, same pattern as Assessment's own handler.
4. **Docker gap, remember this:** the moment `apps/api` imports
   `apps.analytics`, add `apps/analytics/` (and `domains/analytics/` if
   not already covered by a wildcard) to both `Dockerfile.api`'s COPY
   list and `docker-compose.override.yml`'s `volumes:` list — this
   exact gap has now bitten Knowledge, AI Intelligence, and Assessment;
   don't let Analytics be the fourth.
5. **GUI redesign of the quiz panel** (`/study/+page.svelte`) — the
   actual bug Prashant is looking at right now:
   - Each question's four options (`correct_answer` + 3 `distractors`,
     **shuffled together** so the correct one isn't always last) render
     as clickable buttons/radio options, not a static reveal.
   - **Open call for tomorrow morning, not yet decided:** one question
     at a time with a "Next" button and a "Question X of N" progress
     bar (the originally-proposed design), vs. keeping today's
     all-questions-in-a-list layout but adding a per-question Submit +
     immediate feedback to each card (smaller diff from what exists).
     Recommend the second option to keep this batch's GUI change
     smaller, but it's Prashant's call — ask first thing tomorrow rather
     than assuming.
   - Immediate per-question feedback on submit (green/correct,
     red/incorrect + reveal the right answer), per the already-confirmed
     design decision from the original discussion.
   - Running score tracked client-side (`correctCount` state).
   - On quiz completion, `POST /analytics/quiz-attempts` with
     `{ quiz_id, topic, total_questions, correct_count }`, then show an
     end-of-quiz summary (score, `passed`/`failed`).

### Batch C — Student Progress tab

New `apps/analytics` use case (e.g. `GetMyProgressByTopic`) that groups
`find_by_learner`'s results by `topic`: attempted count, passed count,
failed count per topic — computed live off the repository each call, no
caching layer exists so reselecting a topic always reflects the latest
attempts. `GET /analytics/quiz-attempts/me/progress` endpoint + a new
Progress tab/page in the GUI.

### Batch E — Study tab role gating

Small, can be done any time after Batch B (no dependency): gate the
Study link in `Nav.svelte` (currently shown to *any* logged-in user)
and the `/study` page's own guard on `identity.roles.includes
('Student')`, mirroring the existing `roles.includes('Admin')` check
already in `Nav.svelte`. Confirmed: self-registration already defaults
new identities to `Student`, so this only changes behavior for an Admin
who was never also given the Student role.

**Suggested order tomorrow:** Batch B first (it's the one Prashant is
actively blocked on and the one C depends on for real data), settle the
one-at-a-time-vs-list open call at the start, then C, then E.

---

## Batch B — interactive scored quiz + attempt submission (done, 2026-08-14)

**Design confirmed via AskUserQuestion:** one question at a time, with
a Next button and a "Question X of N" progress bar — the bigger of the
two options from the plan above, not the smaller list-with-per-card-
submit alternative.

**Built:**
- [✅] `QuizAttempt.passed` — `score_percentage >= 80` (module constant
      `_PASS_THRESHOLD`), computed like `score_percentage` itself.
- [✅] Analytics persistence: `QuizAttemptModel` (`learner_id`/`topic`
      indexed, `quiz_id` not — same "index what's actually queried"
      discipline as every other model), `quiz_attempt_mapper.py`,
      `SqlAlchemyQuizAttemptRepository` (all three port methods — this
      domain never had a `save`-only phase, see Batch-01's own
      docstring), migration `0007_create_quiz_attempts_table.py`.
- [✅] `apps/analytics/composition.py` — `build_record_quiz_attempt`,
      `build_list_my_quiz_attempts`, and `build_list_all_quiz_attempts`
      (the last one wired now even though Batch D — its only caller —
      is deferred; costs nothing once the repository exists). No
      cross-domain reach into Knowledge/AI Intelligence/Identity — this
      composition root only ever touches its own repository.
- [✅] `POST /analytics/quiz-attempts` — 201, open to any authenticated
      identity. `learner_id` is never read from the request body, only
      from `get_current_identity` — a client cannot record an attempt
      as someone else. `InvalidQuizAttemptError`/`InvalidQuizAttemptIdError`
      mapped to 422 in `errors.py`, registered in `main.py`.
- [✅] Docker: `apps/analytics/` added to `Dockerfile.api`'s COPY list
      and `docker-compose.override.yml`'s `volumes:` — `domains/analytics/`
      needed no separate line, the whole `domains/` folder is already
      mounted/copied as one unit.
- [✅] `/study` GUI — the actual bug Prashant reported: quiz questions
      now render one at a time, each with its four options (correct
      answer + distractors) shuffled together into clickable buttons, a
      Submit button, immediate correct/incorrect feedback with the
      right answer highlighted, a running score, a "Question X of N"
      progress bar, and a Next/Finish-quiz button. Finishing the last
      question POSTs the attempt to `/analytics/quiz-attempts` and shows
      an end-of-quiz summary (score, Passed/Not passed badge).
- [✅] Tests: `QuizAttempt.passed` domain tests (at/above/below the 80%
      threshold), `SqlAlchemyQuizAttemptRepository` integration tests
      (round-trip, no-duplicate-on-resave, `find_by_learner`/`find_all`
      scoping), `POST /analytics/quiz-attempts` HTTP tests (401, 201
      with correct `score_percentage`/`passed`, 422 on
      `correct_count > total_questions`, 422 on empty topic).
      `apps/api/tests/conftest.py`'s teardown now also clears
      `QuizAttemptModel`.

**Deliberately not in this batch:** no `GET /analytics/quiz-attempts/me`
(Batch C's job — needs a per-topic rollup, not a raw list), no Admin
endpoint (Batch D, deferred to project end), no per-question answer
review after the quiz ends (the aggregate never stored per-question
detail — see `QuizAttempt`'s own docstring).

**Current task:** Batch B implemented, checked in by Prashant.
**Next task:** superseded by Batch C below, then Batch E.

---

## Batch C — Student Progress tab (2026-08-14)

**Built:**
- [✅] `apps/analytics/use_cases/get_my_progress_by_topic.py` —
      `GetMyProgressByTopic`: groups a learner's own `find_by_learner`
      results by `topic` into attempted/passed/failed counts
      (`passed`/`failed` read off `QuizAttempt.passed`, Batch B's 80%
      rule — not recomputed here). Optional `topic` filter scopes to
      one topic, still returned as a `topics` list (0 or 1 entries) —
      same response shape whether filtered or not, simpler for the HTTP
      schema and GUI than two different shapes. No caching layer
      anywhere in this codebase, so every call is already live — this
      is what satisfies "refreshed if choose same topic" without any
      special-case code.
- [✅] `apps/analytics/composition.py` — `build_get_my_progress_by_topic`.
- [✅] `GET /analytics/quiz-attempts/me/progress?topic=<optional>` —
      always scoped to the caller's own `learner_id` (`get_current_identity`),
      same trust boundary `POST /analytics/quiz-attempts` already keeps.
- [✅] `/progress` GUI page (new) — same `GET /topics` + pill-picker
      pattern `/study`/`/topics` use, but with an "All topics" pill
      added back (unlike `/study`, seeing every topic's progress at
      once is the natural default here). Table: Topic / Attempted /
      Passed / Failed. **Deliberately does not early-return when the
      clicked topic pill is already selected** — re-clicking the same
      topic still re-fetches, the literal behavior Prashant asked for.
      `Nav.svelte` gets a new "My Progress" link in the "Learn" group,
      right after "Study".
- [✅] Tests: `GetMyProgressByTopic` use-case tests (grouping, per-learner
      isolation, empty state, topic filter with/without matches), HTTP
      tests for the new endpoint (401, empty topics, grouped counts,
      `?topic=` scoping, cross-student isolation).

**Deliberately not in this batch:** no chart/visualization, just a
table — nothing asked for one yet. No caching/memoization of the
progress query — see above, that's the point, not a gap.

**Current task:** Batch C implemented, checked in by Prashant (the
"Could not save/load" errors he hit afterward turned out to be Batch
B's migration never having been run — `alembic upgrade head` fixed it;
no code changes needed).
**Next task:** superseded by Batch E below.

---

## Batch E — Study tab role gating (2026-08-14)

**Built:**
- [✅] `Nav.svelte` — "Study" and "My Progress" (Batch C's new link)
      both now render only when `identity.roles.includes('Student')`.
      "Browse topics" stays ungated — general content browsing, not a
      student-specific feature. Same conditional-rendering pattern the
      "Admin" group already used for `roles.includes('Admin')`.

**Deliberate scope call:** GUI-only — no server-side change.
`POST /assessments/quiz`/`/flashcards` and the `/analytics/*` endpoints
stay open to any authenticated identity (Assessment Batch-03's own
confirmed design: generating/tracking a quiz is a learner-facing
action, not something the backend restricts by role). This batch only
hides the nav links from an Admin-only account (e.g. the seeded admin
from `scripts/seed_admin.py`) — it does not add a page-level guard or
redirect on `/study`/`/progress` themselves, since `pending/+page.svelte`'s
own docstring already establishes this codebase's convention: client-side
gating is only added when it reacts to a *real* server-side rule (e.g.
a 403 from `require_admin`), never as a stand-alone check with nothing
behind it. If Prashant wants generation/progress-tracking actually
restricted to Student-role callers at the API layer, that's a separate,
new decision — not what was asked for here.

**Current task:** Batch E implemented, checked in by Prashant.
**Next task:** superseded by Batch D below.

---

## Batch D — Admin Analytics tab (2026-08-14)

**Goal:** the last of the five batches from the original design
discussion — "Admin have access to Analytics Domain and see the
progress," "entry of each student who attended the quiz... how much he
attended on each topic... accumulative based on student
commit/attended his quizzes" (Prashant, 2026-08-13/14). Deliberately
deferred until every other batch closed, per Prashant's own call.

**Design:** one row per (student, topic) — a flat table, not nested by
student, same reasoning `/progress`'s own table gives (both columns are
independently useful to scan/sort). "Accumulative" means exactly what
Batch C's own rollup already means, just across every student instead
of one: every attempt ever recorded for a (student, topic) pair folds
into one attempted/passed/failed count, not just the latest attempt.

**Built:**
- [✅] `apps/analytics/use_cases/get_all_students_progress.py` —
      `GetAllStudentsProgress`: groups `find_all()` by (learner_id,
      topic), then resolves each `learner_id` to a display email via
      Identity's own `ListAllIdentities` use case. **The first
      `apps/analytics` use case to reach into another domain's `apps/`
      layer** — constructor-injected, same "depend on the other
      domain's use case, never its repository directly" pattern
      `GenerateQuiz`/`GenerateFlashcards` already established for
      Knowledge/AI Intelligence. A `learner_id` with no matching
      Identity (e.g. deleted after attempting a quiz) falls back to the
      raw id rather than raising — `apps/analytics/__init__.py` and
      `composition.py` docstrings both updated to reflect this one
      exception to "Analytics never reaches into another domain."
- [✅] `apps/analytics/composition.py` — `build_get_all_students_progress`,
      wiring `SqlAlchemyQuizAttemptRepository` alongside Identity's own
      `apps.identity.composition.build_list_all_identities(session)`.
- [✅] `GET /analytics/students-progress` — `require_admin`-gated (403
      for an authenticated non-Admin, same as every other Admin-only
      endpoint), computed live, no caching.
- [✅] `/analytics` GUI page (new, Admin-only) — same no-client-side-
      role-check convention `/pending` established: the page just calls
      the endpoint and shows an in-page message on a real 403, rather
      than guessing at roles beforehand. Table: Student / Topic /
      Attempted / Passed / Failed. `Nav.svelte`'s "Admin" group gets a
      new "Analytics" link, after "Facts".
- [✅] Tests: `GetAllStudentsProgress` use-case tests (grouping by
      student+topic, multiple students producing multiple rows, the
      deleted-identity fallback, empty state) wired against both
      Analytics's and Identity's own in-memory fakes — the first
      `apps/analytics` test wiring a second domain's real use case,
      mirroring `apps/assessment`'s own cross-domain end-to-end tests.
      HTTP tests for the new endpoint (401, 403 for a non-Admin, 200
      with grouped counts for an Admin).

**Deliberately not in this batch:** no chart/visualization (table only,
same call `/progress` made). No pagination — not asked for, and this
project's scale doesn't need it yet. No filtering/sorting controls on
the table itself.

**Follow-up (2026-08-14):** Prashant reviewed the Analytics table and
asked for the flat (student, topic) rows to be grouped by student, with
a +/- toggle to expand/collapse each student's topics. Pure client-side
change in `/analytics/+page.svelte` — no backend/schema change, the API
still returns the same flat list; the page now regroups it into
`StudentGroup`s (via `$derived.by`) and renders one summary row per
student (email, topic count, totals) with its topic rows hidden behind
`expandedStudents` (a `SvelteSet`, same reactivity reasoning `/study`'s
own `flippedFlashcards` already established), collapsed by default.

**Current task:** Batch D implemented and refined per Prashant's
feedback, not yet re-verified by him. All five batches from the
original design discussion (A, B, C, D, E) are now complete.