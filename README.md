# CatalogPulse

**Marketplace catalog quality analytics, built around PostgreSQL.**

CatalogPulse is a portfolio project for inspecting product-catalog data, applying explicit quality rules, and turning validation results into traceable findings. It uses synthetic marketplace data and is not affiliated with or connected to Amazon or any other marketplace.

## Project status

The repository is being built from a clean starting point. The first milestone establishes a reproducible PostgreSQL foundation and a small, testable validation workflow. Features will be documented only after they are implemented and tested.

## Goals

- Model listings, categories, marketplaces, and product attributes in PostgreSQL.
- Define transparent, category-aware data-quality rules.
- Run a selected subset of rules or the full rule catalogue.
- Preserve validation runs and finding history.
- Provide useful summaries for data-quality investigation.
- Test behavior with deterministic synthetic fixtures.

## Planned architecture

```text
CatalogPulse
├── database/       PostgreSQL schema, seed data, and rule SQL
├── src/catalogpulse/  CLI and application services
├── tests/          Unit and integration tests
├── scripts/        Local development utilities
└── docs/           Architecture and data dictionary
```

## Requirements

- Python 3.11+
- PostgreSQL 15+
- Docker Compose (recommended for local PostgreSQL)

## Quick start

Setup instructions will be added with the first runnable database milestone.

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
