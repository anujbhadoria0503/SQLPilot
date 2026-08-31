from pathlib import Path
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
BASE_DIR = Path(__file__).resolve().parents[2]
DATABASE_PATH = BASE_DIR / "company.db"
DATABASE_URL = f"sqlite:///{DATABASE_PATH}"
engine = create_engine(
    DATABASE_URL,
    connect_args={
        "check_same_thread": False
    }
)
SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False
)
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
