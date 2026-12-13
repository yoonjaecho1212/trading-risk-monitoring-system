
-- Project: Trading Risk Monitoring & Limit Management System
-- File: 11_daily_risk_report.sql
-- Purpose: Reporting views for the Excel risk dashboard

BEGIN;


-- 01. Firm-level Daily Risk Report

CREATE OR REPLACE VIEW daily_firm_risk_report AS

WITH daily_limit_summary AS (

    SELECT
        risk_date,

        COUNT(*) AS evaluated_limits,

        COUNT(*) FILTER (
            WHERE risk_status = 'NORMAL'
        ) AS normal_limits,

        COUNT(*) FILTER (
            WHERE risk_status = 'WARNING'
        ) AS warning_limits,

        COUNT(*) FILTER (
            WHERE risk_status = 'BREACH'
        ) AS breached_limits,

        MAX(limit_utilization_pct)
            AS max_limit_utilization_pct

    FROM risk_monitoring

    GROUP BY risk_date

)

SELECT
    p.position_date AS report_date,

    p.allocated_capital,
    p.closing_cash,
    p.market_value,
    p.gross_exposure,
    e.net_exposure,
    p.nav,

    p.daily_price_pnl,
    p.cumulative_price_pnl,
    p.daily_return_pct,
    p.cumulative_return_pct,
    p.cash_ratio_pct,

    e.capital_utilization_pct,
    e.active_positions,
    e.daily_turnover,
    p.trade_count,

    r.limit_amount AS firm_exposure_limit,
    r.limit_utilization_pct
        AS firm_limit_utilization_pct,

    r.risk_status AS firm_exposure_status,

    COALESCE(s.evaluated_limits, 0)
        AS evaluated_limits,

    COALESCE(s.normal_limits, 0)
        AS normal_limits,

    COALESCE(s.warning_limits, 0)
        AS warning_limits,

    COALESCE(s.breached_limits, 0)
        AS breached_limits,

    s.max_limit_utilization_pct,

    CASE
        WHEN s.evaluated_limits IS NULL
            THEN 'NOT_EVALUATED'

        WHEN s.breached_limits > 0
            THEN 'BREACH'

        WHEN s.warning_limits > 0
            THEN 'WARNING'

        ELSE 'NORMAL'

    END AS overall_risk_status

FROM daily_firm_pnl p

JOIN daily_firm_exposure e
    ON p.position_date = e.position_date

LEFT JOIN daily_limit_summary s
    ON p.position_date = s.risk_date

LEFT JOIN risk_monitoring r
    ON p.position_date = r.risk_date
    AND r.limit_type = 'FIRM_EXPOSURE';



-- 02. Desk-level Daily Risk Report

CREATE OR REPLACE VIEW daily_desk_risk_report AS

WITH desk_limit_summary AS (

    SELECT
        risk_date,
        desk_id,

        COUNT(*) AS evaluated_limits,

        COUNT(*) FILTER (
            WHERE risk_status = 'NORMAL'
        ) AS normal_limits,

        COUNT(*) FILTER (
            WHERE risk_status = 'WARNING'
        ) AS warning_limits,

        COUNT(*) FILTER (
            WHERE risk_status = 'BREACH'
        ) AS breached_limits,

        MAX(limit_utilization_pct)
            AS max_limit_utilization_pct

    FROM risk_monitoring

    WHERE desk_id IS NOT NULL

    GROUP BY risk_date, desk_id

)

SELECT
    p.position_date AS report_date,
    p.desk_id,
    p.desk_name,

    p.allocated_capital,
    p.opening_cash,
    p.closing_cash,
    p.market_value,
    p.gross_exposure,
    p.nav,

    p.daily_price_pnl,
    p.cumulative_price_pnl,
    p.daily_return_pct,
    p.cumulative_return_pct,
    p.cash_ratio_pct,

    e.capital_utilization_pct,
    e.active_positions,
    e.daily_turnover,
    p.trade_count,

    c.largest_position_ticker,
    c.largest_position_exposure,
    c.largest_position_weight_pct,
    c.top5_concentration_pct,
    c.hhi,

    r.limit_amount AS desk_exposure_limit,

    r.limit_utilization_pct
        AS desk_limit_utilization_pct,

    r.risk_status AS desk_exposure_status,

    loss.limit_amount AS daily_loss_limit,

    loss.current_value AS daily_loss,

    loss.limit_utilization_pct
        AS daily_loss_utilization_pct,

    loss.risk_status AS daily_loss_status,

    COALESCE(s.evaluated_limits, 0)
        AS evaluated_limits,

    COALESCE(s.normal_limits, 0)
        AS normal_limits,

    COALESCE(s.warning_limits, 0)
        AS warning_limits,

    COALESCE(s.breached_limits, 0)
        AS breached_limits,

    s.max_limit_utilization_pct,

    CASE
        WHEN s.evaluated_limits IS NULL
            THEN 'NOT_EVALUATED'

        WHEN s.breached_limits > 0
            THEN 'BREACH'

        WHEN s.warning_limits > 0
            THEN 'WARNING'

        ELSE 'NORMAL'

    END AS overall_risk_status

FROM daily_desk_pnl p

JOIN daily_desk_exposure e
    ON p.position_date = e.position_date
    AND p.desk_id = e.desk_id

JOIN daily_desk_concentration c
    ON p.position_date = c.position_date
    AND p.desk_id = c.desk_id

LEFT JOIN desk_limit_summary s
    ON p.position_date = s.risk_date
    AND p.desk_id = s.desk_id

LEFT JOIN risk_monitoring r
    ON p.position_date = r.risk_date
    AND p.desk_id = r.desk_id
    AND r.limit_type = 'DESK_EXPOSURE'

LEFT JOIN risk_monitoring loss
    ON p.position_date = loss.risk_date
    AND p.desk_id = loss.desk_id
    AND loss.limit_type = 'DAILY_LOSS';


COMMIT;
