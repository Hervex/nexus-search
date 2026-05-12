"""Database setup — SQLAlchemy engine, session factory, and utilities."""

import secrets

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker, Session

from nexus.config import settings


class Base(DeclarativeBase):
    """Base class for all ORM models."""
    pass


engine = create_engine(
    settings.DATABASE_URL,
    connect_args={"check_same_thread": False} if "sqlite" in settings.DATABASE_URL else {},
    echo=False,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db():
    """FastAPI dependency that yields a database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """Create all tables defined by ORM models."""
    import nexus.core.models  # noqa: F401 — ensure models are registered
    Base.metadata.create_all(bind=engine)


def generate_api_key() -> str:
    """Generate a cryptographically secure API key."""
    return secrets.token_hex(32)
