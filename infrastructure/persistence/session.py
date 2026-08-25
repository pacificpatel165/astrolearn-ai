from sqlalchemy.orm import Session, sessionmaker

from infrastructure.exceptions import PersistenceException

from .engine import get_engine

_session_factory: sessionmaker | None = None


def initialize_session_factory() -> None:
    global _session_factory

    if _session_factory is not None:
        return

    _session_factory = sessionmaker(
        bind=get_engine(),
        autoflush=False,
        autocommit=False,
        expire_on_commit=False,
    )


def get_session() -> Session:
    if _session_factory is None:
        raise PersistenceException("Session factory has not been initialized.")

    return _session_factory()
