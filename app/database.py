"""Database engine and session setup.

The SQLite file path is resolved relative to this file's directory, not the
process's current working directory. A bare relative URL like
"sqlite:///accounts.db" silently creates a *different* (empty-looking)
database depending on where the app happens to be launched from -- exactly
the "my data just disappeared" pitfall this avoids.
"""
from pathlib import Path
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker, declarative_base

DB_PATH = Path(__file__).resolve().parent.parent / "accounts.db"
SQLALCHEMY_DATABASE_URL = f"sqlite:///{DB_PATH}"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    # FastAPI runs sync routes in a threadpool, so two near-simultaneous
    # requests can reach SQLite from different threads.
    connect_args={"check_same_thread": False},
)


@event.listens_for(engine, "connect")
def _set_sqlite_pragmas(dbapi_connection, connection_record):
    """Reduce SQLite locking friction for concurrent local requests.

    - WAL journal mode: readers no longer block a writer (and vice versa).
      It does NOT make writes concurrent -- writes are still serialized.
    - busy_timeout: the actual fix for "database is locked" -- makes a
      writer wait and retry for up to 5s instead of raising immediately
      when it collides with another in-flight write.

    KNOWN, CONSCIOUSLY-ACCEPTED RISK (flagged during /review's adversarial
    pass, 2026-08-29): the SQLite version bundled with this project's Python
    (3.40.1) has a real, publicly-disclosed WAL-reset data-corruption bug
    (all versions 3.7.0-3.51.2 affected, fixed in 3.44.6/3.50.7/3.51.3+;
    caused real Tailscale production outages). It requires two+ connections
    writing/checkpointing at the exact same instant to trigger -- rare for
    genuinely single-user local usage. Accepted rather than fixed for this
    learning project; see TODOS.md if this project's data durability ever
    needs to be trusted for real.
    """
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA journal_mode=WAL")
    cursor.execute("PRAGMA busy_timeout=5000")
    cursor.close()


SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def get_db():
    """FastAPI dependency: yields a request-scoped session, always closed."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
