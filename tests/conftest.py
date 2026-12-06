"""Shared PostgreSQL integration-test fixtures."""

import os
from pathlib import Path

import psycopg
import pytest

ROOT = Path(__file__).resolve().parents[1]
DATABASE_URL = os.getenv("DATABASE_URL")


@pytest.fixture()
def database():
    if not DATABASE_URL:
        pytest.skip("DATABASE_URL is required for PostgreSQL integration tests.")
    with psycopg.connect(DATABASE_URL) as connection:
        connection.execute("DROP SCHEMA public CASCADE")
        connection.execute("CREATE SCHEMA public")
        connection.execute((ROOT / "database" / "schema.sql").read_text(encoding="utf-8"))
        connection.execute((ROOT / "database" / "seed.sql").read_text(encoding="utf-8"))
        connection.execute((ROOT / "database" / "rules.sql").read_text(encoding="utf-8"))
        yield connection
        connection.execute("DROP SCHEMA public CASCADE")
        connection.execute("CREATE SCHEMA public")
