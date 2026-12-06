"""PostgreSQL integration tests for SQL rules and finding lifecycle."""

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
    with psycopg.connect(DATABASE_URL) as connection:
        connection.execute("DROP SCHEMA public CASCADE")
        connection.execute("CREATE SCHEMA public")
        connection.execute((ROOT / "database" / "schema.sql").read_text(encoding="utf-8"))
        connection.execute((ROOT / "database" / "seed.sql").read_text(encoding="utf-8"))
        connection.execute((ROOT / "database" / "rules.sql").read_text(encoding="utf-8"))
        yield connection
        connection.execute("DROP SCHEMA public CASCADE")
        connection.execute("CREATE SCHEMA public")


def _status_rows(connection, run_id):
    return connection.execute(
        """
        SELECT l.external_listing_id, f.rule_code, f.observed_value, f.lifecycle_status
        FROM quality_findings AS f
        JOIN listings AS l ON l.listing_id = f.listing_id
        WHERE f.run_id = %s
        ORDER BY l.external_listing_id
        """,
        (run_id,),
    ).fetchall()


def test_full_catalogue_run_persists_expected_findings(database):
    run_id, count = execute_quality_run(database)

    assert count == 3
    assert database.execute(
        "SELECT status, scope FROM quality_runs WHERE run_id = %s", (run_id,)
    ).fetchone() == ("completed", "all")
    assert _status_rows(database, run_id) == [
        ("SYN-1003", "REQ-ELECTRONICS-ATTRIBUTES", "product_type", "new"),
        ("SYN-2002", "REQ-APPAREL-ATTRIBUTES", "size", "new"),
        ("SYN-3002", "REQ-HOME-ATTRIBUTES", "capacity_ml", "new"),
    ]


def test_selective_rule_run_does_not_execute_other_categories(database):
    run_id, count = execute_quality_run(
        database, rule_codes=["REQ-APPAREL-ATTRIBUTES"]
    )

    assert count == 1
    assert database.execute(
        "SELECT DISTINCT rule_code FROM quality_findings WHERE run_id = %s",
        (run_id,),
    ).fetchall() == [("REQ-APPAREL-ATTRIBUTES",)]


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

    assert database.execute("SELECT count(*) FROM quality_runs").fetchone()[0] == before


def test_findings_progress_from_new_to_continuing(database):
    first_run, _ = execute_quality_run(database)
    second_run, _ = execute_quality_run(database)

    assert {row[3] for row in _status_rows(database, first_run)} == {"new"}
    assert {row[3] for row in _status_rows(database, second_run)} == {"continuing"}


def test_findings_resolve_and_reappear(database):
    listing_id = database.execute(
        "SELECT listing_id FROM listings WHERE external_listing_id = 'SYN-1003'"
    ).fetchone()[0]

    first_run, _ = execute_quality_run(database, rule_codes=["REQ-ELECTRONICS-ATTRIBUTES"])
    database.execute(
        "DELETE FROM listing_attributes WHERE listing_id = %s AND attribute_name = 'product_type'",
        (listing_id,),
    )
    resolved_run, active_count = execute_quality_run(
        database, rule_codes=["REQ-ELECTRONICS-ATTRIBUTES"]
    )
    assert active_count == 1
    resolved = [row for row in _status_rows(database, resolved_run) if row[0] == "SYN-1003"]
    assert resolved == [
        ("SYN-1003", "REQ-ELECTRONICS-ATTRIBUTES", "product_type", "resolved")
    ]

    database.execute(
        """
        INSERT INTO listing_attributes (listing_id, attribute_name, attribute_value)
        VALUES (%s, 'product_type', 'Bluetooth speaker')
        """,
        (listing_id,),
    )
    reappeared_run, active_count = execute_quality_run(
        database, rule_codes=["REQ-ELECTRONICS-ATTRIBUTES"]
    )
    assert active_count == 1
    reappeared = [row for row in _status_rows(database, reappeared_run) if row[0] == "SYN-1003"]
    assert reappeared == [
        ("SYN-1003", "REQ-ELECTRONICS-ATTRIBUTES", "product_type", "reappearing")
    ]
    assert _status_rows(database, first_run)[0][3] == "new"


def test_selective_runs_do_not_resolve_rules_that_were_not_executed(database):
    first_run, _ = execute_quality_run(database)
    execute_quality_run(database, rule_codes=["REQ-APPAREL-ATTRIBUTES"])
    third_run, _ = execute_quality_run(database)

    electronics = [
        row for row in _status_rows(database, third_run)
        if row[1] == "REQ-ELECTRONICS-ATTRIBUTES"
    ]
    assert electronics == [
        ("SYN-1003", "REQ-ELECTRONICS-ATTRIBUTES", "product_type", "continuing")
    ]
    assert _status_rows(database, first_run)[0][3] == "new"
