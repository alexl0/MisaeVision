-- Matcher v2: verified product groups (trigram candidates + LLM verification).
-- Lives in its own table until it is evaluated and swapped into
-- `product_matchings` (the table the API reads).

CREATE TABLE IF NOT EXISTS product_matchings_v2 (
    product_id  uuid PRIMARY KEY REFERENCES products(id) ON DELETE CASCADE,
    group_name  text NOT NULL,
    method      text NOT NULL DEFAULT 'trgm+llm',
    confidence  real,
    created_at  timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_pm_v2_group
    ON product_matchings_v2 (group_name);
