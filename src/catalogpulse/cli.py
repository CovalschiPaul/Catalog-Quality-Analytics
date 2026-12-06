"""Command-line entry point."""

from pathlib import Path

import typer
from rich import print
from rich.table import Table

from catalogpulse.db import connect

app = typer.Typer(help="Inspect marketplace catalog quality data.")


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
    """Apply the initial database schema."""
    schema_path = Path(__file__).resolve().parents[2] / "database" / "schema.sql"
    if not schema_path.exists():
        raise typer.BadParameter(f"Schema file not found: {schema_path}")

    sql = schema_path.read_text(encoding="utf-8")
    with connect() as connection:
        connection.execute(sql)
    print("[green]Database schema applied.[/green]")


if __name__ == "__main__":
    app()
