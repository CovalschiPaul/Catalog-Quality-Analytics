# Architecture

## Current implementation

CatalogPulse uses PostgreSQL as the source of truth for catalog entities and validation evidence. The Python package currently provides a thin command-line interface and connection/configuration helpers.

### Data model

- `marketplaces`: marketplace identifiers and country metadata.
- `categories`: normalized category reference data.
- `listings`: one listing per marketplace/external listing identifier.
- `listing_attributes`: flexible name/value attributes associated with a listing.
- `quality_rules`: metadata for rule definitions.
- `quality_runs`: execution-level audit records.
- `quality_findings`: listing/rule findings associated with a run.

The schema is intentionally small at this stage. It is a foundation, not a finished production data model.

## Planned execution flow

1. Select enabled rules, optionally constrained by category.
2. Create a run record with its declared scope.
3. Execute each rule against eligible listings.
4. Persist findings with the run and rule identifiers.
5. Compare a completed run with prior runs to classify finding transitions.
6. Expose aggregate quality metrics for investigation.

## Design constraints

- Rule logic should be inspectable SQL, versioned alongside the application.
- A run must record what was executed; an empty scope must not be confused with a full run.
- Finding identity must be stable across runs, while each detection remains auditable.
- Historical snapshots should be append-only.
- Benchmarks must disclose hardware, PostgreSQL version, dataset size, warm/cold cache assumptions, and query plan details.
