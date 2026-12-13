
-- Project: Trading Risk Monitoring & Limit Management System
-- File: 07_daily_pnl.sql
-- Purpose: Daily cash, NAV and price P&L calculation
-- Excludes dividends, fees, taxes and external cash flows.

BEGIN;


-- 01. Daily Desk Cash and NAV

CREATE OR REPLACE VIEW daily_desk_pnl AS

WITH cumulative_cash AS (

    SELECT
        *,

        allocated_capital
        + SUM(net_trade_cash_flow) OVER (
            PARTITION BY desk_id
            ORDER BY position_date
            ROWS BETWEEN UNBOUNDED PRECEDING
            AND CURRENT ROW
        ) AS closing_cash

    FROM daily_desk_exposure

),

nav_calculation AS (

    SELECT
        *,

        closing_cash - net_trade_cash_flow
            AS opening_cash,

        closing_cash + market_value
            AS nav

    FROM cumulative_cash

),

previous_nav_calculation AS (

    SELECT
        *,

        COALESCE(
            LAG(nav) OVER (
                PARTITION BY desk_id
                ORDER BY position_date
            ),
            allocated_capital
        ) AS previous_nav

    FROM nav_calculation

)

SELECT
    position_date,
    desk_id,
    desk_name,
    allocated_capital,

    opening_cash,
    total_buy_value,
    total_sell_value,
    net_trade_cash_flow,
    closing_cash,

    market_value,
    gross_exposure,

    previous_nav,
    nav,

    nav - previous_nav
        AS daily_price_pnl,

    nav - allocated_capital
        AS cumulative_price_pnl,

    ROUND(
        (nav - previous_nav)
        / NULLIF(previous_nav, 0) * 100,
        6
    ) AS daily_return_pct,

    ROUND(
        (nav - allocated_capital)
        / NULLIF(allocated_capital, 0) * 100,
        6
    ) AS cumulative_return_pct,

    ROUND(
        closing_cash / NULLIF(nav, 0) * 100,
        4
    ) AS cash_ratio_pct,

    trade_count

FROM previous_nav_calculation;


-- 02. Daily Firm Cash and NAV

CREATE OR REPLACE VIEW daily_firm_pnl AS

WITH firm_totals AS (

    SELECT
        position_date,

        SUM(allocated_capital)
            AS allocated_capital,

        SUM(opening_cash)
            AS opening_cash,

        SUM(total_buy_value)
            AS total_buy_value,

        SUM(total_sell_value)
            AS total_sell_value,

        SUM(net_trade_cash_flow)
            AS net_trade_cash_flow,

        SUM(closing_cash)
            AS closing_cash,

        SUM(market_value)
            AS market_value,

        SUM(gross_exposure)
            AS gross_exposure,

        SUM(previous_nav)
            AS previous_nav,

        SUM(nav)
            AS nav,

        SUM(daily_price_pnl)
            AS daily_price_pnl,

        SUM(cumulative_price_pnl)
            AS cumulative_price_pnl,

        SUM(trade_count)
            AS trade_count

    FROM daily_desk_pnl

    GROUP BY position_date

)

SELECT
    *,

    ROUND(
        daily_price_pnl
        / NULLIF(previous_nav, 0) * 100,
        6
    ) AS daily_return_pct,

    ROUND(
        cumulative_price_pnl
        / NULLIF(allocated_capital, 0) * 100,
        6
    ) AS cumulative_return_pct,

    ROUND(
        closing_cash / NULLIF(nav, 0) * 100,
        4
    ) AS cash_ratio_pct

FROM firm_totals;


COMMIT;
