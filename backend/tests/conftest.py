import os
import sys

import pytest
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.pool import StaticPool

# Ensure backend directory is in python path
backend_path = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if backend_path not in sys.path:
    sys.path.insert(0, backend_path)

from app.db.base import Base  # noqa: E402


@pytest.fixture()
def engine():
    """A database with empty tables: SQLite, or Postgres if TEST_POSTGRES_URL is set."""
    postgres_url = os.environ.get("TEST_POSTGRES_URL")
    if postgres_url:
        engine = create_engine(postgres_url)
        # Every table is deleted after each test, so refuse a database that is in use
        assert not inspect(engine).get_table_names(), "TEST_POSTGRES_URL must point to an empty database"
        with engine.begin() as connection:
            connection.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
    else:
        engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(bind=engine)
    yield engine
    Base.metadata.drop_all(bind=engine)
    engine.dispose()
