CREATE TABLE IF NOT EXISTS basket_runs (
    id         serial PRIMARY KEY,
    created_at timestamptz NOT NULL DEFAULT now(),
    payload    jsonb NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_basket_runs_created ON basket_runs (created_at DESC);
