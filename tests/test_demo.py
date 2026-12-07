"""Integration tests for the repeatable demonstration scenario."""

from catalogpulse.demo import run_demo
from catalogpulse.reporting import get_category_quality, get_recurring_listings


def test_demo_produces_recovery_regression_and_recurring_history(database):
    results = run_demo(database)

    assert [row[2] for row in results] == [3, 2, 3, 1, 2, 2, 1]
    assert [row[1] for row in results] == [
        "Baseline: three category gaps",
        "Electronics recovery",
        "Electronics issue reappears",
        "Electronics and apparel recovery",
        "New apparel regression",
        "Apparel recovery; home regression",
        "Home recovery; one recurring issue remains",
    ]

    lifecycle = database.execute(
        """
        SELECT f.lifecycle_status
        FROM quality_findings AS f
        JOIN listings AS l ON l.listing_id = f.listing_id
        WHERE l.external_listing_id = 'SYN-1003'
          AND f.rule_code = 'REQ-ELECTRONICS-ATTRIBUTES'
        ORDER BY f.run_id
        """
    ).fetchall()
    assert [row[0] for row in lifecycle] == ["new", "resolved", "reappearing", "resolved"]

    scores = {row[0]: float(row[4]) for row in get_category_quality(database)}
    assert scores == {"electronics": 100.0, "apparel": 100.0, "home": 80.0}

    recurring = get_recurring_listings(database)
    assert [(row[0], row[4]) for row in recurring] == [("SYN-3002", 7)]


def test_demo_can_be_repeated_without_accumulating_history(database):
    first = run_demo(database)
    second = run_demo(database)

    assert [row[2] for row in first] == [row[2] for row in second]
    assert database.execute("SELECT count(*) FROM quality_runs").fetchone()[0] == 7
