"""Database connection helpers."""

from contextlib import contextmanager
from collections.abc import Iterator

import psycopg

from catalogpulse.config import Settings


@contextmanager
def connect() -> Iterator[psycopg.Connection]:
    """Open a PostgreSQL connection using environment-based settings."""
    settings = Settings.from_env()
    with psycopg.connect(settings.database_url) as connection:
        yield connection
