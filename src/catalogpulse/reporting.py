"""Historical SQL reporting for catalog quality runs."""

import psycopg


def get_run_trends(connection: psycopg.Connection, limit: int = 12) -> list[tuple]:
    """Return recent completed runs and their active finding counts."""
    return connection.execute(
        """
        SELECT r.run_id, r.started_at, r.scope,
               count(f.finding_id) FILTER (
                   WHERE f.lifecycle_status IN ('new', 'continuing', 'reappearing')
               ) AS active_findings,
               count(f.finding_id) FILTER (WHERE f.lifecycle_status = 'resolved')
                   AS resolved_findings
        FROM quality_runs AS r
        LEFT JOIN quality_findings AS f ON f.run_id = r.run_id
        WHERE r.status = 'completed'
        GROUP BY r.run_id
        ORDER BY r.run_id DESC
        LIMIT %s
        """,
        (limit,),
    ).fetchall()


def get_category_quality(connection: psycopg.Connection) -> list[tuple]:
    """Score each category from the latest completed execution of each rule."""
    return connection.execute(
        """
        WITH latest_rule_runs AS (
            SELECT DISTINCT ON (rr.rule_code)
                   rr.rule_code, rr.run_id
            FROM quality_run_rules AS rr
            JOIN quality_runs AS qr ON qr.run_id = rr.run_id
            WHERE qr.status = 'completed'
            ORDER BY rr.rule_code, rr.run_id DESC
        ),
        current_findings AS (
            SELECT f.listing_id, f.rule_code
            FROM latest_rule_runs AS latest
            JOIN quality_findings AS f
              ON f.run_id = latest.run_id AND f.rule_code = latest.rule_code
            WHERE f.lifecycle_status IN ('new', 'continuing', 'reappearing')
        ),
        category_impact AS (
            SELECT q.category_code,
                   count(DISTINCT cf.listing_id) AS affected_listings
            FROM current_findings AS cf
            JOIN quality_rules AS q ON q.rule_code = cf.rule_code
            GROUP BY q.category_code
        ),
        category_coverage AS (
            SELECT DISTINCT q.category_code
            FROM latest_rule_runs AS latest
            JOIN quality_rules AS q ON q.rule_code = latest.rule_code
        )
        SELECT c.category_code, c.category_name,
               count(l.listing_id) FILTER (WHERE l.status = 'active') AS active_listings,
               coalesce(i.affected_listings, 0) AS affected_listings,
               CASE
                   WHEN count(l.listing_id) FILTER (WHERE l.status = 'active') = 0 THEN 100.0
                   ELSE round(
                       100.0 * (
                           count(l.listing_id) FILTER (WHERE l.status = 'active')
                           - coalesce(i.affected_listings, 0)
                       ) / count(l.listing_id) FILTER (WHERE l.status = 'active'),
                       1
                   )
               END AS quality_score
        FROM category_coverage AS coverage
        JOIN categories AS c ON c.category_code = coverage.category_code
        LEFT JOIN listings AS l ON l.category_id = c.category_id
        LEFT JOIN category_impact AS i ON i.category_code = c.category_code
        GROUP BY c.category_code, c.category_name, i.affected_listings
        ORDER BY quality_score ASC, c.category_code
        """
    ).fetchall()


def get_recurring_listings(connection: psycopg.Connection, limit: int = 10) -> list[tuple]:
    """List currently affected listings that appeared in findings in multiple runs."""
    return connection.execute(
        """
        WITH latest_rule_runs AS (
            SELECT DISTINCT ON (rr.rule_code)
                   rr.rule_code, rr.run_id
            FROM quality_run_rules AS rr
            JOIN quality_runs AS qr ON qr.run_id = rr.run_id
            WHERE qr.status = 'completed'
            ORDER BY rr.rule_code, rr.run_id DESC
        ),
        current_issues AS (
            SELECT f.listing_id, f.rule_code, count(*) AS active_findings
            FROM latest_rule_runs AS latest
            JOIN quality_findings AS f
              ON f.run_id = latest.run_id AND f.rule_code = latest.rule_code
            WHERE f.lifecycle_status IN ('new', 'continuing', 'reappearing')
            GROUP BY f.listing_id, f.rule_code
        ),
        history AS (
            SELECT listing_id, rule_code, count(DISTINCT run_id) AS runs_observed
            FROM quality_findings
            WHERE lifecycle_status IN ('new', 'continuing', 'reappearing')
            GROUP BY listing_id, rule_code
        )
        SELECT l.external_listing_id, c.category_name,
               string_agg(DISTINCT h.rule_code, ', ' ORDER BY h.rule_code) AS recurring_rules,
               sum(i.active_findings) AS current_findings,
               max(h.runs_observed) AS runs_observed
        FROM current_issues AS i
        JOIN history AS h USING (listing_id, rule_code)
        JOIN listings AS l ON l.listing_id = i.listing_id
        JOIN categories AS c ON c.category_id = l.category_id
        GROUP BY l.external_listing_id, c.category_name
        HAVING max(h.runs_observed) >= 2
        ORDER BY runs_observed DESC, current_findings DESC, l.external_listing_id
        LIMIT %s
        """,
        (limit,),
    ).fetchall()


def get_run_comparison(connection: psycopg.Connection) -> list[tuple]:
    """Compare active and resolved events in the two most recent completed runs."""
    return connection.execute(
        """
        WITH recent_runs AS (
            SELECT run_id, started_at, scope,
                   row_number() OVER (ORDER BY run_id DESC) AS position
            FROM quality_runs
            WHERE status = 'completed'
            ORDER BY run_id DESC
            LIMIT 2
        )
        SELECT r.run_id, r.started_at, r.scope,
               count(f.finding_id) FILTER (
                   WHERE f.lifecycle_status IN ('new', 'continuing', 'reappearing')
               ) AS active_findings,
               count(f.finding_id) FILTER (WHERE f.lifecycle_status = 'resolved')
                   AS resolved_findings
        FROM recent_runs AS r
        LEFT JOIN quality_findings AS f ON f.run_id = r.run_id
        GROUP BY r.run_id, r.started_at, r.scope
        ORDER BY r.run_id DESC
        """
    ).fetchall()
