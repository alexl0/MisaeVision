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
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE UNIQUE INDEX idx_prices_unique_per_day ON prices(product_id, store_id, (captured_at::date));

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