import os
from pathlib import Path
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from .models import Base

# Default to backend/data/app.db relative to repository root
default_db_path = Path(__file__).resolve().parents[1] / "data" / "app.db"
DATABASE_URL = os.getenv("DATABASE_URL") or f"sqlite:///{default_db_path.as_posix()}"


def get_engine(echo: bool = False):
    return create_engine(DATABASE_URL, echo=echo, future=True)


def get_session_factory(engine=None):
    engine = engine or get_engine()
    return sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)


def create_tables(engine=None):
    engine = engine or get_engine()
    Base.metadata.create_all(bind=engine)


if __name__ == "__main__":
    print("Creating database tables using:", DATABASE_URL)
    create_tables(get_engine(echo=True))
