"""Root pytest configuration — applies to every test module in the suite.

**Critical fix (Prashant, 2026-08-11): pytest was wiping the real dev
database.** `infrastructure/config/settings.py` hardcodes
`env_file=".env"` — there was never any wiring that made `.env.test`
(present in the repo, but empty) actually take effect. That meant every
integration test that touches Postgres (`apps/api/tests/conftest.py`,
`tests/infrastructure/persistence/test_sqlalchemy_*_repository.py`) was
connecting to the exact same database the real dev app uses
(`PERSISTENCE__DATABASE=astrolearn` from `.env`), not an isolated test
database. Several of those tests' teardown does
`db_session.query(IdentityModel/RoleModel/FactModel).delete()` — a
reasonable thing to do against disposable test data, but those rows
*were* the real seeded `admin@example.com`/student accounts and any
Facts added through the GUI. Every `pytest` run (including via
`uv run python -m scripts.verify`, which runs pytest as one of its
checks) deleted them.

Fix: point every test at a separate, disposable database
(`PERSISTENCE__DATABASE=astrolearn_test`, defined in `.env.test`)
instead of the real one, on the same Postgres server/credentials.
`.env.test`'s values are loaded as real OS environment variables here,
at collection time — before any test module's fixtures call
`get_settings()`.

**Second critical fix (Prashant, 2026-08-31): the fix above still let
`pytest` wipe the real dev database, when run inside the `api` Docker
container.** Originally this loop used `os.environ.setdefault(...)`,
reasoning that pydantic-settings' documented source precedence (init
kwargs > environment variables > `env_file`) meant a real env var set
here would override `.env`'s value, and `setdefault` would still let an
*intentional* override from an even earlier source (e.g. CI explicitly
exporting a value) win. That reasoning holds when `pytest` runs
directly on the host — there, `.env` is only ever read by
pydantic-settings itself at `Settings()` construction time, never
pre-loaded as real OS environment variables, so this loop's
`setdefault` calls are the first thing to actually set them.

Docker breaks that assumption. `docker-compose.yml`'s `api` service has
`env_file: [.env]`, which makes Compose inject every one of `.env`'s
keys — including `PERSISTENCE__DATABASE=astrolearn`, the *real*
database name — as genuine OS environment variables inside the
container, before Python (and therefore this file) ever runs.
`os.environ.setdefault("PERSISTENCE__DATABASE", "astrolearn_test")`
then silently does nothing, because the key is already present. Every
`docker compose exec api uv run pytest ...` run was therefore running
the full suite, teardown included, against the real `astrolearn`
database — confirmed the hard way on 2026-08-31, when Batch 19's
Integration endpoint tests wiped `identities` (and every other table
this suite's teardowns touch) for real.

Fixed two ways: (1) direct assignment instead of `setdefault` for every
`.env.test` key — this file's whole purpose is guaranteeing test
isolation, so it must always win, not just when nothing else already
claimed the key first; a real, deliberate CI override should be passed
as a `pytest` command-line option or a fixture, not by pre-setting an
env var this file can no longer be trusted to respect anyway. (2) A
loud, fail-fast assertion right after the override, so if this file is
ever bypassed or the test database name changes without updating both
places, `pytest` refuses to even collect a single test rather than
silently running against whatever database it resolved to.

**Third fix, same incident (2026-08-31): `.env` also hardcodes
`AI_PROVIDER__SKIP_LLM_CALLS=false`,** which the exact same Docker
`env_file` mechanism pre-sets as a real OS env var — meaning every
`docker compose exec api uv run pytest ...` run of the Assessment/AI
Intelligence tests was *also* silently calling the real Groq API
instead of `StubLLMClient`, for the identical reason the database
override failed (confirmed the hard way:
`test_skips_every_fact_under_the_stub_llm_client` came back with a real
generated flashcard instead of the expected empty list, even after the
direct-assignment fix above). `get_settings()` is `@lru_cache`d
(`infrastructure/config/loader.py`) — if anything in the import graph
calls it even once before this file's override loop runs, that stale,
pre-override `ApplicationSettings` instance is cached for the rest of
the process, and no later `os.environ` change can undo it. Calling
`get_settings.cache_clear()` right after the override loop, below,
guarantees a fresh read no matter what already happened to the cache —
cheap, and correct regardless of whether that's the actual mechanism at
play here or something else entirely.

**One-time setup required before running the suite** (the database
itself isn't created automatically — nothing here runs DDL):
    docker exec -it astrolearn-postgres psql -U postgres -c \
        "CREATE DATABASE astrolearn_test;"
Each test module's own `engine` fixture already builds its schema via
`Base.metadata.create_all()` (Batch-18's deliberate choice, see those
fixtures' own docstrings) — an empty `astrolearn_test` database is all
this needs; no Alembic migration required against it.
"""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import dotenv_values

from infrastructure.config import get_settings

_TEST_ENV_PATH = Path(__file__).parent / ".env.test"
_EXPECTED_TEST_DATABASE = "astrolearn_test"

for _key, _value in dotenv_values(_TEST_ENV_PATH).items():
    if _value is not None:
        # Direct assignment, not setdefault — see this file's own
        # docstring (2026-08-31 fix) for why setdefault silently failed
        # to protect the real database when pytest ran inside Docker.
        os.environ[_key] = _value

# Bust get_settings()'s @lru_cache in case anything already called it
# (and therefore cached a stale, pre-override ApplicationSettings) before
# this file's override loop ran — see the third fix above.
get_settings.cache_clear()

# Fail loudly, before a single test runs, if the override above somehow
# didn't stick — the alternative is pytest quietly running (and its
# teardowns quietly deleting rows, or quietly burning real Groq quota)
# against whatever actually resolved, which is exactly the failure mode
# this file exists to rule out entirely, not just make less likely.
#
# Deliberately asserts against `get_settings()`'s *resolved* values, not
# just `os.environ` — checking the raw env var only proves this file set
# the string correctly, not that pydantic-settings actually parsed it
# into the nested settings object every real code path reads. An
# earlier version of this file's safety net checked `os.environ` only,
# which passed even while `test_skips_every_fact_under_the_stub_llm_client`
# kept getting a real Groq answer — proof that "the env var is set
# correctly" and "get_settings() resolved it correctly" are two
# different claims, and only the second one actually matters.
_settings = get_settings()

if _settings.persistence.database != _EXPECTED_TEST_DATABASE:
    raise RuntimeError(
        f"Refusing to run the test suite: get_settings().persistence.database "
        f"resolved to {_settings.persistence.database!r}, not the expected "
        f"test database {_EXPECTED_TEST_DATABASE!r}. Running tests against "
        f"the wrong database can delete real data — see this file's own "
        f"docstring."
    )

if not _settings.ai_provider.skip_llm_calls:
    raise RuntimeError(
        "Refusing to run the test suite: "
        "get_settings().ai_provider.skip_llm_calls resolved to False. "
        "Running tests against a real LLM provider can burn real API "
        "quota — see this file's own docstring."
    )
