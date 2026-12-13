
-- Project: Trading Risk Monitoring & Limit Management System
-- File: 10_breach_detection.sql
-- Purpose: Identify and track risk limit breach events

BEGIN;


-- 01. Daily breach records

CREATE OR REPLACE VIEW risk_breaches AS

SELECT
    risk_date,
    limit_id,
    limit_type,
    desk_id,
    desk_name,
    instrument_id,
    ticker,
    sector,
    current_value,
    limit_amount,
    limit_utilization_pct,
    breach_amount,
    risk_status

FROM risk_monitoring

WHERE risk_status = 'BREACH';


-- 02. Breach event lifecycle

CREATE OR REPLACE VIEW risk_breach_events AS

WITH trading_calendar AS (

    SELECT
        price_date,

        ROW_NUMBER() OVER (
            ORDER BY price_date
        ) AS trading_day_index

    FROM (
        SELECT DISTINCT price_date
        FROM market_prices
    ) dates

),

-- Identify the previous trading day's risk status

status_history AS (

    SELECT
        r.*,
        c.trading_day_index,

        LAG(r.risk_status) OVER (
            PARTITION BY r.limit_id
            ORDER BY r.risk_date
        ) AS previous_status,

        LAG(c.trading_day_index) OVER (
            PARTITION BY r.limit_id
            ORDER BY r.risk_date
        ) AS previous_day_index

    FROM risk_monitoring r

    JOIN trading_calendar c
        ON r.risk_date = c.price_date

),

-- Flag the beginning of each new breach event

breach_flags AS (

    SELECT
        *,

        CASE
            WHEN risk_status = 'BREACH'
                AND (
                    previous_status IS DISTINCT FROM 'BREACH'
                    OR previous_day_index IS NULL
                    OR trading_day_index <> previous_day_index + 1
                )
            THEN 1

            ELSE 0

        END AS new_breach_flag

    FROM status_history

),

-- Assign a sequential event number to each breach

numbered_events AS (

    SELECT
        *,

        SUM(new_breach_flag) OVER (
            PARTITION BY limit_id
            ORDER BY risk_date
            ROWS BETWEEN UNBOUNDED PRECEDING
            AND CURRENT ROW
        ) AS breach_event_number

    FROM breach_flags

),

-- Aggregate consecutive breach days

event_summary AS (

    SELECT
        limit_id,
        breach_event_number,
        limit_type,
        desk_id,
        desk_name,
        instrument_id,
        ticker,
        sector,

        MIN(risk_date)
            AS breach_start_date,

        MAX(risk_date)
            AS last_breach_date,

        MAX(trading_day_index)
            AS last_breach_day_index,

        COUNT(*)
            AS breach_duration_days,

        MAX(current_value)
            AS peak_current_value,

        MAX(limit_utilization_pct)
            AS peak_utilization_pct,

        MAX(breach_amount)
            AS max_breach_amount,

        AVG(breach_amount)
            AS average_breach_amount

    FROM numbered_events

    WHERE risk_status = 'BREACH'

    GROUP BY
        limit_id,
        breach_event_number,
        limit_type,
        desk_id,
        desk_name,
        instrument_id,
        ticker,
        sector

),

-- Check the next market trading day for resolution

resolution_check AS (

    SELECT
        e.*,

        n.risk_date AS next_evaluation_date,

        n.risk_status AS next_risk_status,

        l.effective_to AS policy_end_date,

        c.price_date AS next_trading_date

    FROM event_summary e

    LEFT JOIN trading_calendar c
        ON c.trading_day_index =
            e.last_breach_day_index + 1

    LEFT JOIN numbered_events n
        ON n.limit_id = e.limit_id
        AND n.trading_day_index =
            e.last_breach_day_index + 1

    JOIN risk_limits l
        ON e.limit_id = l.limit_id

)

SELECT
    CONCAT(
        limit_id,
        '-',
        breach_event_number
    ) AS breach_event_id,

    limit_id,
    breach_event_number,
    limit_type,
    desk_id,
    desk_name,
    instrument_id,
    ticker,
    sector,

    breach_start_date,
    last_breach_date,

    CASE
        WHEN next_risk_status IN ('NORMAL', 'WARNING')
        THEN next_evaluation_date

        ELSE NULL

    END AS resolution_date,

    breach_duration_days,

    peak_current_value,
    peak_utilization_pct,
    max_breach_amount,

    ROUND(average_breach_amount, 2)
        AS average_breach_amount,

    CASE
        WHEN next_risk_status IN ('NORMAL', 'WARNING')
            THEN 'RESOLVED'

        WHEN next_trading_date IS NULL
            THEN 'OPEN'

        WHEN policy_end_date IS NOT NULL
            AND policy_end_date < next_trading_date
            THEN 'POLICY_EXPIRED'

        ELSE 'DATA_GAP'

    END AS event_status

FROM resolution_check;


COMMIT;
