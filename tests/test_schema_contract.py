from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_schema_defines_core_catalog_entities():
    schema = (ROOT / "database" / "schema.sql").read_text(encoding="utf-8").lower()

    for table in (
        "marketplaces",
        "categories",
        "listings",
        "listing_attributes",
        "quality_rules",
        "quality_runs",
        "quality_findings",
    ):
        assert f"create table if not exists {table}" in schema


def test_seed_data_is_synthetic_and_repeatable():
    seed = (ROOT / "database" / "seed.sql").read_text(encoding="utf-8")

    assert "SYN-1001" in seed
    assert "ON CONFLICT" in seed
