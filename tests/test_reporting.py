"""PostgreSQL integration tests for historical reporting."""

from catalogpulse.engine import execute_quality_run
from catalogpulse.reporting import (
    get_category_quality,
    get_recurring_listings,
    get_run_comparison,
    get_run_trends,
)


def test_reporting_returns_trends_and_run_comparison(database):
    first_run, _ = execute_quality_run(database)
    second_run, _ = execute_quality_run(database)

    trends = get_run_trends(database, limit=2)
    comparison = get_run_comparison(database)

    assert [row[0] for row in trends] == [second_run, first_run]
    assert [row[3] for row in trends] == [3, 3]
    assert [row[0] for row in comparison] == [second_run, first_run]
    assert [row[3] for row in comparison] == [3, 3]


def test_category_quality_uses_latest_execution_per_rule(database):
    execute_quality_run(database)

    scores = get_category_quality(database)

    assert [(row[0], row[2], row[3], float(row[4])) for row in scores] == [
        ("electronics", 3, 1, 66.7),
        ("apparel", 2, 1, 50.0),
        ("home", 2, 1, 50.0),
    ] or {
        row[0]: (row[2], row[3], float(row[4])) for row in scores
    } == {
        "electronics": (3, 1, 66.7),
        "apparel": (2, 1, 50.0),
        "home": (2, 1, 50.0),
    }


def test_recurring_listings_requires_multiple_observations(database):
    execute_quality_run(database)
    execute_quality_run(database)

    recurring = get_recurring_listings(database)

    assert len(recurring) == 3
    assert {row[0] for row in recurring} == {"SYN-1003", "SYN-2002", "SYN-3002"}
    assert {row[4] for row in recurring} == {2}
