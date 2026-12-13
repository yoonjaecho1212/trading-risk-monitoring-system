# Entity relationship diagram
**YOONJAECHO SECURITIES · PostgreSQL 17**

```mermaid
%%{init: {'theme':'base','themeVariables':{'primaryColor':'#172E49','primaryTextColor':'#F1F5F9','primaryBorderColor':'#7797B9','lineColor':'#7797B9'}}}%%
erDiagram
    DESKS ||--o{ TRADERS : assigns
    DESKS ||--o{ INSTRUMENTS : owns
    INSTRUMENTS ||--o{ MARKET_PRICES : priced_by
    TRADERS ||--o{ TRADES : executes
    INSTRUMENTS ||--o{ TRADES : traded_as
    MARKET_PRICES ||--o{ TRADES : validates_date
    DESKS o|--o{ RISK_LIMITS : scopes
    INSTRUMENTS o|--o{ RISK_LIMITS : scopes
    DESKS {
        int desk_id PK
        varchar desk_name UK
        numeric allocated_capital
        char base_currency
    }
    TRADERS {
        int trader_id PK
        varchar trader_name
        int desk_id FK
        boolean is_active
    }
    INSTRUMENTS {
        int instrument_id PK
        varchar ticker UK
        varchar instrument_name
        varchar instrument_type
        varchar asset_class
        varchar sector
        char currency
        int desk_id FK
    }
    MARKET_PRICES {
        int instrument_id PK,FK
        date price_date PK
        numeric open_price
        numeric high_price
        numeric low_price
        numeric close_price
        bigint volume
    }
    TRADES {
        bigint trade_id PK
        timestamp trade_timestamp
        date trade_date FK
        int trader_id FK
        int instrument_id FK
        int desk_id FK
        varchar side
        int quantity
        numeric execution_price
    }
    RISK_LIMITS {
        int limit_id PK
        varchar limit_type
        int desk_id FK
        int instrument_id FK
        varchar sector
        numeric limit_amount
        numeric warning_threshold
        date effective_from
        date effective_to
    }
```

Composite constraints (not fully expressed by diagram edges): trades reference `(trader_id, desk_id)`, `(instrument_id, desk_id)` and `(instrument_id, trade_date)`; risk limits reference `(instrument_id, desk_id)` and `desk_id`. No separate direct trades-to-desks foreign key. `trade_date` is generated from the timestamp. Scope-specific nullable fields are constrained by limit type. Sector is a text attribute, not a separate table. SQL 13 uses `btree_gist` and an exclusion constraint on scope plus inclusive effective date range to prevent overlapping policies.
