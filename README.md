# CatalogPulse

**Marketplace catalog quality analytics, built around PostgreSQL.**

CatalogPulse is a portfolio project for inspecting product-catalog data, applying explicit SQL quality rules, and turning validation results into traceable findings. It uses synthetic marketplace data and is not affiliated with or connected to Amazon or any other marketplace.

## Current capabilities

- Category-specific required attributes for electronics, apparel, and home & kitchen.
- Human-readable SQL definitions stored with rule metadata in PostgreSQL.
- Full-catalogue execution, selective execution by rule code, and category-scoped execution.
- Persisted run records and findings linked to the exact run that detected them.
- Deterministic synthetic listings containing both compliant and intentionally incomplete records.
- PostgreSQL integration tests in local development and GitHub Actions.

## Requirements

- Python 3.11+
- Docker Desktop or Docker Engine with Compose

## Run locally

```bash
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# macOS / Linux:
# source .venv/bin/activate

python -m pip install -e ".[dev]"
docker compose up -d db
```

Set the connection string in the current terminal:

```powershell
$env:DATABASE_URL = "postgresql://catalogpulse:catalogpulse@localhost:5432/catalogpulse"
```

Initialize and load the deterministic sample data and rules:

```bash
catalogpulse check
catalogpulse init
catalogpulse seed
```

## Run quality checks

Run every enabled rule:

```bash
catalogpulse run
```

Run only one category:

```bash
catalogpulse run --category apparel
```

Run a selected rule (repeat `--rule` to select more than one):

```bash
catalogpulse run --rule REQ-APPAREL-ATTRIBUTES
```

Each execution creates a row in `quality_runs`. Findings reference that `run_id`, the affected listing, the rule, and the missing attribute. A completed run with no findings is still persisted.

## Inspect results with SQL

```sql
SELECT run_id, started_at, completed_at, status, scope
FROM quality_runs
ORDER BY run_id DESC;

SELECT
    f.run_id,
    l.external_listing_id,
    c.category_code,
    r.rule_name,
    f.observed_value AS missing_attribute
FROM quality_findings AS f
JOIN listings AS l ON l.listing_id = f.listing_id
JOIN categories AS c ON c.category_id = l.category_id
JOIN quality_rules AS r ON r.rule_code = f.rule_code
ORDER BY f.run_id, l.external_listing_id;
```

## Development checks

With PostgreSQL running and `DATABASE_URL` set:

```bash
pytest
ruff check .
```

The integration tests reset the `public` schema in the configured test database. Use a disposable local database, never a production or shared database.

## Data and privacy

All included records are synthetic. Do not add employer, customer, supplier, or marketplace-confidential data to this repository.

## Development principles

- Prefer readable SQL and explicit rules over opaque scoring.
- Keep generated data deterministic and reproducible.
- Make failures observable; do not silently discard invalid records.
- Separate current-state reporting from historical evidence.
- Publish benchmark results only with the environment and methodology stated.

## License

MIT. See [LICENSE](LICENSE).
