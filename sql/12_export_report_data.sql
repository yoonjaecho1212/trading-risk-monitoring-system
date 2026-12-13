
-- Project: Trading Risk Monitoring & Limit Management System
-- File: 12_export_report_data.sql
-- Purpose: Export SQL risk metrics for Excel reporting

BEGIN TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY;

-- 01. Firm Risk Report

\copy (SELECT * FROM daily_firm_risk_report ORDER BY report_date) TO 'data/processed/firm_report.csv' WITH (FORMAT CSV, HEADER TRUE, ENCODING 'UTF8');

-- 02. Desk Risk Report

\copy (SELECT * FROM daily_desk_risk_report ORDER BY report_date, desk_id) TO 'data/processed/desk_report.csv' WITH (FORMAT CSV, HEADER TRUE, ENCODING 'UTF8');

-- 03. Limit Monitoring

\copy (SELECT * FROM risk_monitoring ORDER BY risk_date, limit_id) TO 'data/processed/limit_monitoring.csv' WITH (FORMAT CSV, HEADER TRUE, ENCODING 'UTF8');

-- 04. Breach Events

\copy (SELECT * FROM risk_breach_events ORDER BY breach_start_date, limit_id, breach_event_number) TO 'data/processed/breach_events.csv' WITH (FORMAT CSV, HEADER TRUE, ENCODING 'UTF8');

-- 05. Single Name Risk

\copy (SELECT * FROM daily_single_name_risk ORDER BY position_date, desk_id, desk_exposure_rank) TO 'data/processed/single_name_risk.csv' WITH (FORMAT CSV, HEADER TRUE, ENCODING 'UTF8');

-- 06. Sector Risk

\copy (SELECT * FROM daily_sector_risk ORDER BY position_date, desk_id, sector) TO 'data/processed/sector_risk.csv' WITH (FORMAT CSV, HEADER TRUE, ENCODING 'UTF8');

-- 07. Asset Class Exposure

\copy (SELECT * FROM daily_asset_class_exposure ORDER BY position_date, asset_class) TO 'data/processed/asset_class_exposure.csv' WITH (FORMAT CSV, HEADER TRUE, ENCODING 'UTF8');

COMMIT;
