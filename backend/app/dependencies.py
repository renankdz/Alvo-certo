from typing import Generator

from sqlalchemy.orm import Session

from backend.app.db import get_session_factory

SessionLocal = get_session_factory()


def get_db() -> Generator[Session, None, None]:
    """Yield a SQLAlchemy database session for request handling."""
    with SessionLocal() as session:
        try:
            yield session
        finally:
            session.close()
