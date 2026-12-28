"""Postgres checks that need no Postgres server."""

import io
from pathlib import Path

from alembic import command
from alembic.config import Config
from app.config import Settings, settings
from sqlalchemy import create_engine

POSTGRES_URL = Settings.model_fields["DATABASE_URL"].default


def test_the_driver_for_the_default_postgres_url_is_installed():
    # Creating an engine loads the driver but doesn't connect
    create_engine(POSTGRES_URL)


def test_migrations_enable_the_vector_extension_before_using_it(monkeypatch):
    monkeypatch.setattr(settings, "USE_SQLITE", False)
    monkeypatch.setattr(settings, "DATABASE_URL", POSTGRES_URL)
    output = io.StringIO()
    config = Config(output_buffer=output)
    config.set_main_option("script_location", str(Path(__file__).parents[1] / "alembic"))

    # sql=True prints the SQL instead of running it
    command.upgrade(config, "head", sql=True)

    before_first_use = output.getvalue().split("VECTOR(384)")[0]
    assert "CREATE EXTENSION IF NOT EXISTS vector" in before_first_use
