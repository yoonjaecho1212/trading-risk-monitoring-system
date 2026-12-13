
-- Project: Trading Risk Monitoring & Limit Management System
-- File: 06_exposure_analysis.sql
-- Purpose: Desk, asset class and firm exposure analysis

BEGIN;


-- 01. Daily Desk Exposure

CREATE OR REPLACE VIEW daily_desk_exposure AS

SELECT
    p.position_date,
    p.desk_id,
    p.desk_name,
    d.allocated_capital,

    SUM(p.market_value)
        AS market_value,

    SUM(p.gross_exposure)
        AS gross_exposure,

    SUM(p.market_value)
        AS net_exposure,

    COUNT(*) FILTER (
        WHERE p.position_quantity <> 0
    ) AS active_positions,

    SUM(p.buy_value)
        AS total_buy_value,

    SUM(p.sell_value)
        AS total_sell_value,

    SUM(p.buy_value + p.sell_value)
        AS daily_turnover,

    SUM(p.net_trade_cash_flow)
        AS net_trade_cash_flow,

    SUM(p.trade_count)
        AS trade_count,

    ROUND(
        SUM(p.gross_exposure)
        / NULLIF(d.allocated_capital, 0)
        * 100,
        4
    ) AS capital_utilization_pct

FROM daily_positions p

JOIN desks d
    ON p.desk_id = d.desk_id

GROUP BY
    p.position_date,
    p.desk_id,
    p.desk_name,
    d.allocated_capital;


-- 02. Daily Asset Class Exposure

CREATE OR REPLACE VIEW daily_asset_class_exposure AS

WITH asset_exposure AS (

    SELECT
        position_date,
        asset_class,

        SUM(market_value)
            AS market_value,

        SUM(gross_exposure)
            AS gross_exposure,

        SUM(market_value)
            AS net_exposure,

        COUNT(*) FILTER (
            WHERE position_quantity <> 0
        ) AS active_positions,

        SUM(trade_count)
            AS trade_count

    FROM daily_positions

    GROUP BY
        position_date,
        asset_class

)

SELECT
    *,

    ROUND(
        gross_exposure
        / NULLIF(
            SUM(gross_exposure) OVER (
                PARTITION BY position_date
            ),
            0
        ) * 100,
        4
    ) AS exposure_weight_pct

FROM asset_exposure;


-- 03. Daily Firm Exposure

CREATE OR REPLACE VIEW daily_firm_exposure AS

SELECT
    position_date,

    SUM(allocated_capital)
        AS total_allocated_capital,

    SUM(market_value)
        AS market_value,

    SUM(gross_exposure)
        AS gross_exposure,

    SUM(net_exposure)
        AS net_exposure,

    SUM(active_positions)
        AS active_positions,

    SUM(total_buy_value)
        AS total_buy_value,

    SUM(total_sell_value)
        AS total_sell_value,

    SUM(daily_turnover)
        AS daily_turnover,

    SUM(net_trade_cash_flow)
        AS net_trade_cash_flow,

    SUM(trade_count)
        AS trade_count,

    ROUND(
        SUM(gross_exposure)
        / NULLIF(SUM(allocated_capital), 0)
        * 100,
        4
    ) AS capital_utilization_pct

FROM daily_desk_exposure

GROUP BY position_date;


COMMIT;
