from sqlmodel import Session, create_engine

if __package__ in (None, ""):  # direct run: python session.py (any cwd)
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from app.core.config import settings

connect_args = {"check_same_thread": False} if settings.DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(settings.DATABASE_URL, connect_args=connect_args, echo=False)


def get_session():
    with Session(engine) as session:
        yield session


def init_db() -> None:
    from app.database import models  # noqa: F401

    from sqlmodel import SQLModel

    SQLModel.metadata.create_all(engine)


if __name__ == "__main__":
    print(f"database engine OK — {settings.DATABASE_URL}")
