"""Synchronous SQLAlchemy 2.x engine, session factory, and DB dependency."""

from collections.abc import Generator
import logging
from typing import Any

from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


class Base(DeclarativeBase):
    """Base class for SplitMate SQLAlchemy models."""


_connect_args: dict[str, Any] = {}
if settings.database_url.startswith("postgresql"):
    if "sslmode=" not in settings.database_url:
        _connect_args["sslmode"] = settings.db_sslmode
    if "connect_timeout=" not in settings.database_url:
        _connect_args["connect_timeout"] = 5
elif settings.database_url.startswith("sqlite"):
    _connect_args["check_same_thread"] = False

engine = create_engine(
    settings.database_url,
    echo=settings.db_echo,
    pool_pre_ping=True,
    connect_args=_connect_args,
)

SessionLocal = sessionmaker(
    bind=engine,
    autocommit=False,
    autoflush=False,
    expire_on_commit=False,
)


def get_db() -> Generator[Session, None, None]:
    """Yield a synchronous database session and ensure cleanup."""
    db = SessionLocal()
    try:
        yield db
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def check_db_connection(db: Session) -> bool:
    """Check PostgreSQL connectivity with SELECT 1."""
    try:
        db.execute(text("SELECT 1"))
        return True
    except SQLAlchemyError as exc:
        logger.warning("Database connectivity check failed: %s", exc)
        return False
