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

-- Additional complete synthetic listings make category scores more representative.
INSERT INTO listings
    (marketplace_id, external_listing_id, category_id, title, brand, price, currency)
SELECT 'US', sample.external_id, category.category_id,
       sample.title, sample.brand, sample.price, 'USD'
FROM (VALUES
    ('SYN-1004', 'Over-Ear Studio Headphones', 'Northstar Audio', 79.99::numeric, 'electronics'),
    ('SYN-1005', 'Compact Bluetooth Earbuds', 'Northstar Audio', 34.99::numeric, 'electronics'),
    ('SYN-2003', 'Everyday Oxford Shirt', 'Field & Form', 39.00::numeric, 'apparel'),
    ('SYN-2004', 'Relaxed Fit Chinos', 'Field & Form', 44.00::numeric, 'apparel'),
    ('SYN-2005', 'Merino Wool Sweater', 'Field & Form', 59.00::numeric, 'apparel'),
    ('SYN-3003', 'Insulated Travel Tumbler', 'Hearthline', 24.00::numeric, 'home'),
    ('SYN-3004', 'Stoneware Serving Bowl', 'Hearthline', 28.00::numeric, 'home'),
    ('SYN-3005', 'Glass Storage Jar', 'Hearthline', 16.00::numeric, 'home')
) AS sample(external_id, title, brand, price, category_code)
JOIN categories AS category USING (category_code)
ON CONFLICT (marketplace_id, external_listing_id) DO NOTHING;

INSERT INTO listing_attributes (listing_id, attribute_name, attribute_value)
SELECT listing.listing_id, sample.attribute_name, sample.attribute_value
FROM (VALUES
    ('SYN-1004', 'brand', 'Northstar Audio'),
    ('SYN-1004', 'product_type', 'Headphones'),
    ('SYN-1004', 'connectivity', 'Wired'),
    ('SYN-1004', 'battery_life_hours', 'N/A'),
    ('SYN-1005', 'brand', 'Northstar Audio'),
    ('SYN-1005', 'product_type', 'Earbuds'),
    ('SYN-1005', 'connectivity', 'Bluetooth 5.3'),
    ('SYN-1005', 'battery_life_hours', '8'),
    ('SYN-2003', 'brand', 'Field & Form'),
    ('SYN-2003', 'product_type', 'Shirt'),
    ('SYN-2003', 'material', 'Cotton'),
    ('SYN-2003', 'size', 'L'),
    ('SYN-2004', 'brand', 'Field & Form'),
    ('SYN-2004', 'product_type', 'Trousers'),
    ('SYN-2004', 'material', 'Cotton twill'),
    ('SYN-2004', 'size', '32'),
    ('SYN-2005', 'brand', 'Field & Form'),
    ('SYN-2005', 'product_type', 'Sweater'),
    ('SYN-2005', 'material', 'Merino wool'),
    ('SYN-2005', 'size', 'M'),
    ('SYN-3003', 'brand', 'Hearthline'),
    ('SYN-3003', 'product_type', 'Travel tumbler'),
    ('SYN-3003', 'material', 'Stainless steel'),
    ('SYN-3003', 'capacity_ml', '450'),
    ('SYN-3004', 'brand', 'Hearthline'),
    ('SYN-3004', 'product_type', 'Serving bowl'),
    ('SYN-3004', 'material', 'Stoneware'),
    ('SYN-3004', 'capacity_ml', '1200'),
    ('SYN-3005', 'brand', 'Hearthline'),
    ('SYN-3005', 'product_type', 'Storage jar'),
    ('SYN-3005', 'material', 'Glass'),
    ('SYN-3005', 'capacity_ml', '900')
) AS sample(external_id, attribute_name, attribute_value)
JOIN listings AS listing
  ON listing.external_listing_id = sample.external_id
 AND listing.marketplace_id = 'US'
ON CONFLICT (listing_id, attribute_name) DO NOTHING;
