from sqlmodel import Session, create_engine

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
