"""Command-line entry point."""

from pathlib import Path
from typing import Annotated

import typer
from rich import print
from rich.table import Table

from catalogpulse.db import connect
from catalogpulse.engine import execute_quality_run

app = typer.Typer(help="Inspect marketplace catalog quality data.")
ROOT = Path(__file__).resolve().parents[2]


@app.command()
def check() -> None:
    """Check that the configured PostgreSQL database is reachable."""
    with connect() as connection:
        row = connection.execute(
            "SELECT current_database(), current_user, version()"
        ).fetchone()
    table = Table(title="CatalogPulse database connection")
    table.add_column("Property")
    table.add_column("Value")
    table.add_row("Database", str(row[0]))
    table.add_row("User", str(row[1]))
    table.add_row("PostgreSQL", str(row[2]).split(",")[0])
    print(table)


@app.command()
def init() -> None:
    """Create or upgrade the database schema."""
    sql = (ROOT / "database" / "schema.sql").read_text(encoding="utf-8")
    with connect() as connection:
        connection.execute(sql)
    print("[green]Database schema applied.[/green]")


@app.command()
def seed() -> None:
    """Load deterministic synthetic catalog data and SQL rule definitions."""
    with connect() as connection:
        connection.execute((ROOT / "database" / "seed.sql").read_text(encoding="utf-8"))
        connection.execute((ROOT / "database" / "rules.sql").read_text(encoding="utf-8"))
    print("[green]Synthetic listings and quality rules loaded.[/green]")


@app.command("run")
def run(
    rule: Annotated[list[str] | None, typer.Option("--rule", help="Rule code to execute; repeatable.")] = None,
    category: Annotated[str | None, typer.Option("--category", help="Limit execution to a category code.")] = None,
) -> None:
    """Execute all enabled rules or a selected rule/category scope."""
    with connect() as connection:
        run_id, finding_count = execute_quality_run(
            connection,
            rule_codes=rule or None,
            category_code=category,
        )
    print(f"[green]Run {run_id} completed:[/green] {finding_count} finding(s).")


if __name__ == "__main__":
    app()
