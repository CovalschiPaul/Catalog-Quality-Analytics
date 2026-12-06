-- Each rule is an auditable SQL query returning listing_id and observed_value.
-- The observed value identifies the required attribute that is missing or blank.
INSERT INTO quality_rules
    (rule_code, rule_name, description, category_code, severity, sql_definition)
VALUES
(
    'REQ-ELECTRONICS-ATTRIBUTES',
    'Electronics required attributes',
    'Checks brand and product_type for active electronics listings.',
    'electronics',
    'high',
    $rule$
        SELECT l.listing_id, required.attribute_name AS observed_value
        FROM listings AS l
        JOIN categories AS c ON c.category_id = l.category_id
        CROSS JOIN (VALUES ('brand'), ('product_type')) AS required(attribute_name)
        LEFT JOIN listing_attributes AS a
          ON a.listing_id = l.listing_id
         AND a.attribute_name = required.attribute_name
        WHERE c.category_code = 'electronics'
          AND l.status = 'active'
          AND (a.attribute_value IS NULL OR btrim(a.attribute_value) = '')
        ORDER BY l.listing_id, required.attribute_name
    $rule$
),
(
    'REQ-APPAREL-ATTRIBUTES',
    'Apparel required attributes',
    'Checks brand, material and size for active apparel listings.',
    'apparel',
    'high',
    $rule$
        SELECT l.listing_id, required.attribute_name AS observed_value
        FROM listings AS l
        JOIN categories AS c ON c.category_id = l.category_id
        CROSS JOIN (VALUES ('brand'), ('material'), ('size')) AS required(attribute_name)
        LEFT JOIN listing_attributes AS a
          ON a.listing_id = l.listing_id
         AND a.attribute_name = required.attribute_name
        WHERE c.category_code = 'apparel'
          AND l.status = 'active'
          AND (a.attribute_value IS NULL OR btrim(a.attribute_value) = '')
        ORDER BY l.listing_id, required.attribute_name
    $rule$
),
(
    'REQ-HOME-ATTRIBUTES',
    'Home & Kitchen required attributes',
    'Checks brand, material and capacity_ml for active home listings.',
    'home',
    'high',
    $rule$
        SELECT l.listing_id, required.attribute_name AS observed_value
        FROM listings AS l
        JOIN categories AS c ON c.category_id = l.category_id
        CROSS JOIN (VALUES ('brand'), ('material'), ('capacity_ml')) AS required(attribute_name)
        LEFT JOIN listing_attributes AS a
          ON a.listing_id = l.listing_id
         AND a.attribute_name = required.attribute_name
        WHERE c.category_code = 'home'
          AND l.status = 'active'
          AND (a.attribute_value IS NULL OR btrim(a.attribute_value) = '')
        ORDER BY l.listing_id, required.attribute_name
    $rule$
)
ON CONFLICT (rule_code) DO UPDATE SET
    rule_name = EXCLUDED.rule_name,
    description = EXCLUDED.description,
    category_code = EXCLUDED.category_code,
    severity = EXCLUDED.severity,
    sql_definition = EXCLUDED.sql_definition,
    is_enabled = TRUE;
