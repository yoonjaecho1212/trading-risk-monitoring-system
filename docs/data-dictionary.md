# Data dictionary
**YOONJAECHO SECURITIES · Physical tables, SQL views and export schema**

Types and column names follow SQL 01; composite keys and scope constraints are described in [ERD](erd.md).

## `desks`

| Column | SQL type | Definition / constraint |
|---|---|---|
| `desk_id` | INTEGER | Trading desk identifier; PRIMARY KEY |
| `desk_name` | VARCHAR(50) | Desk name; NOT NULL UNIQUE |
| `allocated_capital` | NUMERIC(18, 2) | Initial capital in USD; NOT NULL |
| `base_currency` | CHAR(3) | Base currency; NOT NULL DEFAULT 'USD' |

## `traders`

| Column | SQL type | Definition / constraint |
|---|---|---|
| `trader_id` | INTEGER | Trader identifier; PRIMARY KEY |
| `trader_name` | VARCHAR(50) | Trader name; NOT NULL |
| `desk_id` | INTEGER | Trading desk identifier; NOT NULL |
| `is_active` | BOOLEAN | Is active; NOT NULL DEFAULT TRUE |

## `instruments`

| Column | SQL type | Definition / constraint |
|---|---|---|
| `instrument_id` | INTEGER | Instrument identifier; PRIMARY KEY |
| `ticker` | VARCHAR(15) | Ticker; NOT NULL UNIQUE |
| `instrument_name` | VARCHAR(150) | Instrument name; NOT NULL |
| `instrument_type` | VARCHAR(20) | Instrument type; NOT NULL |
| `asset_class` | VARCHAR(30) | Asset class; NOT NULL |
| `sector` | VARCHAR(50) | Sector label; nullable where applicable; nullable unless constrained |
| `currency` | CHAR(3) | Currency; NOT NULL DEFAULT 'USD' |
| `desk_id` | INTEGER | Trading desk identifier; NOT NULL |

## `market_prices`

| Column | SQL type | Definition / constraint |
|---|---|---|
| `instrument_id` | INTEGER | Instrument identifier; NOT NULL |
| `price_date` | DATE | Market session date; NOT NULL |
| `open_price` | NUMERIC(18, 6) | Open price; NOT NULL |
| `high_price` | NUMERIC(18, 6) | High price; NOT NULL |
| `low_price` | NUMERIC(18, 6) | Low price; NOT NULL |
| `close_price` | NUMERIC(18, 6) | Close price; NOT NULL |
| `volume` | BIGINT | Daily traded volume; NOT NULL |

## `trades`

| Column | SQL type | Definition / constraint |
|---|---|---|
| `trade_id` | BIGINT | Trade identifier; PRIMARY KEY |
| `trade_timestamp` | TIMESTAMP | New York market local timestamp; NOT NULL |
| `trade_date` | DATE | Generated date from trade timestamp; GENERATED ALWAYS AS |
| `trader_id` | INTEGER | Trader identifier; NOT NULL |
| `instrument_id` | INTEGER | Instrument identifier; NOT NULL |
| `desk_id` | INTEGER | Trading desk identifier; NOT NULL |
| `side` | VARCHAR(4) | BUY or SELL; NOT NULL |
| `quantity` | INTEGER | Positive units traded; NOT NULL |
| `execution_price` | NUMERIC(18, 6) | USD execution price per unit; NOT NULL |

## `risk_limits`

| Column | SQL type | Definition / constraint |
|---|---|---|
| `limit_id` | INTEGER | Policy identifier; PRIMARY KEY |
| `limit_type` | VARCHAR(30) | Limit type; NOT NULL |
| `desk_id` | INTEGER | Trading desk identifier; nullable unless constrained |
| `instrument_id` | INTEGER | Instrument identifier; nullable unless constrained |
| `sector` | VARCHAR(50) | Sector label; nullable where applicable; nullable unless constrained |
| `limit_amount` | NUMERIC(18, 2) | Policy amount in USD; NOT NULL |
| `warning_threshold` | NUMERIC(5, 4) | Fractional warning threshold; nullable unless constrained |
| `effective_from` | DATE | Inclusive start date; NOT NULL |
| `effective_to` | DATE | Inclusive end date; NULL means open-ended; nullable unless constrained |

## SQL view inventory

| View | Source |
|---|---|
| `daily_positions` | `05_daily_positions.sql` |
| `daily_desk_exposure` | `06_exposure_analysis.sql` |
| `daily_asset_class_exposure` | `06_exposure_analysis.sql` |
| `daily_firm_exposure` | `06_exposure_analysis.sql` |
| `daily_desk_pnl` | `07_daily_pnl.sql` |
| `daily_firm_pnl` | `07_daily_pnl.sql` |
| `daily_single_name_risk` | `08_concentration_risk.sql` |
| `daily_sector_risk` | `08_concentration_risk.sql` |
| `daily_desk_concentration` | `08_concentration_risk.sql` |
| `risk_monitoring` | `09_limit_monitoring.sql` |
| `risk_breaches` | `10_breach_detection.sql` |
| `risk_breach_events` | `10_breach_detection.sql` |
| `daily_firm_risk_report` | `11_daily_risk_report.sql` |
| `daily_desk_risk_report` | `11_daily_risk_report.sql` |

## CSV export columns

### `asset_class_exposure.csv`

`position_date`, `asset_class`, `market_value`, `gross_exposure`, `net_exposure`, `active_positions`, `trade_count`, `exposure_weight_pct`

### `breach_events.csv`

`breach_event_id`, `limit_id`, `breach_event_number`, `limit_type`, `desk_id`, `desk_name`, `instrument_id`, `ticker`, `sector`, `breach_start_date`, `last_breach_date`, `resolution_date`, `breach_duration_days`, `peak_current_value`, `peak_utilization_pct`, `max_breach_amount`, `average_breach_amount`, `event_status`

### `desk_report.csv`

`report_date`, `desk_id`, `desk_name`, `allocated_capital`, `opening_cash`, `closing_cash`, `market_value`, `gross_exposure`, `nav`, `daily_price_pnl`, `cumulative_price_pnl`, `daily_return_pct`, `cumulative_return_pct`, `cash_ratio_pct`, `capital_utilization_pct`, `active_positions`, `daily_turnover`, `trade_count`, `largest_position_ticker`, `largest_position_exposure`, `largest_position_weight_pct`, `top5_concentration_pct`, `hhi`, `desk_exposure_limit`, `desk_limit_utilization_pct`, `desk_exposure_status`, `daily_loss_limit`, `daily_loss`, `daily_loss_utilization_pct`, `daily_loss_status`, `evaluated_limits`, `normal_limits`, `warning_limits`, `breached_limits`, `max_limit_utilization_pct`, `overall_risk_status`

### `firm_report.csv`

`report_date`, `allocated_capital`, `closing_cash`, `market_value`, `gross_exposure`, `net_exposure`, `nav`, `daily_price_pnl`, `cumulative_price_pnl`, `daily_return_pct`, `cumulative_return_pct`, `cash_ratio_pct`, `capital_utilization_pct`, `active_positions`, `daily_turnover`, `trade_count`, `firm_exposure_limit`, `firm_limit_utilization_pct`, `firm_exposure_status`, `evaluated_limits`, `normal_limits`, `warning_limits`, `breached_limits`, `max_limit_utilization_pct`, `overall_risk_status`

### `limit_monitoring.csv`

`risk_date`, `limit_id`, `limit_type`, `desk_id`, `desk_name`, `instrument_id`, `ticker`, `sector`, `current_value`, `limit_amount`, `limit_utilization_pct`, `warning_threshold_pct`, `remaining_limit`, `breach_amount`, `risk_status`, `effective_from`, `effective_to`

### `sector_risk.csv`

`position_date`, `desk_id`, `desk_name`, `sector`, `sector_exposure`, `desk_gross_exposure`, `active_positions`, `sector_concentration_pct`

### `single_name_risk.csv`

`position_date`, `desk_id`, `desk_name`, `instrument_id`, `ticker`, `asset_class`, `sector`, `position_quantity`, `close_price`, `market_value`, `gross_exposure`, `desk_gross_exposure`, `firm_gross_exposure`, `desk_concentration_pct`, `firm_concentration_pct`, `desk_exposure_rank`, `firm_exposure_rank`
