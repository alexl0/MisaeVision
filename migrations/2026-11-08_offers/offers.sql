-- Materialized view with real offers: current price vs previous price and vs
-- the 90-day median (real discount, robust against inflated old_price).
DROP MATERIALIZED VIEW IF EXISTS product_offers;

CREATE MATERIALIZED VIEW product_offers AS
WITH latest AS (
    SELECT DISTINCT ON (product_id) product_id, price, old_price, unit_price,
           is_promotion, promotion_start, promotion_end, captured_at,
           last_seen_at
    FROM prices
    ORDER BY product_id,
             (promotion_end IS NOT NULL AND promotion_end < CURRENT_DATE),
             captured_at DESC
),
stats AS (
    SELECT product_id,
           percentile_cont(0.5) WITHIN GROUP (ORDER BY price) AS median_price,
           count(*) AS n_obs,
           (max(captured_at)::date - min(captured_at)::date) AS span_days
    FROM prices
    WHERE captured_at >= CURRENT_DATE - INTERVAL '90 days' AND price > 0
    GROUP BY product_id
),
base AS (
    SELECT p.id AS product_id, p.name, p.brand, p.supermarket, p.category_name,
           p.thumbnail_url, p.source_url, p.unit, p.is_food,
           l.price, l.old_price, l.unit_price, l.is_promotion,
           l.promotion_start, l.promotion_end, l.captured_at,
           s.median_price, s.n_obs, s.span_days,
           CASE WHEN l.old_price > l.price
                 AND (s.median_price IS NULL OR l.old_price <= s.median_price * 1.2)
                THEN 1 - l.price / l.old_price END AS old_discount,
           CASE WHEN s.n_obs >= 3 AND s.span_days >= 7 AND s.median_price > 0
                THEN 1 - l.price / s.median_price END AS hist_discount,
           CASE WHEN l.old_price > l.price
                 AND l.old_price <= COALESCE(s.median_price, l.old_price) * 1.2
                THEN l.old_price END AS old_reference,
           CASE WHEN s.n_obs >= 3 AND s.span_days >= 7 AND s.median_price > 0
                THEN s.median_price END AS hist_reference
    FROM products p
    JOIN latest l ON l.product_id = p.id
                  AND l.last_seen_at >= NOW() - INTERVAL '45 days'
    LEFT JOIN stats s ON s.product_id = p.id
    WHERE l.price > 0
      AND (l.promotion_end IS NULL OR l.promotion_end >= CURRENT_DATE)
)
SELECT product_id, name, brand, supermarket, category_name, thumbnail_url,
       source_url, unit, is_food, price, old_price, unit_price, is_promotion,
       promotion_start, promotion_end, captured_at, median_price, n_obs, span_days,
       CASE WHEN old_discount >= 0.08 THEN round(old_discount::numeric, 4) END AS old_discount,
       CASE WHEN hist_discount >= 0.08 THEN round(hist_discount::numeric, 4) END AS hist_discount,
       round(GREATEST(COALESCE(old_discount, 0), COALESCE(hist_discount, 0))::numeric, 4) AS discount,
       CASE WHEN COALESCE(old_discount, 0) >= COALESCE(hist_discount, 0)
            THEN old_reference ELSE hist_reference END AS reference_price,
       CASE WHEN COALESCE(old_discount, 0) >= COALESCE(hist_discount, 0)
            THEN 'old' ELSE 'hist' END AS reference_kind,
       round(GREATEST(
           COALESCE(old_reference - price, 0),
           COALESCE(hist_reference - price, 0)
       )::numeric, 2) AS saving_eur
FROM base
WHERE GREATEST(COALESCE(old_discount, 0), COALESCE(hist_discount, 0)) >= 0.08
  AND GREATEST(COALESCE(old_discount, 0), COALESCE(hist_discount, 0)) <= 0.85
  AND GREATEST(COALESCE(old_reference - price, 0), COALESCE(hist_reference - price, 0)) >= 0.20;

CREATE UNIQUE INDEX product_offers_pk ON product_offers(product_id);
CREATE INDEX product_offers_discount ON product_offers(discount DESC);
CREATE INDEX product_offers_sm ON product_offers(supermarket, discount DESC);
CREATE INDEX product_offers_food ON product_offers(is_food, discount DESC);
