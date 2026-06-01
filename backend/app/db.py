from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.app.config import settings
from .models import Base

DATABASE_URL = settings.database_url


def get_engine(echo: bool = False):
    connect_args = {}
    if settings.database_url.startswith("sqlite"):
        connect_args = {"check_same_thread": False}

    return create_engine(
        settings.database_url,
        echo=echo,
        future=True,
        connect_args=connect_args,
    )


def get_session_factory(engine=None):
    engine = engine or get_engine()
    return sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)


def create_tables(engine=None):
    engine = engine or get_engine()
    Base.metadata.create_all(bind=engine)


if __name__ == "__main__":
    print("Creating database tables using:", settings.database_url)
    create_tables(get_engine(echo=True))
