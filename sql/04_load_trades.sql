
-- Project: Trading Risk Monitoring & Limit Management System
-- File: 04_load_trades.sql
-- Source: Validated synthetic trade data

BEGIN;

\copy trades (trade_id, trade_timestamp, trader_id, instrument_id, desk_id, side, quantity, execution_price) FROM 'data/synthetic/trades.csv' WITH (FORMAT CSV, HEADER TRUE);

COMMIT;
