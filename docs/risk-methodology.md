# Risk engine workflow and methodology
**YOONJAECHO SECURITIES · USD end-of-day price risk**

```mermaid
%%{init: {'theme':'base','themeVariables':{'primaryColor':'#172E49','primaryTextColor':'#F1F5F9','primaryBorderColor':'#7797B9','lineColor':'#7797B9'}}}%%
flowchart TD
 A[05 Daily positions] --> B[06 Exposure aggregation]
 B --> C[07 Cash NAV and price P&L]
 A --> D[08 Concentration]
 B --> D
 B --> E[09 Effective policy matching]
 C --> E
 D --> E
 E --> F{Utilization vs policy}
 F -->|Above 100%| G[BREACH]
 F -->|Warning threshold through 100%| H[WARNING]
 F -->|Below warning threshold| I[NORMAL]
 G --> J[10 Breach event lifecycle]
 H --> J
 I --> J
 E --> K[11 Firm and desk reports]
 J --> K
 K --> L[12 Snapshot export]
```

## Financial calculations
| Metric | Calculation |
|---|---|
| Position quantity | Cumulative buy quantity minus sell quantity by desk and instrument |
| Market value | Position quantity × closing price |
| Gross exposure | Sum of absolute position market values |
| Net trade cash flow | Sell execution value minus buy execution value |
| Closing cash | Initial allocated capital plus cumulative net trade cash flow |
| NAV | Closing cash plus market value |
| Daily price P&L | Current NAV minus previous NAV (initial capital for first day) |
| Cumulative price P&L | NAV minus initial capital |
| Daily return | Daily price P&L / previous NAV × 100 |
| Cumulative return | Cumulative price P&L / initial capital × 100 |
| Single-name concentration | Instrument gross exposure / desk or firm gross exposure × 100 |
| Sector concentration | Direct Equity Desk stock sector exposure / desk gross exposure × 100 |
| Top 5 concentration | Top five instrument gross exposures / desk gross exposure × 100 |
| HHI | Sum of squared instrument gross exposure shares (fractional weights) |
| Daily loss | max(−daily price P&L, 0) |
| Utilization | Current metric / applicable limit amount × 100 |
| Remaining limit | Limit amount minus current value (can be negative) |
| Breach amount | max(current value minus limit amount, 0) |

Zero denominators produce SQL NULL where guarded by `NULLIF`. Sector analysis excludes ETF look-through. Cash and P&L exclude dividends, fees, taxes and external cash flows. Long-only, no leverage, immediate simulated settlement; no corporate action adjustment for splits (guard rejects them). Not a total-return or regulatory capital model.

## Limit evaluation
45 policies: 1 firm exposure, 4 desk exposure, 30 single name, 6 sector exposure, 4 daily loss. Match type, scope and effective dates. Status uses unrounded ratios; display rounding is separate. For the seeded 80% warning threshold: below 80% NORMAL; 80% through 100% WARNING; above 100% BREACH. Policies may define different warning thresholds.

## Event lifecycle
Consecutive breached market trading days for the same limit form one event. The next market day with NORMAL or WARNING resolves it. At end of available history the event is OPEN; if the policy ends before the next market day it is POLICY_EXPIRED; otherwise missing next evaluation is DATA_GAP. Event duration counts breached trading days, not calendar days. Peak utilization and excess are tracked separately. The public snapshot contains 87 events; this is not the count of individual daily breaches.

## Position stress scenario
The October scenario increases portfolio exposure and single-name concentration, then reduces positions in a recovery rebalance. It demonstrates limit monitoring and breach recovery; it does not apply market-price shocks or estimate market stress losses.

## Scope of validation
Independent trade checks, financial reconciliation, policy overlap rejection and boundary/heatmap tests. The local demo passed 14 Python tests and the SQL policy test before the latest validation changes; four added regression tests are pending execution. Excel and Streamlit share daily limit count and event lifecycle reconciliation. The author also confirmed the local dashboard UI. No claim of production readiness, intraday risk, VaR, stress model calibration, or cloud compatibility.
