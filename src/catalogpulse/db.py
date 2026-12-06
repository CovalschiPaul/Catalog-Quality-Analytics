"""Database connection helpers."""

from collections.abc import Iterator
from contextlib import contextmanager

import psycopg

from catalogpulse.config import Settings


@contextmanager
def connect() -> Iterator[psycopg.Connection]:
    """Open a PostgreSQL connection using environment-based settings."""
    settings = Settings.from_env()
    with psycopg.connect(settings.database_url) as connection:
        yield connection
