"""Command-line entry point."""

from pathlib import Path

import typer
from rich import print
from rich.table import Table

from catalogpulse.db import connect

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
    """Create the initial database schema."""
    sql = (ROOT / "database" / "schema.sql").read_text(encoding="utf-8")
    with connect() as connection:
        connection.execute(sql)
    print("[green]Database schema applied.[/green]")


@app.command()
def seed() -> None:
    """Insert the small, deterministic synthetic starter dataset."""
    sql = (ROOT / "database" / "seed.sql").read_text(encoding="utf-8")
    with connect() as connection:
        connection.execute(sql)
    print("[green]Synthetic starter data loaded.[/green]")


if __name__ == "__main__":
    app()
