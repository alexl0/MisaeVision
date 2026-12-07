-- unit_price must be positive. Some scrapers stored 0 when they could not
-- parse the web value, which sorted first when ordering by €/kg.
CREATE OR REPLACE FUNCTION prices_change_only() RETURNS trigger AS $$
DECLARE
    prev RECORD;
    v_unit VARCHAR(20);
BEGIN
    -- A price <= 0 is a parse error or a freebie: do not store it.
    IF NEW.price IS NULL OR NEW.price <= 0 THEN
        RETURN NULL;
    END IF;

    IF NEW.unit_price IS NOT NULL AND NEW.unit_price <= 0 THEN
        NEW.unit_price := NULL;
        NEW.unit_price_source := 'none';
    END IF;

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
        RETURN NULL;
    END IF;

    NEW.last_seen_at := NEW.captured_at;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

UPDATE prices SET unit_price = NULL, unit_price_source = 'none'
WHERE unit_price IS NOT NULL AND unit_price <= 0;

-- Unit price without unit (old rows from before the trigger guard).
UPDATE prices pr SET unit_price = NULL, unit_price_source = 'none'
FROM products p
WHERE p.id = pr.product_id AND pr.unit_price IS NOT NULL
  AND (p.unit IS NULL OR p.unit = '');

-- Non-positive prices (freebies/testers): drop the observation.
DELETE FROM prices WHERE price IS NULL OR price <= 0;
