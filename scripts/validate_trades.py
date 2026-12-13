
"""
Independent validation of synthetic trade data.
"""

from pathlib import Path
from collections import defaultdict
from decimal import Decimal

import pandas as pd
import psycopg


ROOT_DIR = Path(__file__).resolve().parents[1]
TRADE_FILE = ROOT_DIR / "data" / "synthetic" / "trades.csv"

DB_NAME = "trading_risk_demo_db"


def main():

    trades = pd.read_csv(
        TRADE_FILE,
        dtype={"execution_price": str},
        parse_dates=["trade_timestamp"]
    )

    if trades.empty:
        raise ValueError("Empty trade dataset.")

    if trades.isna().any().any():
        raise ValueError("Missing trade values.")

    if trades["trade_id"].duplicated().any():
        raise ValueError("Duplicate trade IDs.")

    with psycopg.connect(f"dbname={DB_NAME}") as conn:

        with conn.cursor() as cur:

            cur.execute("""
                SELECT desk_id, allocated_capital
                FROM desks;
            """)
            initial_capital = dict(cur.fetchall())

            cur.execute("""
                SELECT trader_id, desk_id
                FROM traders
                WHERE is_active = TRUE;
            """)
            trader_desks = dict(cur.fetchall())

            cur.execute("""
                SELECT instrument_id, desk_id
                FROM instruments;
            """)
            instrument_desks = dict(cur.fetchall())

            cur.execute("""
                SELECT
                    instrument_id,
                    price_date,
                    low_price,
                    high_price
                FROM market_prices;
            """)

            market_prices = {
                (instrument_id, date): (low, high)
                for instrument_id, date, low, high
                in cur.fetchall()
            }

    cash = initial_capital.copy()

    positions = defaultdict(int)

    minimum_cash = cash.copy()

    errors = []

    checks = {
        "invalid_side": 0,
        "invalid_quantity": 0,
        "invalid_price": 0,
        "invalid_desk": 0,
        "invalid_trader": 0,
        "invalid_instrument": 0,
        "missing_market_price": 0,
        "price_outside_range": 0,
        "invalid_trading_time": 0,
        "negative_cash": 0,
        "negative_position": 0
    }

    def record_error(trade_id, error_type):

        checks[error_type] += 1
        errors.append((trade_id, error_type))

    trades = trades.sort_values(
        ["trade_timestamp", "trade_id"]
    )

    for row in trades.itertuples(index=False):

        trade_id = row.trade_id
        desk_id = row.desk_id
        instrument_id = row.instrument_id

        quantity = row.quantity
        price = Decimal(row.execution_price)

        trade_date = row.trade_timestamp.date()
        trade_time = row.trade_timestamp.time()

        invalid = False

        # Validate transaction fields

        if row.side not in ("BUY", "SELL"):
            record_error(trade_id, "invalid_side")
            invalid = True

        if quantity <= 0 or int(quantity) != quantity:
            record_error(trade_id, "invalid_quantity")
            invalid = True

        if not price.is_finite() or price <= 0:
            record_error(trade_id, "invalid_price")
            invalid = True

        # Validate desk and instrument relationships

        if desk_id not in initial_capital:
            record_error(trade_id, "invalid_desk")
            invalid = True

        if trader_desks.get(row.trader_id) != desk_id:
            record_error(trade_id, "invalid_trader")
            invalid = True

        if instrument_desks.get(instrument_id) != desk_id:
            record_error(trade_id, "invalid_instrument")
            invalid = True

        # Validate market price range

        market_key = (instrument_id, trade_date)

        if market_key not in market_prices:

            record_error(
                trade_id, "missing_market_price"
            )
            invalid = True

        elif price.is_finite():

            low, high = market_prices[market_key]

            if not low <= price <= high:

                record_error(
                    trade_id, "price_outside_range"
                )
                invalid = True

        # Simulation trades must occur between
        # 09:30 and 12:00 New York local time.

        if not (
            pd.Timestamp("09:30:00").time()
            <= trade_time
            < pd.Timestamp("12:00:00").time()
        ):

            record_error(
                trade_id, "invalid_trading_time"
            )
            invalid = True

        if invalid:
            continue

        # Independently reconstruct cash and positions

        quantity = int(quantity)

        position_key = (desk_id, instrument_id)

        trade_value = quantity * price

        if row.side == "BUY":

            cash[desk_id] -= trade_value
            positions[position_key] += quantity

        else:

            cash[desk_id] += trade_value
            positions[position_key] -= quantity

        minimum_cash[desk_id] = min(
            minimum_cash[desk_id],
            cash[desk_id]
        )

        if cash[desk_id] < 0:
            record_error(trade_id, "negative_cash")

        if positions[position_key] < 0:
            record_error(trade_id, "negative_position")

    print("=" * 50)
    print("INDEPENDENT TRADE VALIDATION")
    print("=" * 50)

    print(f"Total trades: {len(trades):,}")

    print("\nValidation results:")

    for check, count in checks.items():

        status = "PASS" if count == 0 else "FAIL"

        print(f"{check}: {count} [{status}]")

    print("\nFinal cash balances:")

    for desk_id in sorted(cash):

        print(
            f"Desk {desk_id}: "
            f"${cash[desk_id]:,.2f}"
        )

    print("\nMinimum historical cash balances:")

    for desk_id in sorted(minimum_cash):

        print(
            f"Desk {desk_id}: "
            f"${minimum_cash[desk_id]:,.2f}"
        )

    print(
        f"\nMinimum final position: "
        f"{min(positions.values(), default=0)}"
    )

    if errors:

        print("\nFirst 20 errors:")

        for error in errors[:20]:
            print(error)

        raise ValueError(
            f"Validation failed: {len(errors)} violations."
        )

    print("\nALL VALIDATION CHECKS PASSED")


if __name__ == "__main__":
    main()
