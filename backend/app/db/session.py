"""Database session lifecycle for FastAPI and ETL scripts.

- :func:`get_db` yields a request-scoped session (caller must not commit).
- :func:`session_scope` commits on success and rolls back on error (for batch jobs).
"""

from __future__ import annotations

from collections.abc import Generator
from contextlib import contextmanager

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.database import create_engine_from_url, create_session_factory

_settings = get_settings()
engine = create_engine_from_url(_settings.database_url)
SessionLocal = create_session_factory(engine)


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency: one Session per request, always closed."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@contextmanager
def session_scope() -> Generator[Session, None, None]:
    """Context manager for scripts: commit on success, rollback on exception."""
    session = SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
