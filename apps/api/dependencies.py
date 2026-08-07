"""FastAPI dependencies shared across routers.

Just one so far: a per-request SQLAlchemy Session. Every
SqlAlchemyIdentityRepository method that mutates data (save()) already
commits internally (see infrastructure/persistence/sqlalchemy_identity_repository.py),
so this dependency's only job is opening a Session for the request and
guaranteeing it gets closed afterward — there is no request-wide
transaction to commit or roll back here, that boundary already lives one
layer down, inside the repository.
"""

from __future__ import annotations

from collections.abc import Generator

from sqlalchemy.orm import Session

from infrastructure.persistence import get_session


def get_db_session() -> Generator[Session, None, None]:
    """Yield a Session scoped to one request, closing it afterward."""
    session = get_session()
    try:
        yield session
    finally:
        session.close()
