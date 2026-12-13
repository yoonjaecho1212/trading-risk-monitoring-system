
"""
Project: Trading Risk Monitoring & Limit Management System
Module: Market Data Collection

Source: Yahoo Finance
Period: 2026-01-01 to 2026-11-30
"""

from pathlib import Path

import numpy as np
import pandas as pd
import psycopg
import yfinance as yf

from market_data_guards import validate_calendar, reject_splits


# Configuration

START_DATE = "2026-01-01"
END_DATE = "2026-12-01"

DB_NAME = "trading_risk_demo_db"

ROOT_DIR = Path(__file__).resolve().parents[1]
OUTPUT_DIR = ROOT_DIR / "data" / "raw"
OUTPUT_FILE = OUTPUT_DIR / "market_prices.csv"
ACTIONS_FILE = OUTPUT_DIR / "corporate_actions.csv"


# Load instruments from PostgreSQL

def load_instruments():

    with psycopg.connect(f"dbname={DB_NAME}") as conn:

        with conn.cursor() as cur:

            cur.execute("""
                SELECT instrument_id, ticker
                FROM instruments
                ORDER BY instrument_id;
            """)

            rows = cur.fetchall()

    instruments = pd.DataFrame(
        rows,
        columns=["instrument_id", "ticker"]
    )

    if instruments.empty:
        raise ValueError("No instruments found.")

    print(f"Instruments loaded: {len(instruments)}")

    return instruments


# Download historical market data

def fetch_market_data(instruments):

    records = []
    corporate_actions = []
    failed_tickers = []
    calendars = {}

    required_columns = [
        "Open", "High", "Low", "Close", "Volume"
    ]

    for row in instruments.itertuples(index=False):

        ticker = row.ticker
        instrument_id = row.instrument_id

        print(f"Downloading {ticker}...")

        try:

            prices = yf.Ticker(ticker).history(
                start=START_DATE,
                end=END_DATE,
                interval="1d",
                auto_adjust=False,
                actions=True,
                raise_errors=True
            )

            if "Stock Splits" not in prices.columns:
                raise ValueError("Missing stock split metadata")

            if prices.empty:
                raise ValueError("Empty market data")

            if not set(required_columns).issubset(prices.columns):
                raise ValueError("Missing OHLCV columns")

            prices = prices.reset_index()

            prices["Date"] = pd.to_datetime(
                prices["Date"]
            ).dt.date

            if prices[required_columns].isna().any().any():
                raise ValueError("Missing OHLCV values")

            if prices["Date"].duplicated().any():
                raise ValueError("Duplicate trading dates")

            if not np.isfinite(
                prices[required_columns].to_numpy(dtype=float)
            ).all():
                raise ValueError("Non-finite OHLCV values")

            calendars[ticker] = set(prices["Date"])

            # Collect corporate actions separately

            for action in [
                "Dividends",
                "Stock Splits",
                "Capital Gains"
            ]:

                if action not in prices.columns:
                    continue

                events = prices.loc[
                    prices[action].fillna(0) != 0,
                    ["Date", action]
                ]

                for event in events.itertuples(index=False, name=None):

                    corporate_actions.append({
                        "instrument_id": instrument_id,
                        "ticker": ticker,
                        "action_date": event[0],
                        "action_type": action,
                        "action_value": event[1]
                    })

            # Prepare OHLCV data

            prices = prices.rename(columns={
                "Date": "price_date",
                "Open": "open_price",
                "High": "high_price",
                "Low": "low_price",
                "Close": "close_price",
                "Volume": "volume"
            })

            prices["instrument_id"] = instrument_id

            prices = prices[[
                "instrument_id",
                "price_date",
                "open_price",
                "high_price",
                "low_price",
                "close_price",
                "volume"
            ]].copy()

            records.append(prices)

            print(f"  Success: {len(prices)} rows")

        except Exception as exc:

            failed_tickers.append(ticker)
            print(f"  FAILED: {ticker} - {exc}")

    if failed_tickers:

        raise RuntimeError(
            f"Download failed: {failed_tickers}"
        )

    # Compare trading calendars across instruments

    reference_ticker = instruments.iloc[0]["ticker"]
    reference_calendar = calendars[reference_ticker]

    for ticker, calendar in calendars.items():

        if calendar != reference_calendar:

            raise ValueError(
                f"Trading calendar mismatch: {ticker}"
            )

    market_data = pd.concat(
        records,
        ignore_index=True
    )

    actions_data = pd.DataFrame(
        corporate_actions,
        columns=[
            "instrument_id",
            "ticker",
            "action_date",
            "action_type",
            "action_value"
        ]
    )

    return market_data, actions_data


# Validate market data

def validate_market_data(data):

    if data.empty:
        raise ValueError("Market data is empty.")

    if data.isna().any().any():
        raise ValueError("Missing values detected.")

    if data.duplicated(
        subset=["instrument_id", "price_date"]
    ).any():

        raise ValueError("Duplicate market prices detected.")

    price_columns = [
        "open_price",
        "high_price",
        "low_price",
        "close_price"
    ]

    if (data[price_columns] <= 0).any().any():
        raise ValueError("Non-positive prices detected.")

    if (data["volume"] < 0).any():
        raise ValueError("Negative volume detected.")

    if (data["volume"] % 1 != 0).any():
        raise ValueError("Non-integer volume detected.")

    invalid_ohlc = (
        (data["high_price"] < data["low_price"])
        | (data["open_price"] > data["high_price"])
        | (data["open_price"] < data["low_price"])
        | (data["close_price"] > data["high_price"])
        | (data["close_price"] < data["low_price"])
    )

    if invalid_ohlc.any():
        raise ValueError("Invalid OHLC relationships detected.")

    print("Market data validation: PASSED")


# Main execution

def main():

    instruments = load_instruments()

    market_data, actions_data = fetch_market_data(
        instruments
    )

    validate_market_data(market_data)
    validate_calendar(market_data, instruments["instrument_id"], START_DATE, END_DATE)
    reject_splits(actions_data)
    print("Trading calendar and split validation: PASSED")

    market_data = market_data.sort_values(
        ["instrument_id", "price_date"]
    )

    market_data["volume"] = (
        market_data["volume"].astype("int64")
    )

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    market_data.to_csv(
        OUTPUT_FILE,
        index=False,
        float_format="%.6f"
    )

    actions_data.to_csv(
        ACTIONS_FILE,
        index=False
    )

    print("\n" + "=" * 50)
    print("MARKET DATA COLLECTION SUMMARY")
    print("=" * 50)

    print(
        f"Instruments: "
        f"{market_data['instrument_id'].nunique()}"
    )

    print(
        f"Trading days: "
        f"{market_data['price_date'].nunique()}"
    )

    print(f"Total rows: {len(market_data):,}")

    print(
        f"Start date: "
        f"{market_data['price_date'].min()}"
    )

    print(
        f"End date: "
        f"{market_data['price_date'].max()}"
    )

    print(f"Corporate actions: {len(actions_data)}")

    print(f"\nSaved to: {OUTPUT_FILE}")
    print(f"Saved to: {ACTIONS_FILE}")

    print("\nSample data:")
    print(market_data.head(10).to_string(index=False))


if __name__ == "__main__":

    raise SystemExit("Research-only downloader disabled in public demo; use generate_demo_market_data.py.")
