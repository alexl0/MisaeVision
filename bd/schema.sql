-- MisaeVision database schema
-- PostgreSQL

CREATE EXTENSION IF NOT EXISTS "pgcrypto";
CREATE EXTENSION IF NOT EXISTS "unaccent";

CREATE TABLE stores (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(255) NOT NULL,
    chain VARCHAR(100) NOT NULL UNIQUE,
    country VARCHAR(2) NOT NULL DEFAULT 'ES',
    region VARCHAR(100),
    source_priority INT NOT NULL DEFAULT 5
);

CREATE TABLE categories (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(255) NOT NULL,
    parent_id UUID REFERENCES categories(id),
    supermarket VARCHAR(100),
    external_id VARCHAR(100)
);

CREATE TABLE products (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(500) NOT NULL,
    barcode VARCHAR(50),
    brand VARCHAR(255),
    category_id UUID REFERENCES categories(id),
    category_name VARCHAR(500),
    supermarket VARCHAR(100),
    unit VARCHAR(20),
    thumbnail_url VARCHAR(1000),
    source_url VARCHAR(1000),
    source VARCHAR(50) NOT NULL,
    source_trust DECIMAL(2,1) NOT NULL DEFAULT 0.8,
    external_id VARCHAR(100),
    created_at TIMESTAMP DEFAULT NOW(),
    UNIQUE(source, external_id)
);

CREATE TABLE prices (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    product_id UUID NOT NULL REFERENCES products(id) ON DELETE CASCADE,
    store_id UUID NOT NULL REFERENCES stores(id),
    price DECIMAL(12,2) NOT NULL,
    old_price DECIMAL(12,2),
    unit_price DECIMAL(12,4),
    old_unit_price DECIMAL(12,4),
    unit_price_source VARCHAR(20),
    currency VARCHAR(3) NOT NULL DEFAULT 'EUR',
    is_promotion BOOLEAN DEFAULT FALSE,
    promotion_details TEXT,
    promotion_start DATE,
    promotion_end DATE,
    source VARCHAR(50) NOT NULL,
    source_trust DECIMAL(2,1) NOT NULL DEFAULT 0.8,
    captured_at TIMESTAMP NOT NULL,
    created_at TIMESTAMP DEFAULT NOW(),
    -- Last time this same price was still observed unchanged.
    last_seen_at TIMESTAMP NOT NULL DEFAULT NOW()
);

-- Change-only history invariant: never store a price row identical to the
-- latest row of the same product+store. If unchanged, bump `last_seen_at`
-- and skip the INSERT. This keeps the history to real changes regardless of
-- which scraper (or future scraper) writes the data.
CREATE OR REPLACE FUNCTION prices_change_only() RETURNS trigger AS $$
DECLARE
    prev RECORD;
    v_unit VARCHAR(20);
BEGIN
    -- A price <= 0 is a parse error or a freebie: do not store it.
    IF NEW.price IS NULL OR NEW.price <= 0 THEN
        RETURN NULL;
    END IF;

    -- Invariant: unit_price is positive (some scrapers stored 0 on parse errors).
    IF NEW.unit_price IS NOT NULL AND NEW.unit_price <= 0 THEN
        NEW.unit_price := NULL;
        NEW.unit_price_source := 'none';
    END IF;

    -- Invariant: never store a unit_price when the product has no unit.
    -- Otherwise the UI would display it as €/kg or €/l (misleading).
    IF NEW.unit_price IS NOT NULL THEN
        SELECT unit INTO v_unit FROM products WHERE id = NEW.product_id;
        IF v_unit IS NULL OR v_unit = ''
           OR v_unit NOT IN ('kg', 'l', 'ud.', 'docena', 'm', 'lavado', 'cápsulas') THEN
            NEW.unit_price := NULL;
            NEW.unit_price_source := 'none';
        END IF;
    END IF;

    SELECT id, price, old_price, unit_price, old_unit_price, is_promotion,
           promotion_start, promotion_end
      INTO prev
      FROM prices
     WHERE product_id = NEW.product_id AND store_id = NEW.store_id
     ORDER BY captured_at DESC, id DESC
     LIMIT 1;

    IF FOUND
       AND NEW.price           IS NOT DISTINCT FROM prev.price
       AND NEW.old_price       IS NOT DISTINCT FROM prev.old_price
       AND NEW.unit_price      IS NOT DISTINCT FROM prev.unit_price
       AND NEW.old_unit_price  IS NOT DISTINCT FROM prev.old_unit_price
       AND NEW.is_promotion    IS NOT DISTINCT FROM prev.is_promotion
       AND NEW.promotion_start IS NOT DISTINCT FROM prev.promotion_start
       AND NEW.promotion_end   IS NOT DISTINCT FROM prev.promotion_end
    THEN
        UPDATE prices SET last_seen_at = GREATEST(last_seen_at, NEW.captured_at)
         WHERE id = prev.id;
        RETURN NULL;  -- skip the redundant INSERT
    END IF;

    NEW.last_seen_at := NEW.captured_at;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_prices_change_only
BEFORE INSERT ON prices
FOR EACH ROW EXECUTE FUNCTION prices_change_only();


CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    identity_hash VARCHAR(64) NOT NULL UNIQUE,
    trust_score DECIMAL(2,1) NOT NULL DEFAULT 0.3,
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE TABLE matchings (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    group_id UUID NOT NULL,
    product_id UUID NOT NULL REFERENCES products(id) ON DELETE CASCADE,
    matched_at TIMESTAMP DEFAULT NOW(),
    UNIQUE(product_id)
);

CREATE INDEX idx_matchings_group ON matchings(group_id);

CREATE INDEX idx_prices_product_store ON prices(product_id, store_id);
CREATE INDEX idx_prices_captured_at ON prices(captured_at);
CREATE INDEX idx_products_barcode ON products(barcode);
CREATE INDEX idx_products_name ON products(name);
CREATE INDEX idx_products_external ON products(source, external_id);

-- ── Shared shopping lists (no accounts; capability token) ────────────────
CREATE TABLE lists (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    token_hash BYTEA NOT NULL UNIQUE,          -- SHA-256 of the capability token
    name VARCHAR(120) NOT NULL DEFAULT 'Mi lista',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    expires_at TIMESTAMPTZ NOT NULL DEFAULT NOW() + INTERVAL '90 days'
);

CREATE TABLE list_items (
    list_id UUID NOT NULL REFERENCES lists(id) ON DELETE CASCADE,
    product_id UUID NOT NULL REFERENCES products(id) ON DELETE CASCADE,
    quantity INT NOT NULL DEFAULT 1,
    checked BOOLEAN NOT NULL DEFAULT FALSE,
    added_by VARCHAR(60),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (list_id, product_id)
);

CREATE INDEX idx_list_items_list ON list_items(list_id);
-- ── Search performance (2026-11-04) ────────────────────────────────────────
-- IMMUTABLE wrapper so unaccent() can be indexed (pg_trgm required).
CREATE OR REPLACE FUNCTION immutable_unaccent(text) RETURNS text
  LANGUAGE sql IMMUTABLE PARALLEL SAFE AS
  $$ SELECT public.unaccent('public.unaccent', $1) $$;
CREATE INDEX IF NOT EXISTS idx_products_name_norm_trgm
  ON products USING gin (immutable_unaccent(lower(name)) gin_trgm_ops);
CREATE INDEX IF NOT EXISTS idx_products_brand_norm_trgm
  ON products USING gin (immutable_unaccent(lower(brand)) gin_trgm_ops);
CREATE INDEX IF NOT EXISTS idx_products_supermarket_norm_trgm
  ON products USING gin (immutable_unaccent(lower(supermarket)) gin_trgm_ops);


-- Invariante: si un producto pierde la unidad, sus precios no pueden conservar
-- unit_price (el trigger de prices solo cubre INSERT).
CREATE OR REPLACE FUNCTION products_unit_guard() RETURNS trigger AS $$
BEGIN
    IF NEW.unit IS NOT NULL AND NEW.unit <> ''
       AND NEW.unit NOT IN ('kg', 'l', 'ud.', 'docena', 'm', 'lavado', 'cápsulas') THEN
        NEW.unit := NULL;
    END IF;
    IF (NEW.unit IS NULL OR NEW.unit = '')
       AND OLD.unit IS DISTINCT FROM NEW.unit THEN
        UPDATE prices SET unit_price = NULL, unit_price_source = 'none'
         WHERE product_id = NEW.id AND unit_price IS NOT NULL;
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_products_unit_guard ON products;
CREATE TRIGGER trg_products_unit_guard
BEFORE UPDATE OF unit ON products
FOR EACH ROW EXECUTE FUNCTION products_unit_guard();
