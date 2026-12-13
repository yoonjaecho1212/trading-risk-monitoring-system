
-- Project: Trading Risk Monitoring & Limit Management System
-- File: 02_seed_master_data.sql
-- All company and trader information is fictional.

BEGIN;

-- 01. Trading Desks

INSERT INTO desks (
    desk_id,
    desk_name,
    allocated_capital,
    base_currency
)
VALUES
    (1, 'Equity',       20000000, 'USD'),
    (2, 'ETF',          15000000, 'USD'),
    (3, 'Fixed Income', 10000000, 'USD'),
    (4, 'Commodity',     5000000, 'USD');


-- 02. Traders

INSERT INTO traders (
    trader_id,
    trader_name,
    desk_id
)
VALUES
    (101, 'Trader E01', 1),
    (102, 'Trader E02', 1),
    (103, 'Trader E03', 1),
    (201, 'Trader F01', 2),
    (202, 'Trader F02', 2),
    (203, 'Trader F03', 2),
    (301, 'Trader B01', 3),
    (302, 'Trader B02', 3),
    (303, 'Trader B03', 3),
    (401, 'Trader C01', 4),
    (402, 'Trader C02', 4),
    (403, 'Trader C03', 4);


-- 03. Equity Instruments

INSERT INTO instruments (
    instrument_id,
    ticker,
    instrument_name,
    instrument_type,
    asset_class,
    sector,
    desk_id
)
VALUES
    (101, 'AAPL',  'Apple',       'STOCK', 'Equity', 'Technology', 1),
    (102, 'MSFT',  'Microsoft',   'STOCK', 'Equity', 'Technology', 1),
    (103, 'NVDA',  'NVIDIA',      'STOCK', 'Equity', 'Technology', 1),
    (104, 'AMZN',  'Amazon',      'STOCK', 'Equity', 'Consumer Discretionary', 1),
    (105, 'GOOGL', 'Alphabet',    'STOCK', 'Equity', 'Communication Services', 1),
    (106, 'META',  'Meta',        'STOCK', 'Equity', 'Communication Services', 1),
    (107, 'TSLA',  'Tesla',       'STOCK', 'Equity', 'Consumer Discretionary', 1),
    (108, 'JPM',   'JPMorgan',    'STOCK', 'Equity', 'Financials', 1),
    (109, 'XOM',   'Exxon Mobil', 'STOCK', 'Equity', 'Energy', 1),
    (110, 'UNH',   'UnitedHealth','STOCK', 'Equity', 'Health Care', 1);


-- 04. Equity ETFs

INSERT INTO instruments (
    instrument_id,
    ticker,
    instrument_name,
    instrument_type,
    asset_class,
    sector,
    desk_id
)
VALUES
    (201, 'SPY', 'S&P 500 ETF',            'ETF', 'Equity', NULL, 2),
    (202, 'QQQ', 'Nasdaq-100 ETF',         'ETF', 'Equity', NULL, 2),
    (203, 'IWM', 'Russell 2000 ETF',       'ETF', 'Equity', NULL, 2),
    (204, 'DIA', 'Dow Jones ETF',          'ETF', 'Equity', NULL, 2),
    (205, 'XLP', 'Consumer Staples ETF',   'ETF', 'Equity', 'Consumer Staples', 2),
    (206, 'XLE', 'Energy ETF',             'ETF', 'Equity', 'Energy', 2),
    (207, 'XLK', 'Technology ETF',         'ETF', 'Equity', 'Technology', 2),
    (208, 'XLF', 'Financial ETF',          'ETF', 'Equity', 'Financials', 2);


-- 05. Fixed Income ETFs

INSERT INTO instruments (
    instrument_id,
    ticker,
    instrument_name,
    instrument_type,
    asset_class,
    sector,
    desk_id
)
VALUES
    (301, 'TLT', 'Long-Term Treasury ETF', 'ETF', 'Fixed Income', NULL, 3),
    (302, 'IEF', '7-10 Year Treasury ETF', 'ETF', 'Fixed Income', NULL, 3),
    (303, 'SHY', '1-3 Year Treasury ETF',  'ETF', 'Fixed Income', NULL, 3),
    (304, 'LQD', 'Investment Grade Bond ETF', 'ETF', 'Fixed Income', NULL, 3),
    (305, 'HYG', 'High Yield Bond ETF',    'ETF', 'Fixed Income', NULL, 3),
    (306, 'BND', 'Total Bond Market ETF',  'ETF', 'Fixed Income', NULL, 3);


-- 06. Commodity Exchange-Traded Products

INSERT INTO instruments (
    instrument_id,
    ticker,
    instrument_name,
    instrument_type,
    asset_class,
    sector,
    desk_id
)
VALUES
    (401, 'GLD',  'Gold',                  'ETF', 'Commodity', NULL, 4),
    (402, 'SLV',  'Silver',                'ETF', 'Commodity', NULL, 4),
    (403, 'USO',  'Crude Oil',             'ETF', 'Commodity', NULL, 4),
    (404, 'UNG',  'Natural Gas',           'ETF', 'Commodity', NULL, 4),
    (405, 'DBC',  'Diversified Commodities','ETF', 'Commodity', NULL, 4),
    (406, 'PDBC', 'Diversified Commodities','ETF', 'Commodity', NULL, 4);


-- 07. Firm Exposure Limit

INSERT INTO risk_limits (
    limit_id,
    limit_type,
    limit_amount,
    effective_from
)
VALUES
    (1, 'FIRM_EXPOSURE', 45000000, '2026-01-01');


-- 08. Desk Exposure Limits
-- 90% of allocated capital

INSERT INTO risk_limits (
    limit_id,
    limit_type,
    desk_id,
    limit_amount,
    effective_from
)
SELECT
    100 + desk_id,
    'DESK_EXPOSURE',
    desk_id,
    allocated_capital * 0.90,
    DATE '2026-01-01'
FROM desks;


-- 09. Single Name Limits
-- 25% of allocated desk capital per instrument

INSERT INTO risk_limits (
    limit_id,
    limit_type,
    desk_id,
    instrument_id,
    limit_amount,
    effective_from
)
SELECT
    1000 + i.instrument_id,
    'SINGLE_NAME',
    i.desk_id,
    i.instrument_id,
    d.allocated_capital * 0.25,
    DATE '2026-01-01'
FROM instruments i
JOIN desks d
    ON i.desk_id = d.desk_id;


-- 10. Equity Sector Limits
-- 40% of allocated Equity Desk capital per sector

INSERT INTO risk_limits (
    limit_id,
    limit_type,
    desk_id,
    sector,
    limit_amount,
    effective_from
)
SELECT
    2000 + ROW_NUMBER() OVER (ORDER BY s.sector),
    'SECTOR_EXPOSURE',
    d.desk_id,
    s.sector,
    d.allocated_capital * 0.40,
    DATE '2026-01-01'
FROM (
    SELECT DISTINCT desk_id, sector
    FROM instruments
    WHERE desk_id = 1
      AND sector IS NOT NULL
) s
JOIN desks d
    ON s.desk_id = d.desk_id;


-- 11. Daily Loss Limits
-- 1% of allocated desk capital

INSERT INTO risk_limits (
    limit_id,
    limit_type,
    desk_id,
    limit_amount,
    effective_from
)
SELECT
    3000 + desk_id,
    'DAILY_LOSS',
    desk_id,
    allocated_capital * 0.01,
    DATE '2026-01-01'
FROM desks;

COMMIT;
