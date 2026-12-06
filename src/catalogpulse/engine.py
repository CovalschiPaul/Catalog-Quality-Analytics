"""Execute SQL quality rules and persist run-scoped finding lifecycle events."""

from collections.abc import Sequence

import psycopg

_ACTIVE_STATUSES = {"new", "continuing", "reappearing"}


def execute_quality_run(
    connection: psycopg.Connection,
    rule_codes: Sequence[str] | None = None,
    category_code: str | None = None,
) -> tuple[int, int]:
    """Run enabled rules and return (run_id, currently_active_finding_count).

    Each rule is compared with its previous completed execution, not simply the
    immediately preceding run. Rule locks are acquired in code order before the
    run is created, so concurrent executions cannot race or invert run history.
    """
    filters = ["is_enabled = TRUE"]
    params: list[object] = []
    if rule_codes:
        filters.append("rule_code = ANY(%s)")
        params.append(list(rule_codes))
    if category_code:
        filters.append("category_code = %s")
        params.append(category_code)

    rules = connection.execute(
        "SELECT rule_code, sql_definition FROM quality_rules WHERE "
        + " AND ".join(filters)
        + " ORDER BY rule_code",
        params,
    ).fetchall()

    if rule_codes:
        found = {row[0] for row in rules}
        missing = sorted(set(rule_codes) - found)
        if missing:
            raise ValueError(f"Unknown, disabled, or out-of-scope rule(s): {', '.join(missing)}")
    if not rules:
        raise ValueError("No enabled quality rules match the requested scope.")

    if rule_codes and category_code:
        scope = f"rules={','.join(sorted(rule_codes))};category={category_code}"
    elif rule_codes:
        scope = f"rules={','.join(sorted(rule_codes))}"
    elif category_code:
        scope = f"category={category_code}"
    else:
        scope = "all"

    try:
        # Acquire all rule locks in deterministic order before allocating the
        # run ID. The transaction holds them until every finding is committed.
        for rule_code, _ in rules:
            connection.execute(
                "SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))",
                (rule_code,),
            )

        run_id = connection.execute(
            "INSERT INTO quality_runs (scope) VALUES (%s) RETURNING run_id",
            (scope,),
        ).fetchone()[0]

        active_count = 0
        for rule_code, sql_definition in rules:
            previous_run = connection.execute(
                """
                SELECT rr.run_id
                FROM quality_run_rules AS rr
                JOIN quality_runs AS qr ON qr.run_id = rr.run_id
                WHERE rr.rule_code = %s
                  AND rr.run_id < %s
                  AND qr.status = 'completed'
                ORDER BY rr.run_id DESC
                LIMIT 1
                """,
                (rule_code, run_id),
            ).fetchone()
            previous_events: dict[tuple[int, str | None], str] = {}
            if previous_run:
                previous_events = {
                    (listing_id, observed_value): lifecycle_status
                    for listing_id, observed_value, lifecycle_status in connection.execute(
                        """
                        SELECT listing_id, observed_value, lifecycle_status
                        FROM quality_findings
                        WHERE run_id = %s AND rule_code = %s
                        """,
                        (previous_run[0], rule_code),
                    ).fetchall()
                }

            connection.execute(
                "INSERT INTO quality_run_rules (run_id, rule_code) VALUES (%s, %s)",
                (run_id, rule_code),
            )

            current_rows = connection.execute(sql_definition).fetchall()
            current_events = {
                (listing_id, observed_value)
                for listing_id, observed_value in current_rows
            }

            event_rows = []
            for key in sorted(current_events, key=lambda item: (item[0], item[1] or "")):
                previous_status = previous_events.get(key)
                if previous_status in _ACTIVE_STATUSES:
                    lifecycle_status = "continuing"
                elif previous_status == "resolved":
                    lifecycle_status = "reappearing"
                else:
                    lifecycle_status = "new"
                event_rows.append(
                    (run_id, key[0], rule_code, key[1], lifecycle_status)
                )
                active_count += 1

            for key, previous_status in previous_events.items():
                if previous_status in _ACTIVE_STATUSES and key not in current_events:
                    event_rows.append(
                        (run_id, key[0], rule_code, key[1], "resolved")
                    )

            if event_rows:
                connection.cursor().executemany(
                    """
                    INSERT INTO quality_findings
                        (run_id, listing_id, rule_code, observed_value, lifecycle_status)
                    VALUES (%s, %s, %s, %s, %s)
                    """,
                    event_rows,
                )

        connection.execute(
            """
            UPDATE quality_runs
            SET status = 'completed', completed_at = now()
            WHERE run_id = %s
            """,
            (run_id,),
        )
        connection.commit()
    except Exception as exc:
        connection.rollback()
        connection.execute(
            """
            INSERT INTO quality_runs (scope, status, completed_at, error_message)
            VALUES (%s, 'failed', now(), %s)
            """,
            (scope, str(exc)[:2000]),
        )
        connection.commit()
        raise

    return run_id, active_count
