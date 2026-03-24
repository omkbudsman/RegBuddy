"""SQLAlchemy engine and session factory construction.

This module keeps engine/session wiring separate from FastAPI request-scoped
``get_db`` helpers in :mod:`app.db.session`.
"""

from __future__ import annotations

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker


def create_engine_from_url(database_url: str, *, echo: bool = False) -> Engine:
    """Build a PostgreSQL SQLAlchemy engine with sane defaults for API + ETL."""
    return create_engine(
        database_url,
        pool_pre_ping=True,
        echo=echo,
    )


def create_session_factory(engine: Engine) -> sessionmaker[Session]:
    """Return a session factory bound to *engine*."""
    return sessionmaker(autocommit=False, autoflush=False, bind=engine)
