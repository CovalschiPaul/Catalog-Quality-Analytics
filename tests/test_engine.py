"""Integration tests against a real PostgreSQL database."""

import os
from pathlib import Path

import psycopg
import pytest

from catalogpulse.engine import execute_quality_run

ROOT = Path(__file__).resolve().parents[1]
DATABASE_URL = os.getenv("DATABASE_URL")


@pytest.fixture()
def database():
    if not DATABASE_URL:
        pytest.skip("DATABASE_URL is required for PostgreSQL integration tests.")
    with psycopg.connect(DATABASE_URL, autocommit=True) as connection:
        connection.execute("DROP SCHEMA public CASCADE")
        connection.execute("CREATE SCHEMA public")
        connection.execute((ROOT / "database" / "schema.sql").read_text(encoding="utf-8"))
        connection.execute((ROOT / "database" / "seed.sql").read_text(encoding="utf-8"))
        connection.execute((ROOT / "database" / "rules.sql").read_text(encoding="utf-8"))
        yield connection
        connection.execute("DROP SCHEMA public CASCADE")
        connection.execute("CREATE SCHEMA public")


def test_full_catalogue_run_persists_expected_findings(database):
    run_id, count = execute_quality_run(database)

    assert count == 3
    run = database.execute(
        "SELECT status, scope FROM quality_runs WHERE run_id = %s", (run_id,)
    ).fetchone()
    assert run == ("completed", "all")

    findings = database.execute(
        """
        SELECT l.external_listing_id, f.rule_code, f.observed_value
        FROM quality_findings AS f
        JOIN listings AS l ON l.listing_id = f.listing_id
        WHERE f.run_id = %s
        ORDER BY l.external_listing_id
        """,
        (run_id,),
    ).fetchall()
    assert findings == [
        ("SYN-1003", "REQ-ELECTRONICS-ATTRIBUTES", "product_type"),
        ("SYN-2002", "REQ-APPAREL-ATTRIBUTES", "size"),
        ("SYN-3002", "REQ-HOME-ATTRIBUTES", "capacity_ml"),
    ]


def test_selective_rule_run_does_not_execute_other_categories(database):
    run_id, count = execute_quality_run(
        database, rule_codes=["REQ-APPAREL-ATTRIBUTES"]
    )

    assert count == 1
    rules = database.execute(
        "SELECT DISTINCT rule_code FROM quality_findings WHERE run_id = %s",
        (run_id,),
    ).fetchall()
    assert rules == [("REQ-APPAREL-ATTRIBUTES",)]


def test_category_scope_runs_only_matching_rule(database):
    run_id, count = execute_quality_run(database, category_code="electronics")

    assert count == 1
    assert database.execute(
        "SELECT scope FROM quality_runs WHERE run_id = %s", (run_id,)
    ).fetchone()[0] == "category=electronics"


def test_invalid_rule_does_not_create_run(database):
    before = database.execute("SELECT count(*) FROM quality_runs").fetchone()[0]

    with pytest.raises(ValueError, match="Unknown"):
        execute_quality_run(database, rule_codes=["NOT-A-RULE"])

    after = database.execute("SELECT count(*) FROM quality_runs").fetchone()[0]
    assert after == before
