"""Generate wholly simulated OHLCV; no Yahoo or local price inputs."""
import csv
from datetime import date, timedelta
from pathlib import Path
import random
import psycopg
import pandas as pd
from market_data_guards import HOLIDAYS_2026, validate_calendar, reject_splits

DB_NAME = 'trading_risk_demo_db'
ROOT = Path(__file__).resolve().parents[1]
START, END = date(2026, 1, 1), date(2026, 12, 1)
SEED = 20261212


def make_prices(ids):
    rng = random.Random(SEED)
    dates = [START + timedelta(days=i) for i in range((END-START).days)]
    dates = [d for d in dates if d.weekday() < 5 and d not in HOLIDAYS_2026]
    ids = sorted(ids)
    # All starting levels and volatilities are invented, not calibrated to observed data.
    previous = {i: rng.randint(4000, 25000) for i in ids}
    rows = []
    for day in dates:
        common = rng.gauss(0, .007)
        for i in ids:
            op = max(100, round(previous[i] * (1 + rng.gauss(0, .003))))
            close = max(100, round(op * (1 + common + rng.gauss(0, .009))))
            hi = max(op, close) + max(1, round(op * rng.uniform(.001, .009)))
            lo = max(1, min(op, close) - max(1, round(op * rng.uniform(.001, .009))))
            rows.append((i, day.isoformat(), *(f'{x//100}.{x%100:02d}0000' for x in (op, hi, lo, close)), rng.randint(100000, 10000000)))
            previous[i] = close
    return rows


def main():
    if not (ROOT/'DEMO_DATA.txt').is_file():
        raise RuntimeError('Run only inside the isolated public demo workspace.')
    with psycopg.connect(dbname=DB_NAME) as conn:
        with conn.cursor() as cur:
            cur.execute('SELECT instrument_id FROM instruments ORDER BY instrument_id')
            ids = [r[0] for r in cur.fetchall()]
    if len(ids) != 30:
        raise ValueError('Expected 30 demo instruments')
    columns = ['instrument_id','price_date','open_price','high_price','low_price','close_price','volume']
    rows = make_prices(ids)
    validate_calendar(pd.DataFrame(rows, columns=columns), ids, START, END)
    actions = ['instrument_id','ticker','action_date','action_type','action_value']
    reject_splits(pd.DataFrame(columns=actions))
    out = ROOT/'data/raw'
    out.mkdir(parents=True, exist_ok=True)
    with (out/'market_prices.csv').open('x', newline='') as f:
        w = csv.writer(f); w.writerow(columns); w.writerows(rows)
    with (out/'corporate_actions.csv').open('x', newline='') as f:
        csv.writer(f).writerow(actions)
    print(f'Generated {len(rows)} synthetic OHLCV rows; no corporate actions.', flush=True)


if __name__ == '__main__':
    main()
