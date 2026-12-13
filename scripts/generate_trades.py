
"""
Project: Trading Risk Monitoring & Limit Management System
Module: Synthetic Trade Generation

All transactions are simulated.
Historical OHLCV data is used as a price reference.
"""

from pathlib import Path
from collections import defaultdict
from datetime import datetime, time, timedelta
import random

import pandas as pd
import psycopg

from market_data_guards import reject_splits, validate_calendar


# 01. Configuration

DB_NAME = "trading_risk_demo_db"
RANDOM_SEED = 42
DAILY_TRADE_TARGET = 87

NORMAL_TARGET = 0.70
STRESS_TARGET = 0.96
RECOVERY_TARGET = 0.65

STRESS_START = "2026-10-05"
STRESS_END = "2026-10-09"
RECOVERY_DATE = "2026-10-13"

# Monetary calculations use integer micro-dollars.
PRICE_SCALE = 1_000_000

ROOT_DIR = Path(__file__).resolve().parents[1]
OUTPUT_DIR = ROOT_DIR / "data" / "synthetic"
OUTPUT_FILE = OUTPUT_DIR / "trades.csv"


# 02. Load database inputs

def load_inputs():

    with psycopg.connect(f"dbname={DB_NAME}") as conn:

        with conn.cursor() as cur:

            cur.execute("""
                SELECT desk_id, allocated_capital
                FROM desks
                ORDER BY desk_id;
            """)
            desks = cur.fetchall()

            cur.execute("""
                SELECT trader_id, desk_id
                FROM traders
                WHERE is_active = TRUE
                ORDER BY trader_id;
            """)
            traders = cur.fetchall()

            cur.execute("""
                SELECT instrument_id, ticker, desk_id
                FROM instruments
                ORDER BY instrument_id;
            """)
            instruments = cur.fetchall()

            cur.execute("""
                SELECT
                    instrument_id,
                    price_date,
                    open_price,
                    high_price,
                    low_price,
                    close_price
                FROM market_prices
                ORDER BY price_date, instrument_id;
            """)
            prices = cur.fetchall()

    if not desks or not traders or not instruments or not prices:
        raise ValueError("Required database inputs are missing.")

    return desks, traders, instruments, prices


# 03. Trade simulation engine

class TradeSimulator:

    def __init__(self, desks, traders, instruments, prices):

        self.rng = random.Random(RANDOM_SEED)

        self.capital = {
            desk_id: int(capital * PRICE_SCALE)
            for desk_id, capital in desks
        }

        self.cash = self.capital.copy()

        self.positions = defaultdict(int)
        self.desk_traders = defaultdict(list)
        self.desk_instruments = defaultdict(list)

        self.tickers = {}
        self.market_prices = defaultdict(dict)

        self.trades = []
        self.trade_id = 1

        self.daily_sequence = 0

        for trader_id, desk_id in traders:

            self.desk_traders[desk_id].append(trader_id)

        for instrument_id, ticker, desk_id in instruments:

            self.desk_instruments[desk_id].append(
                instrument_id
            )

            self.tickers[instrument_id] = ticker

        for instrument_id, date, op, hi, lo, cl in prices:

            self.market_prices[date][instrument_id] = {
                "open": int(op * PRICE_SCALE),
                "high": int(hi * PRICE_SCALE),
                "low": int(lo * PRICE_SCALE),
                "close": int(cl * PRICE_SCALE)
            }

        self.trading_dates = sorted(
            self.market_prices.keys()
        )

        self.desk_ids = sorted(self.capital.keys())

        for desk_id in self.desk_ids:

            if not self.desk_traders[desk_id]:
                raise ValueError("Desk has no active traders.")

            if not self.desk_instruments[desk_id]:
                raise ValueError("Desk has no instruments.")

        expected_instruments = set(self.tickers)

        for date in self.trading_dates:

            if set(self.market_prices[date]) != expected_instruments:
                raise ValueError(
                    f"Incomplete market prices: {date}"
                )


    # Generate synthetic execution price

    def get_execution_price(self, date, instrument_id):

        prices = self.market_prices[date][instrument_id]

        return self.rng.randint(
            prices["low"],
            prices["high"]
        )


    # Generate chronological timestamps
    # All transactions occur before 12:00 New York time.

    def get_timestamp(self, date):

        timestamp = datetime.combine(
            date,
            time(9, 30)
        ) + timedelta(seconds=self.daily_sequence)

        if timestamp.time() >= time(12, 0):
            raise ValueError("Daily timestamp limit exceeded.")

        self.daily_sequence += 1

        return timestamp


    # Calculate desk exposure using opening prices

    def desk_exposure(self, date, desk_id):

        return sum(
            self.positions[(desk_id, instrument_id)]
            * self.market_prices[date][instrument_id]["open"]

            for instrument_id
            in self.desk_instruments[desk_id]
        )


    # Execute a validated transaction

    def execute_trade(
        self,
        date,
        desk_id,
        instrument_id,
        side,
        quantity,
        price
    ):

        if instrument_id not in self.desk_instruments[desk_id]:
            raise ValueError("Instrument is not allowed for desk.")

        if side not in ("BUY", "SELL"):
            raise ValueError("Invalid trade side.")

        market = self.market_prices[date][instrument_id]

        if not market["low"] <= price <= market["high"]:
            raise ValueError("Execution price outside OHLC range.")

        quantity = int(quantity)

        if quantity <= 0:
            return False

        key = (desk_id, instrument_id)

        if side == "BUY":

            affordable_quantity = self.cash[desk_id] // price

            quantity = min(quantity, affordable_quantity)

        else:

            quantity = min(
                quantity,
                self.positions[key]
            )

        if quantity <= 0:
            return False

        trade_value = quantity * price

        if side == "BUY":

            self.cash[desk_id] -= trade_value
            self.positions[key] += quantity

        else:

            self.cash[desk_id] += trade_value
            self.positions[key] -= quantity

        if self.cash[desk_id] < 0:
            raise ValueError("Negative cash balance.")

        if self.positions[key] < 0:
            raise ValueError("Negative position.")

        trader_id = self.rng.choice(
            self.desk_traders[desk_id]
        )

        timestamp = self.get_timestamp(date)

        self.trades.append({
            "trade_id": self.trade_id,
            "trade_timestamp": timestamp,
            "trader_id": trader_id,
            "instrument_id": instrument_id,
            "desk_id": desk_id,
            "side": side,
            "quantity": quantity,
            "execution_price": (
                f"{price // PRICE_SCALE}."
                f"{price % PRICE_SCALE:06d}"
            )
        })

        self.trade_id += 1

        return True


    # Generate a normal transaction

    def generate_normal_trade(self, date):

        desk_id = self.rng.choice(self.desk_ids)

        instrument_id = self.rng.choice(
            self.desk_instruments[desk_id]
        )

        exposure = self.desk_exposure(date, desk_id)

        utilization = exposure / self.capital[desk_id]

        if utilization < NORMAL_TARGET - 0.05:
            buy_probability = 0.65

        elif utilization > NORMAL_TARGET + 0.05:
            buy_probability = 0.35

        else:
            buy_probability = 0.50

        side = (
            "BUY"
            if self.rng.random() < buy_probability
            else "SELL"
        )

        price = self.get_execution_price(
            date,
            instrument_id
        )

        trade_fraction = self.rng.uniform(
            0.002,
            0.015
        )

        trade_budget = int(
            self.capital[desk_id] * trade_fraction
        )

        quantity = max(
            1,
            trade_budget // price
        )

        return self.execute_trade(
            date,
            desk_id,
            instrument_id,
            side,
            quantity,
            price
        )


    # Portfolio target weights

    def get_target_weights(self, desk_id, stress=False):

        instrument_ids = self.desk_instruments[desk_id]

        if stress and desk_id == 1:

            concentrated_weights = {
                "NVDA": 0.32,
                "AAPL": 0.20,
                "MSFT": 0.17
            }

            remaining = [
                instrument_id
                for instrument_id in instrument_ids
                if self.tickers[instrument_id]
                not in concentrated_weights
            ]

            remaining_weight = (
                1 - sum(concentrated_weights.values())
            )

            weights = {}

            for instrument_id in instrument_ids:

                ticker = self.tickers[instrument_id]

                if ticker in concentrated_weights:

                    weights[instrument_id] = (
                        concentrated_weights[ticker]
                    )

                else:

                    weights[instrument_id] = (
                        remaining_weight / len(remaining)
                    )

            return weights

        equal_weight = 1 / len(instrument_ids)

        return {
            instrument_id: equal_weight
            for instrument_id in instrument_ids
        }


    # Rebalance desk portfolio

    def rebalance(self, date, desk_id, target, stress=False):

        weights = self.get_target_weights(
            desk_id,
            stress
        )

        target_exposure = int(
            self.capital[desk_id] * target
        )

        target_quantities = {}

        for instrument_id, weight in weights.items():

            price = self.market_prices[date][instrument_id]["open"]

            target_value = int(
                target_exposure * weight
            )

            target_quantities[instrument_id] = (
                target_value // price
            )

        # Sell first to release cash.

        for instrument_id, target_qty in target_quantities.items():

            current_qty = self.positions[
                (desk_id, instrument_id)
            ]

            if current_qty > target_qty:

                price = self.market_prices[date][instrument_id]["open"]

                self.execute_trade(
                    date,
                    desk_id,
                    instrument_id,
                    "SELL",
                    current_qty - target_qty,
                    price
                )

        # Buy remaining target positions.

        for instrument_id, target_qty in target_quantities.items():

            current_qty = self.positions[
                (desk_id, instrument_id)
            ]

            if current_qty < target_qty:

                price = self.market_prices[date][instrument_id]["open"]

                self.execute_trade(
                    date,
                    desk_id,
                    instrument_id,
                    "BUY",
                    target_qty - current_qty,
                    price
                )


    # Main simulation loop

    def run(self):

        for date in self.trading_dates:

            self.daily_sequence = 0
            date_str = date.isoformat()

            # Initial portfolio construction

            if date == self.trading_dates[0]:

                for desk_id in self.desk_ids:

                    self.rebalance(
                        date,
                        desk_id,
                        NORMAL_TARGET
                    )

            # Normal trading activity

            successful_trades = 0
            attempts = 0

            while (
                successful_trades < DAILY_TRADE_TARGET
                and attempts < DAILY_TRADE_TARGET * 5
            ):

                attempts += 1

                if self.generate_normal_trade(date):

                    successful_trades += 1

            # Stress scenario

            if STRESS_START <= date_str <= STRESS_END:

                for desk_id in self.desk_ids:

                    self.rebalance(
                        date,
                        desk_id,
                        STRESS_TARGET,
                        stress=True
                    )

                print(f"Stress scenario: {date}")

            # Recovery scenario

            if date_str == RECOVERY_DATE:

                for desk_id in self.desk_ids:

                    self.rebalance(
                        date,
                        desk_id,
                        RECOVERY_TARGET
                    )

                print(f"Recovery scenario: {date}")

        return pd.DataFrame(self.trades)


# 04. Validate generated transactions

def validate_trades(trades):

    if trades.empty:
        raise ValueError("No trades generated.")

    if trades.isna().any().any():
        raise ValueError("Missing trade values.")

    if trades["trade_id"].duplicated().any():
        raise ValueError("Duplicate trade IDs.")

    if not trades["side"].isin(["BUY", "SELL"]).all():
        raise ValueError("Invalid trade side.")

    if (trades["quantity"] <= 0).any():
        raise ValueError("Invalid trade quantity.")

    if (pd.to_numeric(trades["execution_price"]) <= 0).any():
        raise ValueError("Invalid execution price.")

    if not trades["trade_timestamp"].is_monotonic_increasing:
        raise ValueError("Transactions are not chronological.")

    print("Trade data validation: PASSED")


# 05. Main execution

def main():

    desks, traders, instruments, prices = load_inputs()
    actions = pd.read_csv(ROOT_DIR / "data" / "raw" / "corporate_actions.csv")
    reject_splits(actions)
    calendar = pd.DataFrame([(r[0], r[1]) for r in prices], columns=["instrument_id", "price_date"])
    validate_calendar(calendar, [r[0] for r in instruments], "2026-01-01", "2026-12-01")

    simulator = TradeSimulator(
        desks,
        traders,
        instruments,
        prices
    )

    trades = simulator.run()

    validate_trades(trades)

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    trades.to_csv(
        OUTPUT_FILE,
        index=False
    )

    print("\n" + "=" * 50)
    print("TRADE SIMULATION SUMMARY")
    print("=" * 50)

    print(f"Total trades: {len(trades):,}")
    print(f"Trading desks: {trades['desk_id'].nunique()}")
    print(f"Traders: {trades['trader_id'].nunique()}")
    print(f"Instruments: {trades['instrument_id'].nunique()}")
    print(f"Trading days: {trades['trade_timestamp'].dt.date.nunique()}")

    print("\nTrades by side:")
    print(trades["side"].value_counts())

    print("\nTrades by desk:")
    print(trades.groupby("desk_id").size())

    print("\nFinal desk cash balances:")

    for desk_id, cash in simulator.cash.items():

        print(
            f"Desk {desk_id}: "
            f"${cash / PRICE_SCALE:,.2f}"
        )

    print(f"\nSaved to: {OUTPUT_FILE}")

    print("\nSample data:")
    print(trades.head(10).to_string(index=False))


if __name__ == "__main__":

    main()
