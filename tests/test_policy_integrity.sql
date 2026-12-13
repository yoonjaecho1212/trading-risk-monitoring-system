-- Run after migration and seed. No lasting data changes.
BEGIN;
DO $$
DECLARE p risk_limits%ROWTYPE; new_id integer;
BEGIN
    SELECT * INTO STRICT p FROM risk_limits WHERE limit_id = 1;
    SELECT MAX(limit_id) + 1 INTO new_id FROM risk_limits;
    BEGIN
        INSERT INTO risk_limits (limit_id,limit_type,desk_id,instrument_id,sector,limit_amount,warning_threshold,effective_from,effective_to)
        VALUES (new_id,p.limit_type,p.desk_id,p.instrument_id,p.sector,p.limit_amount,p.warning_threshold,p.effective_from,p.effective_to);
        RAISE EXCEPTION 'Overlapping policy was accepted';
    EXCEPTION WHEN exclusion_violation THEN
        RAISE NOTICE 'PASS: overlapping policy rejected';
    END;
END $$;
ROLLBACK;
