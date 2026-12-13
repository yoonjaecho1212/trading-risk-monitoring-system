
-- Project: Trading Risk Monitoring & Limit Management System
-- File: 09_limit_monitoring.sql
-- Purpose: Daily risk limit utilization and status monitoring

BEGIN;


CREATE OR REPLACE VIEW risk_monitoring AS

-- 01. Standardize all risk metrics

WITH risk_metrics AS (

    -- Firm exposure

    SELECT
        position_date AS risk_date,
        'FIRM_EXPOSURE'::VARCHAR(30) AS limit_type,
        NULL::INTEGER AS desk_id,
        NULL::INTEGER AS instrument_id,
        NULL::VARCHAR(50) AS sector,
        gross_exposure AS current_value

    FROM daily_firm_exposure


    UNION ALL


    -- Desk exposure

    SELECT
        position_date,
        'DESK_EXPOSURE',
        desk_id,
        NULL,
        NULL,
        gross_exposure

    FROM daily_desk_exposure


    UNION ALL


    -- Single name exposure

    SELECT
        position_date,
        'SINGLE_NAME',
        desk_id,
        instrument_id,
        NULL,
        gross_exposure

    FROM daily_single_name_risk


    UNION ALL


    -- Sector exposure

    SELECT
        position_date,
        'SECTOR_EXPOSURE',
        desk_id,
        NULL,
        sector,
        sector_exposure

    FROM daily_sector_risk


    UNION ALL


    -- Daily loss

    SELECT
        position_date,
        'DAILY_LOSS',
        desk_id,
        NULL,
        NULL,
        GREATEST(-daily_price_pnl, 0)

    FROM daily_desk_pnl

),


-- 02. Match risk metrics with effective limits

matched_limits AS (

    SELECT
        m.risk_date,
        l.limit_id,
        l.limit_type,
        l.desk_id,
        l.instrument_id,
        l.sector,

        m.current_value,
        l.limit_amount,
        l.warning_threshold,
        l.effective_from,
        l.effective_to,

        m.current_value / NULLIF(l.limit_amount, 0)
            AS utilization_ratio

    FROM risk_metrics m

    JOIN risk_limits l
        ON m.limit_type = l.limit_type

        AND m.desk_id
            IS NOT DISTINCT FROM l.desk_id

        AND m.instrument_id
            IS NOT DISTINCT FROM l.instrument_id

        AND m.sector
            IS NOT DISTINCT FROM l.sector

        AND m.risk_date >= l.effective_from

        AND (
            l.effective_to IS NULL
            OR m.risk_date <= l.effective_to
        )

)


-- 03. Calculate utilization and risk status

SELECT
    m.risk_date,
    m.limit_id,
    m.limit_type,
    m.desk_id,

    COALESCE(d.desk_name, 'Firm')
        AS desk_name,

    m.instrument_id,
    i.ticker,
    m.sector,

    m.current_value,
    m.limit_amount,

    ROUND(
        m.utilization_ratio * 100, 4
    ) AS limit_utilization_pct,

    ROUND(
        m.warning_threshold * 100, 4
    ) AS warning_threshold_pct,

    m.limit_amount - m.current_value
        AS remaining_limit,

    GREATEST(
        m.current_value - m.limit_amount, 0
    ) AS breach_amount,

    CASE
        WHEN m.current_value > m.limit_amount
            THEN 'BREACH'

        WHEN m.utilization_ratio >= m.warning_threshold
            THEN 'WARNING'

        ELSE 'NORMAL'

    END AS risk_status,

    m.effective_from,
    m.effective_to

FROM matched_limits m

LEFT JOIN desks d
    ON m.desk_id = d.desk_id

LEFT JOIN instruments i
    ON m.instrument_id = i.instrument_id;


COMMIT;
