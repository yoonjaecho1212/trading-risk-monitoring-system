-- Existing database migration; also run after 01_create_tables.sql on new databases.
BEGIN;
CREATE EXTENSION IF NOT EXISTS btree_gist;
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conrelid = 'public.risk_limits'::regclass
          AND conname = 'ex_risk_limit_scope_period'
    ) THEN
        ALTER TABLE public.risk_limits ADD CONSTRAINT ex_risk_limit_scope_period
        EXCLUDE USING gist (
            limit_type WITH =,
            (COALESCE(desk_id, 0)) WITH =,
            (COALESCE(instrument_id, 0)) WITH =,
            (COALESCE(sector, '')) WITH =,
            (daterange(effective_from, effective_to, '[]')) WITH &&
        );
    END IF;
END $$;
COMMIT;
