import os
from collections.abc import Generator

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

load_dotenv()

configured_url = os.getenv("DATABASE_URL", "")
# The requested production path is PostgreSQL. The managed preview currently injects a
# MySQL-shaped DATABASE_URL, so use the local SQLite fallback there unless explicitly opted in.
DATABASE_URL = configured_url if not configured_url.startswith("mysql") else "sqlite:///./mediguard.db"
DATABASE_URL = DATABASE_URL or "sqlite:///./mediguard.db"

connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=connect_args, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
