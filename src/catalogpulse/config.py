"""Application configuration."""

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    database_url: str

    @classmethod
    def from_env(cls) -> "Settings":
        value = os.getenv("DATABASE_URL")
        if not value:
            raise RuntimeError(
                "DATABASE_URL is not set. Copy .env.example to .env "
                "and export its values before running CatalogPulse."
            )
        return cls(database_url=value)
