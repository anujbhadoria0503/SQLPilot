import os
from pathlib import Path
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
# Set base project directory
BASE_DIR = Path(__file__).resolve().parents[2]
# Get database path for current session
def get_database_path(session_id: str | None = None):
    if session_id:
        session_dir = (
            BASE_DIR.parent
            / "master_agent"
            / "runtime"
            / "sessions"
            / session_id
        )
        session_dir.mkdir(
            parents=True,
            exist_ok=True,
        )
        return session_dir / "session.db"
    return BASE_DIR / "company.db"
# Get session ID from environment
SESSION_ID = os.getenv(
    "SQLPILOT_SESSION_ID"
)
# Get database path
DATABASE_PATH = get_database_path(
    SESSION_ID
)
# Create SQLite database URL
DATABASE_URL = (
    f"sqlite:///{DATABASE_PATH}"
)
# Create database engine
engine = create_engine(
    DATABASE_URL,
    connect_args={
        "check_same_thread": False
    },
)
# Create database session factory
SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
)
# Provide database session
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()