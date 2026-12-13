
-- Project: Trading Risk Monitoring & Limit Management System
-- File: 03_load_market_data.sql
-- Source: Yahoo Finance

BEGIN;

\copy market_prices (instrument_id, price_date, open_price, high_price, low_price, close_price, volume) FROM 'data/raw/market_prices.csv' WITH (FORMAT CSV, HEADER TRUE);

COMMIT;
