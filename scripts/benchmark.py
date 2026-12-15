"""Run reproducible, isolated PostgreSQL catalog-quality benchmarks."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
from pathlib import Path
import platform
import sys
import time
from uuid import uuid4

from psycopg import sql

from catalogpulse.db import connect
from catalogpulse.engine import execute_quality_run

ROOT = Path(__file__).resolve().parents[1]


def benchmark_size(size: int, explain: bool = False) -> dict[str, object]:
    """Benchmark one synthetic listing volume inside a disposable schema."""
    schema_name = "catalogpulse_bench_" + uuid4().hex[:12]
    result: dict[str, object] = {}
    with connect() as connection:
        connection.execute(sql.SQL("CREATE SCHEMA {}").format(sql.Identifier(schema_name)))
        connection.commit()
        connection.execute(
            sql.SQL("SET search_path TO {}, public").format(sql.Identifier(schema_name))
        )
        try:
            for filename in ("schema.sql", "seed.sql", "rules.sql"):
                connection.execute(
                    (ROOT / "database" / filename).read_text(encoding="utf-8")
                )

            connection.execute(
                """
                INSERT INTO listings
                    (marketplace_id, external_listing_id, category_id, title, brand, price, currency)
                SELECT
                    'US',
                    'BENCH-' || generated.n::text,
                    category.category_id,
                    'Synthetic benchmark listing ' || generated.n::text,
                    'Benchmark Brand',
                    19.99,
                    'USD'
                FROM generate_series(1, %s) AS generated(n)
                JOIN categories AS category
                  ON category.category_code = CASE generated.n %% 3
                      WHEN 0 THEN 'electronics'
                      WHEN 1 THEN 'apparel'
                      ELSE 'home'
                  END
                """,
                (size,),
            )
            connection.execute(
                """
                INSERT INTO listing_attributes (listing_id, attribute_name, attribute_value)
                SELECT listing.listing_id, required.attribute_name, 'Synthetic value'
                FROM listings AS listing
                JOIN categories AS category ON category.category_id = listing.category_id
                JOIN (
                    VALUES
                        ('electronics', 'brand', 11),
                        ('electronics', 'product_type', 17),
                        ('apparel', 'brand', 11),
                        ('apparel', 'material', 17),
                        ('apparel', 'size', 19),
                        ('home', 'brand', 11),
                        ('home', 'material', 17),
                        ('home', 'capacity_ml', 19)
                ) AS required(category_code, attribute_name, missing_every)
                  ON required.category_code = category.category_code
                WHERE listing.external_listing_id LIKE 'BENCH-%'
                  AND substring(listing.external_listing_id FROM 7)::integer
                      %% required.missing_every <> 0
                """
            )
            connection.execute("ANALYZE listings")
            connection.execute("ANALYZE listing_attributes")

            started = time.perf_counter()
            run_id, active_findings = execute_quality_run(connection)
            elapsed = time.perf_counter() - started

            listing_count = connection.execute(
                "SELECT count(*) FROM listings WHERE external_listing_id LIKE 'BENCH-%'"
            ).fetchone()[0]
            relation_bytes = connection.execute(
                """
                SELECT COALESCE(
                    SUM(pg_total_relation_size(to_regclass(table_name))), 0
                )
                FROM unnest(ARRAY['listings', 'listing_attributes', 'quality_findings'])
                    AS tables(table_name)
                """
            ).fetchone()[0]
            result = {
                "requested": size,
                "inserted": listing_count,
                "run_id": run_id,
                "active_findings": active_findings,
                "seconds": elapsed,
                "relation_mib": relation_bytes / (1024 * 1024),
            }

            if explain:
                plans = []
                rules = connection.execute(
                    "SELECT rule_code, sql_definition FROM quality_rules ORDER BY rule_code"
                ).fetchall()
                for rule_code, definition in rules:
                    plan = connection.execute(
                        "EXPLAIN (ANALYZE, BUFFERS, FORMAT TEXT) " + definition
                    ).fetchall()
                    plans.append((rule_code, [row[0] for row in plan]))
                result["plans"] = plans
        finally:
            connection.rollback()
            connection.execute("SET search_path TO public")
            connection.execute(
                sql.SQL("DROP SCHEMA {} CASCADE").format(sql.Identifier(schema_name))
            )
            connection.commit()

    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--sizes",
        nargs="+",
        type=int,
        default=[10_000, 100_000, 1_000_000],
        help="Synthetic listing counts to benchmark (maximum 1,000,000 each).",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("reports/benchmark-results.md"),
        help="Markdown report destination.",
    )
    parser.add_argument(
        "--explain",
        action="store_true",
        help="Capture EXPLAIN ANALYZE and BUFFERS plans for every rule.",
    )
    parser.add_argument(
        "--confirm",
        action="store_true",
        help="Confirm use of the configured database for an isolated benchmark run.",
    )
    args = parser.parse_args()

    if not args.confirm:
        parser.error("Pass --confirm to run benchmarks against the configured PostgreSQL database.")
    if any(size < 1 or size > 1_000_000 for size in args.sizes):
        parser.error("Every benchmark size must be between 1 and 1,000,000.")

    results = []
    for size in args.sizes:
        print(f"Benchmarking {size:,} synthetic listings…", flush=True)
        results.append(benchmark_size(size, explain=args.explain))

    lines = [
        "# CatalogPulse benchmark results",
        "",
        f"- Generated: {datetime.now(timezone.utc).isoformat()}",
        f"- Python: {sys.version.split()[0]}",
        f"- Platform: {platform.platform()}",
        "- Database: isolated temporary PostgreSQL schema per benchmark size",
        "- Method: one complete quality-rule execution after deterministic synthetic inserts and ANALYZE",
        "",
        "| Requested listings | Inserted listings | Active findings | Execution seconds | Relation size (MiB) |",
        "|---:|---:|---:|---:|---:|",
    ]
    for result in results:
        lines.append(
            f"| {result['requested']:,} | {result['inserted']:,} | "
            f"{result['active_findings']:,} | {result['seconds']:.3f} | "
            f"{result['relation_mib']:.2f} |"
        )

    if args.explain:
        for result in results:
            lines.extend(["", f"## EXPLAIN plans — {result['requested']:,} listings", ""])
            for rule_code, plan_lines in result["plans"]:
                lines.extend([f"### {rule_code}", "", *["    " + line for line in plan_lines], ""])

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Benchmark report written to {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
