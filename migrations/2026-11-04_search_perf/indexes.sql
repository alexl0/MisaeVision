-- Search performance: normalized trigram indexes for name/brand/supermarket.
-- unaccent() is STABLE, so it cannot be indexed directly; this IMMUTABLE
-- wrapper is the standard workaround. Requires the pg_trgm extension.

CREATE EXTENSION IF NOT EXISTS pg_trgm;

CREATE OR REPLACE FUNCTION immutable_unaccent(text) RETURNS text
  LANGUAGE sql IMMUTABLE PARALLEL SAFE AS
  $$ SELECT public.unaccent('public.unaccent', $1) $$;

CREATE INDEX IF NOT EXISTS idx_products_name_norm_trgm
  ON products USING gin (immutable_unaccent(lower(name)) gin_trgm_ops);
CREATE INDEX IF NOT EXISTS idx_products_brand_norm_trgm
  ON products USING gin (immutable_unaccent(lower(brand)) gin_trgm_ops);
CREATE INDEX IF NOT EXISTS idx_products_supermarket_norm_trgm
  ON products USING gin (immutable_unaccent(lower(supermarket)) gin_trgm_ops);

ANALYZE products;
