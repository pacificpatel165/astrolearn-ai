from sqlalchemy import Engine, create_engine

from .exceptions import DatabaseInitializationError

_engine: Engine | None = None


def initialize_engine(database_url: str) -> None:
    global _engine

    if _engine is not None:
        return

    _engine = create_engine(
        database_url,
        echo=False,
        future=True,
        pool_pre_ping=True,
    )


def get_engine() -> Engine:
    if _engine is None:
        raise DatabaseInitializationError("Database engine is not initialized.")

    return _engine


def shutdown_engine() -> None:
    global _engine

    if _engine is not None:
        _engine.dispose()
        _engine = None
