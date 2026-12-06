from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_schema_defines_core_catalog_entities():
    schema = (ROOT / "database" / "schema.sql").read_text(encoding="utf-8").lower()
    for table in (
        "marketplaces", "categories", "listings", "listing_attributes",
        "quality_rules", "quality_runs", "quality_findings",
    ):
        assert f"create table if not exists {table}" in schema
    assert "sql_definition text not null" in schema
    assert "references quality_runs(run_id)" in schema


def test_rules_are_category_scoped_sql_definitions():
    rules = (ROOT / "database" / "rules.sql").read_text(encoding="utf-8")
    for code in ("REQ-ELECTRONICS-ATTRIBUTES", "REQ-APPAREL-ATTRIBUTES", "REQ-HOME-ATTRIBUTES"):
        assert code in rules
    assert rules.count("$rule$") == 6


def test_seed_data_is_synthetic_and_includes_expected_gaps():
    seed = (ROOT / "database" / "seed.sql").read_text(encoding="utf-8")
    assert "SYN-1003" in seed
    assert "SYN-2002" in seed
    assert "SYN-3002" in seed
    assert "ON CONFLICT" in seed
