from __future__ import annotations

import os
import time
from contextlib import contextmanager

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker


DEFAULT_DATABASE_URL = "postgresql+psycopg://postgres:postgres@localhost:5432/llm_orchestrator"


class Base(DeclarativeBase):
    pass


DATABASE_URL = os.getenv("DATABASE_URL", DEFAULT_DATABASE_URL)

engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,
)

SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
    expire_on_commit=False,
)


@contextmanager
def get_session() -> Session:
    session = SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def init_database(max_attempts: int = 20, delay_seconds: int = 2) -> None:
    # Import models lazily so Base has all metadata before create_all runs.
    import data.db_models  # noqa: F401

    last_error = None
    for attempt in range(1, max_attempts + 1):
        try:
            Base.metadata.create_all(bind=engine)
            return
        except Exception as exc:
            last_error = exc
            if attempt == max_attempts:
                break
            time.sleep(delay_seconds)
    raise RuntimeError(f"Failed to initialize database after {max_attempts} attempts: {last_error}") from last_error
