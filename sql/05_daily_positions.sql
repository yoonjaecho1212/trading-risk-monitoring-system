
-- Project: Trading Risk Monitoring & Limit Management System
-- File: 05_daily_positions.sql
-- Purpose: Calculate daily positions and market exposure

BEGIN;

CREATE OR REPLACE VIEW daily_positions AS

-- 01. Aggregate daily trade quantities and values

WITH daily_trade_summary AS (

    SELECT
        trade_date,
        desk_id,
        instrument_id,

        SUM(
            CASE
                WHEN side = 'BUY' THEN quantity
                ELSE 0
            END
        ) AS buy_quantity,

        SUM(
            CASE
                WHEN side = 'SELL' THEN quantity
                ELSE 0
            END
        ) AS sell_quantity,

        SUM(
            CASE
                WHEN side = 'BUY' THEN quantity
                ELSE -quantity
            END
        ) AS net_quantity,

        SUM(
            CASE
                WHEN side = 'BUY'
                THEN quantity * execution_price
                ELSE 0
            END
        ) AS buy_value,

        SUM(
            CASE
                WHEN side = 'SELL'
                THEN quantity * execution_price
                ELSE 0
            END
        ) AS sell_value,

        COUNT(*) AS trade_count

    FROM trades

    GROUP BY
        trade_date,
        desk_id,
        instrument_id

),

-- 02. Include all market dates,
-- even when there are no transactions

daily_position_base AS (

    SELECT
        m.price_date AS position_date,
        d.desk_id,
        d.desk_name,
        i.instrument_id,
        i.ticker,
        i.instrument_type,
        i.asset_class,
        i.sector,

        m.close_price,

        COALESCE(t.buy_quantity, 0)
            AS buy_quantity,

        COALESCE(t.sell_quantity, 0)
            AS sell_quantity,

        COALESCE(t.net_quantity, 0)
            AS net_quantity,

        COALESCE(t.buy_value, 0)
            AS buy_value,

        COALESCE(t.sell_value, 0)
            AS sell_value,

        COALESCE(t.trade_count, 0)
            AS trade_count

    FROM market_prices m

    JOIN instruments i
        ON m.instrument_id = i.instrument_id

    JOIN desks d
        ON i.desk_id = d.desk_id

    LEFT JOIN daily_trade_summary t
        ON m.price_date = t.trade_date
        AND m.instrument_id = t.instrument_id
        AND i.desk_id = t.desk_id

),

-- 03. Calculate cumulative positions

position_calculation AS (

    SELECT
        *,

        SUM(net_quantity) OVER (
            PARTITION BY desk_id, instrument_id
            ORDER BY position_date
            ROWS BETWEEN UNBOUNDED PRECEDING
            AND CURRENT ROW
        ) AS position_quantity

    FROM daily_position_base

)

-- 04. Calculate daily market exposure

SELECT
    position_date,
    desk_id,
    desk_name,
    instrument_id,
    ticker,
    instrument_type,
    asset_class,
    sector,

    buy_quantity,
    sell_quantity,
    net_quantity,
    position_quantity,

    close_price,

    position_quantity * close_price
        AS market_value,

    ABS(position_quantity * close_price)
        AS gross_exposure,

    buy_value,
    sell_value,

    sell_value - buy_value
        AS net_trade_cash_flow,

    trade_count

FROM position_calculation;

COMMIT;
