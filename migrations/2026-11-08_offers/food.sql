-- Food vs non-food: non-food unit prices (EUR/kg of a phone) are meaningless.
ALTER TABLE products ADD COLUMN IF NOT EXISTS is_food boolean NOT NULL DEFAULT true;
CREATE INDEX IF NOT EXISTS idx_products_is_food ON products(is_food);
