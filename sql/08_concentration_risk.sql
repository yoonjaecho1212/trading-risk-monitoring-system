
-- Project: Trading Risk Monitoring & Limit Management System
-- File: 08_concentration_risk.sql
-- Purpose: Instrument and sector concentration analysis

BEGIN;


-- 01. Single Name Concentration

CREATE OR REPLACE VIEW daily_single_name_risk AS

SELECT
    p.position_date,
    p.desk_id,
    p.desk_name,
    p.instrument_id,
    p.ticker,
    p.asset_class,
    p.sector,

    p.position_quantity,
    p.close_price,
    p.market_value,
    p.gross_exposure,

    d.gross_exposure AS desk_gross_exposure,

    f.gross_exposure AS firm_gross_exposure,

    ROUND(
        p.gross_exposure
        / NULLIF(d.gross_exposure, 0) * 100,
        4
    ) AS desk_concentration_pct,

    ROUND(
        p.gross_exposure
        / NULLIF(f.gross_exposure, 0) * 100,
        4
    ) AS firm_concentration_pct,

    ROW_NUMBER() OVER (
        PARTITION BY p.position_date, p.desk_id
        ORDER BY p.gross_exposure DESC,
                 p.instrument_id
    ) AS desk_exposure_rank,

    ROW_NUMBER() OVER (
        PARTITION BY p.position_date
        ORDER BY p.gross_exposure DESC,
                 p.instrument_id
    ) AS firm_exposure_rank

FROM daily_positions p

JOIN daily_desk_exposure d
    ON p.position_date = d.position_date
    AND p.desk_id = d.desk_id

JOIN daily_firm_exposure f
    ON p.position_date = f.position_date;


-- 02. Sector Concentration
-- Direct stock exposure within Equity Desk only.
-- ETF look-through exposure is excluded.

CREATE OR REPLACE VIEW daily_sector_risk AS

SELECT
    p.position_date,
    p.desk_id,
    p.desk_name,
    p.sector,

    SUM(p.gross_exposure)
        AS sector_exposure,

    d.gross_exposure
        AS desk_gross_exposure,

    COUNT(*) FILTER (
        WHERE p.position_quantity <> 0
    ) AS active_positions,

    ROUND(
        SUM(p.gross_exposure)
        / NULLIF(d.gross_exposure, 0) * 100,
        4
    ) AS sector_concentration_pct

FROM daily_positions p

JOIN daily_desk_exposure d
    ON p.position_date = d.position_date
    AND p.desk_id = d.desk_id

WHERE p.instrument_type = 'STOCK'
    AND p.sector IS NOT NULL
    AND p.desk_id = 1

GROUP BY
    p.position_date,
    p.desk_id,
    p.desk_name,
    p.sector,
    d.gross_exposure;


-- 03. Desk Concentration Summary

CREATE OR REPLACE VIEW daily_desk_concentration AS

SELECT
    position_date,
    desk_id,
    desk_name,

    MAX(desk_gross_exposure)
        AS gross_exposure,

    COUNT(*) FILTER (
        WHERE position_quantity <> 0
    ) AS active_positions,

    MAX(ticker) FILTER (
        WHERE desk_exposure_rank = 1
          AND gross_exposure > 0
    ) AS largest_position_ticker,

    MAX(gross_exposure) FILTER (
        WHERE desk_exposure_rank = 1
    ) AS largest_position_exposure,

    MAX(desk_concentration_pct)
        AS largest_position_weight_pct,

    ROUND(
        SUM(gross_exposure) FILTER (
            WHERE desk_exposure_rank <= 5
        )
        / NULLIF(MAX(desk_gross_exposure), 0) * 100,
        4
    ) AS top5_concentration_pct,

    ROUND(
        SUM(
            POWER(
                gross_exposure
                / NULLIF(desk_gross_exposure, 0),
                2
            )
        ),
        6
    ) AS hhi

FROM daily_single_name_risk

GROUP BY
    position_date,
    desk_id,
    desk_name;


COMMIT;
