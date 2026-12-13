
-- Project: Trading Risk Monitoring & Limit Management System
-- Database: PostgreSQL 17
-- File: 01_create_tables.sql

BEGIN;

-- 01. Trading Desks

CREATE TABLE IF NOT EXISTS desks (
    desk_id INTEGER PRIMARY KEY,
    desk_name VARCHAR(50) NOT NULL UNIQUE,
    allocated_capital NUMERIC(18, 2) NOT NULL,
    base_currency CHAR(3) NOT NULL DEFAULT 'USD',

    CONSTRAINT chk_desk_capital
        CHECK (allocated_capital > 0),

    CONSTRAINT chk_desk_currency
        CHECK (base_currency = 'USD')
);


-- 02. Traders

CREATE TABLE IF NOT EXISTS traders (
    trader_id INTEGER PRIMARY KEY,
    trader_name VARCHAR(50) NOT NULL,
    desk_id INTEGER NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,

    CONSTRAINT fk_trader_desk
        FOREIGN KEY (desk_id)
        REFERENCES desks(desk_id),

    CONSTRAINT uq_trader_desk
        UNIQUE (trader_id, desk_id)
);


-- 03. Financial Instruments

CREATE TABLE IF NOT EXISTS instruments (
    instrument_id INTEGER PRIMARY KEY,
    ticker VARCHAR(15) NOT NULL UNIQUE,
    instrument_name VARCHAR(150) NOT NULL,
    instrument_type VARCHAR(20) NOT NULL,
    asset_class VARCHAR(30) NOT NULL,
    sector VARCHAR(50),
    currency CHAR(3) NOT NULL DEFAULT 'USD',
    desk_id INTEGER NOT NULL,

    CONSTRAINT fk_instrument_desk
        FOREIGN KEY (desk_id)
        REFERENCES desks(desk_id),

    CONSTRAINT chk_instrument_type
        CHECK (instrument_type IN ('STOCK', 'ETF')),

    CONSTRAINT chk_asset_class
        CHECK (asset_class IN (
            'Equity', 'Fixed Income', 'Commodity'
        )),

    CONSTRAINT chk_instrument_currency
        CHECK (currency = 'USD'),

    CONSTRAINT uq_instrument_desk
        UNIQUE (instrument_id, desk_id)
);


-- 04. Daily Market Prices

CREATE TABLE IF NOT EXISTS market_prices (
    instrument_id INTEGER NOT NULL,
    price_date DATE NOT NULL,
    open_price NUMERIC(18, 6) NOT NULL,
    high_price NUMERIC(18, 6) NOT NULL,
    low_price NUMERIC(18, 6) NOT NULL,
    close_price NUMERIC(18, 6) NOT NULL,
    volume BIGINT NOT NULL,

    PRIMARY KEY (instrument_id, price_date),

    CONSTRAINT fk_price_instrument
        FOREIGN KEY (instrument_id)
        REFERENCES instruments(instrument_id),

    CONSTRAINT chk_positive_prices
        CHECK (
            open_price > 0
            AND high_price > 0
            AND low_price > 0
            AND close_price > 0
        ),

    CONSTRAINT chk_ohlc_range
        CHECK (
            high_price >= low_price
            AND open_price BETWEEN low_price AND high_price
            AND close_price BETWEEN low_price AND high_price
        ),

    CONSTRAINT chk_volume
        CHECK (volume >= 0)
);


-- 05. Trade Transactions
-- All timestamps use New York market local time.

CREATE TABLE IF NOT EXISTS trades (
    trade_id BIGINT PRIMARY KEY,
    trade_timestamp TIMESTAMP NOT NULL,
    trade_date DATE GENERATED ALWAYS AS
        (CAST(trade_timestamp AS DATE)) STORED,

    trader_id INTEGER NOT NULL,
    instrument_id INTEGER NOT NULL,
    desk_id INTEGER NOT NULL,
    side VARCHAR(4) NOT NULL,
    quantity INTEGER NOT NULL,
    execution_price NUMERIC(18, 6) NOT NULL,

    CONSTRAINT fk_trade_trader_desk
        FOREIGN KEY (trader_id, desk_id)
        REFERENCES traders(trader_id, desk_id),

    CONSTRAINT fk_trade_instrument_desk
        FOREIGN KEY (instrument_id, desk_id)
        REFERENCES instruments(instrument_id, desk_id),

    CONSTRAINT fk_trade_market_date
        FOREIGN KEY (instrument_id, trade_date)
        REFERENCES market_prices(instrument_id, price_date),

    CONSTRAINT chk_trade_side
        CHECK (side IN ('BUY', 'SELL')),

    CONSTRAINT chk_trade_quantity
        CHECK (quantity > 0),

    CONSTRAINT chk_execution_price
        CHECK (execution_price > 0)
);


-- 06. Risk Limit Policies

CREATE TABLE IF NOT EXISTS risk_limits (
    limit_id INTEGER PRIMARY KEY,
    limit_type VARCHAR(30) NOT NULL,
    desk_id INTEGER,
    instrument_id INTEGER,
    sector VARCHAR(50),
    limit_amount NUMERIC(18, 2) NOT NULL,
    warning_threshold NUMERIC(5, 4)
        NOT NULL DEFAULT 0.8000,
    effective_from DATE NOT NULL,
    effective_to DATE,

    CONSTRAINT fk_limit_desk
        FOREIGN KEY (desk_id)
        REFERENCES desks(desk_id),

    CONSTRAINT fk_limit_instrument_desk
        FOREIGN KEY (instrument_id, desk_id)
        REFERENCES instruments(instrument_id, desk_id),

    CONSTRAINT chk_limit_type
        CHECK (limit_type IN (
            'FIRM_EXPOSURE',
            'DESK_EXPOSURE',
            'SINGLE_NAME',
            'SECTOR_EXPOSURE',
            'DAILY_LOSS'
        )),

    CONSTRAINT chk_limit_scope
        CHECK (
            (
                limit_type = 'FIRM_EXPOSURE'
                AND desk_id IS NULL
                AND instrument_id IS NULL
                AND sector IS NULL
            )
            OR
            (
                limit_type IN ('DESK_EXPOSURE', 'DAILY_LOSS')
                AND desk_id IS NOT NULL
                AND instrument_id IS NULL
                AND sector IS NULL
            )
            OR
            (
                limit_type = 'SINGLE_NAME'
                AND desk_id IS NOT NULL
                AND instrument_id IS NOT NULL
                AND sector IS NULL
            )
            OR
            (
                limit_type = 'SECTOR_EXPOSURE'
                AND desk_id IS NOT NULL
                AND instrument_id IS NULL
                AND sector IS NOT NULL
            )
        ),

    CONSTRAINT chk_limit_amount
        CHECK (limit_amount > 0),

    CONSTRAINT chk_warning_threshold
        CHECK (
            warning_threshold > 0
            AND warning_threshold < 1
        ),

    CONSTRAINT chk_limit_dates
        CHECK (
            effective_to IS NULL
            OR effective_to >= effective_from
        )
);


-- 07. Indexes

CREATE INDEX IF NOT EXISTS idx_trades_date
    ON trades(trade_date);

CREATE INDEX IF NOT EXISTS idx_trades_desk_date
    ON trades(desk_id, trade_date);

CREATE INDEX IF NOT EXISTS idx_trades_instrument_date
    ON trades(instrument_id, trade_date);

CREATE INDEX IF NOT EXISTS idx_market_prices_date
    ON market_prices(price_date);

CREATE INDEX IF NOT EXISTS idx_risk_limits_effective
    ON risk_limits(effective_from, effective_to);


COMMIT;
