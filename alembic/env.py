"""Alembic environment — wires migrations to the project's real config
and ORM metadata instead of anything hardcoded in alembic.ini.

Two things this deliberately reuses rather than reinvents:
- `infrastructure.config.get_settings().persistence.database_url` — the
  exact same URL every use case's composition root, every script, and
  every integration test already connects with. A migration running
  against a different database than the app would defeat the entire
  point of versioned migrations.
- `infrastructure.persistence.Base.metadata` — the same declarative Base
  every ORM model (today: just `IdentityModel`) registers against. Future
  domains' ORM models only need to import this same `Base` for Alembic to
  see them automatically; nothing here is Identity-specific.
"""

from __future__ import annotations

from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, pool

from infrastructure.config import get_settings
from infrastructure.persistence import Base

# Import every domain's ORM models here so Base.metadata knows about all
# of them before autogenerate compares against the database. Today
# that's just identity_model (imported transitively via
# infrastructure.persistence.Base import above, since
# infrastructure/persistence/__init__.py already imports IdentityModel).

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata

# Inject the real database URL from application settings rather than
# alembic.ini — see alembic.ini's comment for why.
config.set_main_option("sqlalchemy.url", get_settings().persistence.database_url)


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode — emits SQL, doesn't connect."""
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode — connects and applies directly."""
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
