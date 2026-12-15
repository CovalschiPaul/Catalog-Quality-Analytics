# CatalogPulse

**Marketplace catalog quality analytics, built around PostgreSQL.**

CatalogPulse is a portfolio project for inspecting product-catalog data, applying explicit SQL quality rules, and turning validation results into traceable findings. It uses synthetic marketplace data and is not affiliated with or connected to Amazon or any other marketplace.

## Current capabilities

- Category-specific required attributes for electronics, apparel, and home & kitchen across 15 synthetic listings.
- Human-readable SQL definitions stored with rule metadata in PostgreSQL.
- Full-catalogue execution, selective execution by rule code, and category-scoped execution.
- Persisted run records and findings linked to the exact run that detected them.
- Finding lifecycle events: new, continuing, resolved, and reappearing.
- Per-run rule execution records, so skipped rules are never incorrectly marked resolved.
- Per-rule transaction advisory locks to serialize concurrent comparisons.
- Historical run trends with active and resolved finding counts.
- Category quality scores based on the share of active listings without current findings.
- Recurring listing detection across multiple executions.
- Run-to-run comparisons with execution scope shown alongside the metrics.
- PostgreSQL integration tests in local development and GitHub Actions.

## Requirements

- Python 3.11+
- Docker Desktop or Docker Engine with Compose

## Run locally

```bash
python -m venv .venv
# Windows PowerShell:
.venv\\Scripts\\Activate.ps1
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

Run the seven-step portfolio scenario (this resets existing quality run history):

```bash
catalogpulse demo --yes
```

The deterministic scenario demonstrates an initial quality gap, electronics recovery and reappearance, apparel regression and recovery, and a final home-category recovery with one recurring issue deliberately left active.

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

## Historical analytics

Generate a terminal report after executing several quality runs. For a populated example, run catalogpulse demo --yes first:

```bash
catalogpulse report
```

Generate a standalone HTML dashboard with inline charts (no server required):

```bash
catalogpulse dashboard --output reports/catalogpulse.html
```

Export the report datasets for Excel or Power BI:

```bash
catalogpulse export --output-dir reports/csv
```

The dashboard is a self-contained HTML file. CSV export writes run trends, category quality, recurring listings, and run comparison datasets.

Limit the trend and recurring-listing sections to a chosen number of rows:

```bash
catalogpulse report --limit 6
```

The report contains four views:

1. **Run trends** — active findings and newly resolved findings for each completed run.
2. **Category quality** — percentage of active listings without current findings. The calculation uses the latest completed execution for each enabled rule, so selective runs do not make unexecuted categories appear healthy.
3. **Recurring listings** — listings that remain affected in the latest rule execution and have appeared in findings in at least two executions.
4. **Run comparison** — the two latest completed runs, including their scopes. Comparisons are run-scoped; if the two runs used different scopes, the counts should not be interpreted as a like-for-like benchmark.

The category score is intentionally simple and auditable:

`100 × (active listings − affected active listings) / active listings`

A listing is considered affected once per category even if it has multiple missing attributes. The score is a catalogue coverage indicator, not a weighted business or revenue score. Categories without an executed quality rule are omitted rather than assigned an assumed score.

## Finding lifecycle

Each rule is compared with its previous **completed execution**, rather than simply the immediately preceding global run. This matters when runs are selective: an electronics rule skipped by an apparel-only run is not treated as having passed.

| Status | Meaning |
|---|---|
| `new` | Finding has not appeared in the previous execution history for that rule. |
| `continuing` | Finding was active in the previous execution of that rule. |
| `resolved` | Finding was active previously but is absent now. |
| `reappearing` | Finding was previously resolved and has returned. |

Each run stores a lifecycle event for every currently active finding and for every finding newly resolved in that run. Historical rows are retained; they are not overwritten. A per-rule PostgreSQL transaction advisory lock serializes concurrent executions of the same rule so comparisons cannot race against the same predecessor.

## Inspect results with SQL

Latest lifecycle events:

```sql
SELECT
    f.run_id,
    l.external_listing_id,
    f.rule_code,
    f.observed_value AS missing_attribute,
    f.lifecycle_status
FROM quality_findings AS f
JOIN listings AS l ON l.listing_id = f.listing_id
ORDER BY f.run_id DESC, l.external_listing_id;
```

Run history and execution scope:

```sql
SELECT run_id, started_at, completed_at, status, scope
FROM quality_runs
ORDER BY run_id DESC;
```

## Performance benchmarks

Start with reproducible 10k and 100k synthetic-listing benchmarks against an isolated temporary schema in the configured PostgreSQL database:

```bash
python scripts/benchmark.py --confirm
```

Capture query plans as well:

```bash
python scripts/benchmark.py --confirm --sizes 10000 100000 1000000 --explain
```

The script creates and drops a uniquely named benchmark schema; it does not modify the normal public schema. On an 8 GB machine, start with 10k and 100k. Run the 1M case only against a disposable database with sufficient memory and disk because it can consume substantial CPU, memory and disk. The generated Markdown report records environment details, row counts, active findings, elapsed execution time and relation size. Do not publish results without rerunning them on the machine you describe.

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
