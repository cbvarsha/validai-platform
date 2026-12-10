"""Database setup. SQLite by default; DATABASE_URL env overrides to Postgres.

On Vercel serverless functions the filesystem is ephemeral and only /tmp is
writable, so when VERCEL=1 is set (Vercel sets it automatically) and no
DATABASE_URL is provided, the default SQLite file lives at /tmp/validai.db.
DATABASE_URL always wins when set.
"""
import os
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from .models import Base


def _default_database_url() -> str:
    if os.environ.get("VERCEL"):
        return "sqlite:////tmp/validai.db"
    return "sqlite:///./validai.db"


DATABASE_URL = os.environ.get("DATABASE_URL") or _default_database_url()

if DATABASE_URL.startswith("sqlite:///"):
    # Ensure the parent directory of a file-based SQLite DB exists
    # (e.g. /tmp on Vercel, or a custom path from DATABASE_URL).
    _db_path = DATABASE_URL[len("sqlite:///"):]
    if _db_path and _db_path != ":memory:":
        Path(_db_path).expanduser().parent.mkdir(parents=True, exist_ok=True)

_connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}

engine = create_engine(DATABASE_URL, connect_args=_connect_args)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    Base.metadata.create_all(bind=engine)
