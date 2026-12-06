"""Execute versioned SQL quality rules and persist run-scoped findings."""

from collections.abc import Sequence

import psycopg


def execute_quality_run(
    connection: psycopg.Connection,
    rule_codes: Sequence[str] | None = None,
    category_code: str | None = None,
) -> tuple[int, int]:
    """Run enabled rules and return (run_id, finding_count).

    The run header is committed first so an execution error can be recorded as
    a failed run instead of disappearing with the findings transaction.
    """
    filters = ["is_enabled = TRUE"]
    params: list[str] = []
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

    run_id = connection.execute(
        "INSERT INTO quality_runs (scope) VALUES (%s) RETURNING run_id",
        (scope,),
    ).fetchone()[0]
    connection.commit()

    finding_count = 0
    try:
        for rule_code, sql_definition in rules:
            rows = connection.execute(sql_definition).fetchall()
            if rows:
                connection.cursor().executemany(
                    """
                    INSERT INTO quality_findings
                        (run_id, listing_id, rule_code, observed_value)
                    VALUES (%s, %s, %s, %s)
                    ON CONFLICT (run_id, listing_id, rule_code, observed_value) DO NOTHING
                    """,
                    [(run_id, listing_id, rule_code, observed_value)
                     for listing_id, observed_value in rows],
                )
                finding_count += len(rows)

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
            UPDATE quality_runs
            SET status = 'failed', completed_at = now(), error_message = %s
            WHERE run_id = %s
            """,
            (str(exc)[:2000], run_id),
        )
        connection.commit()
        raise

    return run_id, finding_count
