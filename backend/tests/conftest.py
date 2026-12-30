from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine, make_url
from sqlalchemy.orm import Session, sessionmaker

import app.models  # noqa: F401
from app.config import settings
from app.db import Base, create_db_engine, get_db
from app.main import app as fastapi_app
from app.seed.seed import seed


def _get_test_engine() -> Engine:
    if settings.database_url.startswith("postgresql"):
        admin_url = make_url(settings.database_url)
        test_db_name = f"{admin_url.database}_test"
        test_url = admin_url.set(database=test_db_name)

        admin_engine = create_engine(admin_url, isolation_level="AUTOCOMMIT")
        try:
            with admin_engine.connect() as conn:
                exists = conn.execute(
                    text("SELECT 1 FROM pg_database WHERE datname = :name"),
                    {"name": test_db_name},
                ).scalar()
                if not exists:
                    conn.execute(text(f'CREATE DATABASE "{test_db_name}"'))
        finally:
            admin_engine.dispose()

        return create_db_engine(test_url.render_as_string(hide_password=False))

    return create_db_engine("sqlite:///:memory:")


@pytest.fixture()
def fresh_db() -> Generator[Session, None, None]:
    """Provide an empty, freshly created database session on the test DB."""
    engine = _get_test_engine()
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    with TestingSession() as db:
        yield db
    engine.dispose()


@pytest.fixture(scope="module")
def seeded_engine() -> Generator[Engine, None, None]:
    """Provide a seeded test database engine, isolated from the demo DB."""
    engine = _get_test_engine()
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    with TestingSession() as db:
        seed(db)
    yield engine
    engine.dispose()


@pytest.fixture()
def db_session(seeded_engine: Engine) -> Generator[Session, None, None]:
    TestingSession = sessionmaker(bind=seeded_engine, autoflush=False, autocommit=False)
    with TestingSession() as db:
        yield db


@pytest.fixture()
def client(db_session: Session) -> Generator[TestClient, None, None]:
    def _override_get_db() -> Generator[Session, None, None]:
        yield db_session

    fastapi_app.dependency_overrides[get_db] = _override_get_db
    with TestClient(fastapi_app) as c:
        yield c
    fastapi_app.dependency_overrides.clear()
