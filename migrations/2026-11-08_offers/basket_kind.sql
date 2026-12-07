-- Different baskets: monthly household and weekly basic/healthy.
ALTER TABLE basket_runs ADD COLUMN IF NOT EXISTS kind text NOT NULL DEFAULT 'household';
CREATE INDEX IF NOT EXISTS idx_basket_runs_kind ON basket_runs (kind, created_at DESC);
