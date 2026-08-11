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
`get_settings()`. Pydantic-settings' documented source precedence is
init kwargs > environment variables > the `env_file` — so a real env
var set here overrides the same key's value from `.env`, with zero
changes needed to `settings.py` or any individual test file.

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

_TEST_ENV_PATH = Path(__file__).parent / ".env.test"

for _key, _value in dotenv_values(_TEST_ENV_PATH).items():
    if _value is not None:
        # setdefault, not direct assignment: a real env var the caller
        # already set (e.g. in CI) should still win over this file.
        os.environ.setdefault(_key, _value)
