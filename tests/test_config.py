from catalogpulse.config import Settings


def test_settings_reads_database_url(monkeypatch):
    monkeypatch.setenv(
        "DATABASE_URL",
        "postgresql://catalogpulse:catalogpulse@localhost:5432/catalogpulse",
    )

    settings = Settings.from_env()

    assert settings.database_url.startswith("postgresql://")


def test_settings_requires_database_url(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)

    try:
        Settings.from_env()
    except RuntimeError as exc:
        assert "DATABASE_URL is not set" in str(exc)
    else:
        raise AssertionError("Expected missing DATABASE_URL to raise RuntimeError")
