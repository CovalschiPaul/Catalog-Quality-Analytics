# CatalogPulse

**Marketplace catalog quality analytics, built around PostgreSQL.**

CatalogPulse is a portfolio project for inspecting product-catalog data, applying explicit quality rules, and turning validation results into traceable findings. It uses synthetic marketplace data and is not affiliated with or connected to Amazon or any other marketplace.

## Project status

**Milestone 0.1 — database foundation**

The repository currently contains a PostgreSQL schema, deterministic starter records, a Python CLI, local Docker configuration, and an initial CI workflow. The quality-rule execution engine is not implemented yet.

## Current structure

```text
.
├── .github/workflows/ci.yml
├── database/
│   ├── schema.sql
│   └── seed.sql
├── docs/
│   └── architecture.md
├── src/catalogpulse/
│   ├── cli.py
│   ├── config.py
│   └── db.py
├── tests/
├── docker-compose.yml
├── pyproject.toml
└── README.md
```

## Requirements

- Python 3.11+
- Docker Desktop or Docker Engine with Compose

## Run locally

Create a virtual environment, install dependencies, and start PostgreSQL:

```bash
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# macOS / Linux:
# source .venv/bin/activate

python -m pip install -e ".[dev]"
docker compose up -d db
```

Copy `.env.example` to `.env`, then set `DATABASE_URL`. In PowerShell, load it for the current terminal session:

```powershell
$env:DATABASE_URL = "postgresql://catalogpulse:catalogpulse@localhost:5432/catalogpulse"
```

Then run:

```bash
catalogpulse check
catalogpulse init
catalogpulse seed
```

The `init` and `seed` commands are safe to rerun: the schema uses `IF NOT EXISTS`, and seed inserts use conflict handling.

## Development checks

```bash
pytest
ruff check .
```

## Planned capabilities

- Category-aware required-attribute rules.
- Selective execution by rule or category.
- Run-level audit records and finding lifecycle tracking.
- Historical attribute snapshots and change detection.
- Reproducible performance benchmarks with query-plan evidence.

These are roadmap items, not claims about the current implementation.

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
