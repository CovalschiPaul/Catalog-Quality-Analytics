"""Repeatable seven-run synthetic scenario for portfolio demonstrations."""

import psycopg

from catalogpulse.engine import execute_quality_run


def _set_attribute(
    connection: psycopg.Connection, external_listing_id: str,
    attribute_name: str, attribute_value: str,
) -> None:
    connection.execute(
        """
        INSERT INTO listing_attributes (listing_id, attribute_name, attribute_value)
        SELECT listing_id, %s, %s
        FROM listings
        WHERE marketplace_id = 'US' AND external_listing_id = %s
        ON CONFLICT (listing_id, attribute_name)
        DO UPDATE SET attribute_value = EXCLUDED.attribute_value, updated_at = now()
        """,
        (attribute_name, attribute_value, external_listing_id),
    )


def _remove_attribute(
    connection: psycopg.Connection, external_listing_id: str, attribute_name: str
) -> None:
    connection.execute(
        """
        DELETE FROM listing_attributes AS a
        USING listings AS l
        WHERE a.listing_id = l.listing_id
          AND l.marketplace_id = 'US'
          AND l.external_listing_id = %s
          AND a.attribute_name = %s
        """,
        (external_listing_id, attribute_name),
    )


def run_demo(connection: psycopg.Connection) -> list[tuple[int, str, int]]:
    """Reset run history and execute seven controlled quality-change scenarios.

    The final state intentionally retains one recurring home-category issue,
    while electronics and apparel have recovered completely.
    """
    connection.execute("DELETE FROM quality_runs")

    # Restore a known baseline so repeated demo runs tell the same story.
    _remove_attribute(connection, "SYN-1003", "product_type")
    _remove_attribute(connection, "SYN-2002", "size")
    _remove_attribute(connection, "SYN-3002", "capacity_ml")
    _set_attribute(connection, "SYN-2001", "size", "M")
    _set_attribute(connection, "SYN-3001", "capacity_ml", "350")

    results: list[tuple[int, str, int]] = []

    def execute(label: str) -> None:
        run_id, active_count = execute_quality_run(connection)
        results.append((run_id, label, active_count))

    execute("Baseline: three category gaps")
    _set_attribute(connection, "SYN-1003", "product_type", "Portable speaker")
    execute("Electronics recovery")
    _remove_attribute(connection, "SYN-1003", "product_type")
    execute("Electronics issue reappears")

    _set_attribute(connection, "SYN-1003", "product_type", "Portable speaker")
    _set_attribute(connection, "SYN-2002", "size", "L")
    execute("Electronics and apparel recovery")
    _remove_attribute(connection, "SYN-2001", "size")
    execute("New apparel regression")

    _set_attribute(connection, "SYN-2001", "size", "M")
    _remove_attribute(connection, "SYN-3001", "capacity_ml")
    execute("Apparel recovery; home regression")
    _set_attribute(connection, "SYN-3001", "capacity_ml", "350")
    execute("Home recovery; one recurring issue remains")

    return results
