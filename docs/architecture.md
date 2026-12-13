# System architecture
**YOONJAECHO SECURITIES · Risk Management Division · Fictional public demo**

The public demo uses independently simulated prices and trades. PostgreSQL 17 is the calculation layer; CSV is the snapshot interface to Excel and Streamlit. Neither reporting client requires a running database to read the exported snapshot.

```mermaid
%%{init: {'theme':'base','themeVariables':{'primaryColor':'#172E49','primaryTextColor':'#F1F5F9','primaryBorderColor':'#7797B9','lineColor':'#7797B9','secondaryColor':'#10243D','tertiaryColor':'#2C4561'}}}%%
flowchart TD
  A[Seeded master data] --> B[(PostgreSQL 17)]
  C[Synthetic OHLCV generator] --> D[Market prices CSV]
  D --> B
  B --> E[Trade simulator]
  E --> F[Independent trade validator]
  F --> G[Trade ledger CSV]
  G --> B
  B --> H[14 SQL risk views]
  H --> I[7 CSV exports - consistent snapshot]
  I --> J[Excel daily risk report]
  I --> K[Streamlit monitoring dashboard]
  D --> L[Independent Python regression tests]
  G --> L
  I --> L
```

## Data pipeline
| Stage | Implementation | Output / control |
|---|---|---|
| Schema and master data | SQL 01, 13, 02 | Six tables, scope constraints, 45 policies |
| Price simulation | `generate_demo_market_data.py` | 6,870 OHLCV rows; seed 20261212; no corporate actions |
| Market ingestion | SQL 03 | Validated price table |
| Trade simulation | `generate_trades.py` | Seed 42; 20,131 trades in verified demo build |
| Independent validation | `validate_trades.py` | 11 checks including cash, positions and execution price range |
| Trade ingestion | SQL 04 | Trade ledger |
| Risk calculation | SQL 05–11 | 14 views |
| Export | SQL 12 | Seven CSV files, repeatable-read read-only transaction |
| Reporting | `build_excel_report.py`, `risk_dashboard.py` | 13 workbook sheets; seven web menus |
| Verification | `tests/` | 18 Python tests passed; Excel rebuild and CSV/workbook structure checks passed; SQL overlap rejection test passed in the earlier local build |

## Verified public demo snapshot
2026-01-02 through 2026-11-30; 229 market days; 4 desks; 12 traders; 30 instruments; 10,305 limit evaluations; 87 breach events; 20,468 exported rows. These figures are from the successful local demo build log, not the private research dataset. They are not guaranteed for other seeds or periods.

## Boundaries
End-of-day batch monitoring, not streaming or order blocking. No actual client or firm data. Real ticker labels are illustrative; simulated prices are not calibrated to observed prices. Local PostgreSQL rebuild and local dashboard verified by the project author; cloud deployment not yet verified.
