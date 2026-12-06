CREATE TABLE IF NOT EXISTS marketplaces (
    marketplace_id TEXT PRIMARY KEY,
    marketplace_name TEXT NOT NULL,
    country_code CHAR(2) NOT NULL
);

CREATE TABLE IF NOT EXISTS categories (
    category_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    category_code TEXT NOT NULL UNIQUE,
    category_name TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS listings (
    listing_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    marketplace_id TEXT NOT NULL REFERENCES marketplaces(marketplace_id),
    external_listing_id TEXT NOT NULL,
    category_id BIGINT NOT NULL REFERENCES categories(category_id),
    title TEXT,
    brand TEXT,
    price NUMERIC(12, 2),
    currency CHAR(3),
    status TEXT NOT NULL DEFAULT 'active'
        CHECK (status IN ('active', 'inactive', 'suppressed')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (marketplace_id, external_listing_id)
);

CREATE TABLE IF NOT EXISTS listing_attributes (
    listing_id BIGINT NOT NULL REFERENCES listings(listing_id) ON DELETE CASCADE,
    attribute_name TEXT NOT NULL,
    attribute_value TEXT,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (listing_id, attribute_name)
);

CREATE INDEX IF NOT EXISTS idx_listings_category_status
    ON listings (category_id, status);
CREATE INDEX IF NOT EXISTS idx_listing_attributes_name
    ON listing_attributes (attribute_name);

CREATE TABLE IF NOT EXISTS quality_rules (
    rule_code TEXT PRIMARY KEY,
    rule_name TEXT NOT NULL,
    description TEXT NOT NULL,
    category_code TEXT REFERENCES categories(category_code),
    severity TEXT NOT NULL CHECK (severity IN ('critical', 'high', 'medium', 'low')),
    sql_definition TEXT NOT NULL,
    is_enabled BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS quality_runs (
    run_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    started_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    completed_at TIMESTAMPTZ,
    status TEXT NOT NULL DEFAULT 'running'
        CHECK (status IN ('running', 'completed', 'failed')),
    scope TEXT NOT NULL DEFAULT 'all',
    error_message TEXT
);

-- A rule is compared only with its previous completed execution.
CREATE TABLE IF NOT EXISTS quality_run_rules (
    run_id BIGINT NOT NULL REFERENCES quality_runs(run_id) ON DELETE CASCADE,
    rule_code TEXT NOT NULL REFERENCES quality_rules(rule_code),
    PRIMARY KEY (run_id, rule_code)
);

CREATE TABLE IF NOT EXISTS quality_findings (
    finding_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    run_id BIGINT NOT NULL REFERENCES quality_runs(run_id) ON DELETE CASCADE,
    listing_id BIGINT NOT NULL REFERENCES listings(listing_id),
    rule_code TEXT NOT NULL REFERENCES quality_rules(rule_code),
    observed_value TEXT,
    lifecycle_status TEXT NOT NULL DEFAULT 'new'
        CHECK (lifecycle_status IN ('new', 'continuing', 'resolved', 'reappearing')),
    detected_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (run_id, listing_id, rule_code, observed_value)
);

CREATE INDEX IF NOT EXISTS idx_findings_run_rule
    ON quality_findings (run_id, rule_code);
CREATE INDEX IF NOT EXISTS idx_findings_listing
    ON quality_findings (listing_id);
CREATE INDEX IF NOT EXISTS idx_quality_rules_category_enabled
    ON quality_rules (category_code, is_enabled);
CREATE INDEX IF NOT EXISTS idx_findings_lifecycle
    ON quality_findings (lifecycle_status, run_id);

-- Safe upgrades for databases created by earlier CatalogPulse versions.
ALTER TABLE quality_rules ADD COLUMN IF NOT EXISTS sql_definition TEXT;
ALTER TABLE quality_findings ADD COLUMN IF NOT EXISTS lifecycle_status TEXT NOT NULL DEFAULT 'new';
CREATE TABLE IF NOT EXISTS quality_run_rules (
    run_id BIGINT NOT NULL REFERENCES quality_runs(run_id) ON DELETE CASCADE,
    rule_code TEXT NOT NULL REFERENCES quality_rules(rule_code),
    PRIMARY KEY (run_id, rule_code)
);
-- Preserve the prior run history when upgrading databases created before run-rule tracking.
INSERT INTO quality_run_rules (run_id, rule_code)
SELECT DISTINCT f.run_id, f.rule_code
FROM quality_findings AS f
JOIN quality_runs AS r ON r.run_id = f.run_id
WHERE r.status = 'completed'
ON CONFLICT (run_id, rule_code) DO NOTHING;
ALTER TABLE quality_findings DROP CONSTRAINT IF EXISTS quality_findings_run_id_listing_id_rule_code_key;
