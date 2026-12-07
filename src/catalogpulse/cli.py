"""Command-line entry point."""

from pathlib import Path
from typing import Annotated

import typer
from rich import print
from rich.table import Table

from catalogpulse.db import connect
from catalogpulse.demo import run_demo
from catalogpulse.engine import execute_quality_run
from catalogpulse.reporting import (
    get_category_quality,
    get_recurring_listings,
    get_run_comparison,
    get_run_trends,
)
from catalogpulse.visualization import build_dashboard, export_csv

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
    rule: Annotated[
        list[str] | None, typer.Option("--rule", help="Rule code to execute; repeatable.")
    ] = None,
    category: Annotated[
        str | None, typer.Option("--category", help="Limit execution to a category code.")
    ] = None,
) -> None:
    """Execute all enabled rules or a selected rule/category scope."""
    with connect() as connection:
        run_id, finding_count = execute_quality_run(
            connection,
            rule_codes=rule or None,
            category_code=category,
        )
    print(f"[green]Run {run_id} completed:[/green] {finding_count} finding(s).")


@app.command()
def report(limit: Annotated[int, typer.Option(min=1, max=100)] = 12) -> None:
    """Display historical trends, category scores, recurring listings and run comparison."""
    with connect() as connection:
        trends = get_run_trends(connection, limit)
        categories = get_category_quality(connection)
        recurring = get_recurring_listings(connection, limit=limit)
        comparison = get_run_comparison(connection)

    trend_table = Table(title="Recent quality run trend")
    for heading in ("Run", "Started", "Scope", "Active", "Resolved"):
        trend_table.add_column(heading)
    for row in trends:
        trend_table.add_row(
            str(row[0]), row[1].strftime("%Y-%m-%d %H:%M"), row[2],
            str(row[3]), str(row[4]),
        )
    print(trend_table)

    category_table = Table(title="Category quality (latest execution per rule)")
    for heading in ("Category", "Active listings", "Affected", "Quality score"):
        category_table.add_column(heading)
    for row in categories:
        category_table.add_row(row[1], str(row[2]), str(row[3]), f"{row[4]}%")
    print(category_table)

    recurring_table = Table(title="Recurring problem listings (active now, observed 2+ runs)")
    for heading in ("Listing", "Category", "Rules", "Active findings", "Runs observed"):
        recurring_table.add_column(heading)
    for row in recurring:
        recurring_table.add_row(row[0], row[1], row[2], str(row[3]), str(row[4]))
    if not recurring:
        recurring_table.add_row("—", "No recurring listings", "—", "—", "—")
    print(recurring_table)

    comparison_table = Table(title="Latest completed run comparison")
    for heading in ("Run", "Started", "Scope", "Active", "Resolved"):
        comparison_table.add_column(heading)
    for row in comparison:
        comparison_table.add_row(
            str(row[0]), row[1].strftime("%Y-%m-%d %H:%M"), row[2],
            str(row[3]), str(row[4]),
        )
    print(comparison_table)



@app.command()
def demo(
    yes: Annotated[
        bool, typer.Option("--yes", help="Reset existing quality run history without prompting.")
    ] = False,
) -> None:
    """Reset run history and create a seven-run synthetic improvement scenario."""
    if not yes:
        typer.confirm(
            "This deletes existing quality run history and recreates the synthetic demo. Continue?",
            abort=True,
        )
    with connect() as connection:
        results = run_demo(connection)
    table = Table(title="CatalogPulse demonstration run history")
    table.add_column("Run")
    table.add_column("Scenario")
    table.add_column("Active findings", justify="right")
    for run_id, label, active_count in results:
        table.add_row(str(run_id), label, str(active_count))
    print(table)
    print("[green]Demo data ready. Generate the dashboard with catalogpulse dashboard.[/green]")


@app.command()
def dashboard(
    output: Annotated[Path, typer.Option("--output", "-o")] = Path("catalogpulse-dashboard.html"),
    limit: Annotated[int, typer.Option(min=1, max=100)] = 12,
) -> None:
    """Generate a self-contained offline HTML dashboard."""
    with connect() as connection:
        datasets = (
            get_run_trends(connection, limit),
            get_category_quality(connection),
            get_recurring_listings(connection, limit=limit),
            get_run_comparison(connection),
        )
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(build_dashboard(*datasets), encoding="utf-8")
    print(f"[green]Dashboard written to {output}[/green]")


@app.command()
def export(
    output_dir: Annotated[Path, typer.Option("--output-dir", "-o")] = Path("catalogpulse-export"),
    limit: Annotated[int, typer.Option(min=1, max=100)] = 12,
) -> None:
    """Export historical report datasets to CSV files."""
    with connect() as connection:
        datasets = (
            get_run_trends(connection, limit),
            get_category_quality(connection),
            get_recurring_listings(connection, limit=limit),
            get_run_comparison(connection),
        )
    for path in export_csv(output_dir, *datasets):
        print(f"[green]Exported {path}[/green]")


if __name__ == "__main__":
    app()
