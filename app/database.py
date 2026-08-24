"""SQLAlchemy database engine, session, and base model setup.

Supports SQLite out of the box (zero configuration, file-based) and
PostgreSQL in production by simply changing ``DATABASE_URL`` in the
``.env`` file. No application code needs to change between the two.
"""

from __future__ import annotations

from pathlib import Path
from typing import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import BASE_DIR, get_settings

settings = get_settings()


def _ensure_sqlite_directory(database_url: str) -> None:
    """Create the parent directory for a SQLite file if needed."""
    if not database_url.startswith("sqlite"):
        return
    # sqlite:///./data/ai_crm.db -> ./data/ai_crm.db
    path_part = database_url.split("///", 1)[-1]
    if path_part in (":memory:", ""):
        return
    db_path = Path(path_part)
    if not db_path.is_absolute():
        db_path = BASE_DIR / db_path
    db_path.parent.mkdir(parents=True, exist_ok=True)


_ensure_sqlite_directory(settings.database_url)

# SQLite requires this connect_arg when used with FastAPI's threaded
# request handling. PostgreSQL does not need any special connect args.
connect_args = {"check_same_thread": False} if settings.is_sqlite else {}

engine = create_engine(
    settings.database_url,
    connect_args=connect_args,
    pool_pre_ping=True,
    future=True,
)

SessionLocal = sessionmaker(
    bind=engine, autoflush=False, autocommit=False, future=True
)


class Base(DeclarativeBase):
    """Declarative base class for all ORM models."""

    pass


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency that yields a database session per request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """Create all database tables.

    In production, prefer Alembic migrations (see ``alembic/``). This
    helper is used for local development and for the test suite so the
    application is runnable with zero manual setup steps.
    """
    # Import models so they are registered on Base.metadata before
    # create_all is called.
    from app import models  # noqa: F401

    Base.metadata.create_all(bind=engine)
