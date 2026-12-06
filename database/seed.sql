INSERT INTO marketplaces (marketplace_id, marketplace_name, country_code)
VALUES ('US', 'United States', 'US'), ('UK', 'United Kingdom', 'GB'), ('DE', 'Germany', 'DE')
ON CONFLICT (marketplace_id) DO NOTHING;

INSERT INTO categories (category_code, category_name)
VALUES ('electronics', 'Electronics'), ('apparel', 'Apparel'), ('home', 'Home & Kitchen')
ON CONFLICT (category_code) DO NOTHING;

INSERT INTO listings
    (marketplace_id, external_listing_id, category_id, title, brand, price, currency)
SELECT 'US', sample.external_id, category.category_id,
       sample.title, sample.brand, sample.price, 'USD'
FROM (VALUES
    ('SYN-1001', 'Wireless Bluetooth Headphones', 'Northstar Audio', 49.99::numeric, 'electronics'),
    ('SYN-1002', 'USB-C Charging Cable', 'Northstar Audio', 12.50::numeric, 'electronics'),
    ('SYN-1003', 'Portable Bluetooth Speaker', 'Northstar Audio', 39.99::numeric, 'electronics'),
    ('SYN-2001', 'Cotton Crew T-Shirt', 'Field & Form', 18.00::numeric, 'apparel'),
    ('SYN-2002', 'Linen Casual Shirt', 'Field & Form', 32.00::numeric, 'apparel'),
    ('SYN-3001', 'Ceramic Coffee Mug', 'Hearthline', 14.00::numeric, 'home'),
    ('SYN-3002', 'Glass Water Bottle', 'Hearthline', 19.00::numeric, 'home')
) AS sample(external_id, title, brand, price, category_code)
JOIN categories AS category USING (category_code)
ON CONFLICT (marketplace_id, external_listing_id) DO NOTHING;

INSERT INTO listing_attributes (listing_id, attribute_name, attribute_value)
SELECT listing.listing_id, sample.attribute_name, sample.attribute_value
FROM (VALUES
    ('SYN-1001', 'brand', 'Northstar Audio'),
    ('SYN-1001', 'product_type', 'Headphones'),
    ('SYN-1001', 'connectivity', 'Bluetooth 5.3'),
    ('SYN-1001', 'battery_life_hours', '30'),
    ('SYN-1002', 'brand', 'Northstar Audio'),
    ('SYN-1002', 'product_type', 'Charging cable'),
    ('SYN-1002', 'connector_type', 'USB-C'),
    ('SYN-1002', 'cable_length_cm', '200'),
    ('SYN-1003', 'brand', 'Northstar Audio'),
    ('SYN-1003', 'connectivity', 'Bluetooth 5.2'),
    ('SYN-2001', 'brand', 'Field & Form'),
    ('SYN-2001', 'product_type', 'T-shirt'),
    ('SYN-2001', 'material', '100% cotton'),
    ('SYN-2001', 'size', 'M'),
    ('SYN-2002', 'brand', 'Field & Form'),
    ('SYN-2002', 'product_type', 'Shirt'),
    ('SYN-2002', 'material', 'Linen'),
    ('SYN-2002', 'size', 'L'),
    ('SYN-3001', 'brand', 'Hearthline'),
    ('SYN-3001', 'product_type', 'Mug'),
    ('SYN-3001', 'material', 'Ceramic'),
    ('SYN-3001', 'capacity_ml', '350'),
    ('SYN-3002', 'brand', 'Hearthline'),
    ('SYN-3002', 'product_type', 'Water bottle'),
    ('SYN-3002', 'material', 'Glass')
) AS sample(external_id, attribute_name, attribute_value)
JOIN listings AS listing
  ON listing.external_listing_id = sample.external_id
 AND listing.marketplace_id = 'US'
ON CONFLICT (listing_id, attribute_name) DO NOTHING;
