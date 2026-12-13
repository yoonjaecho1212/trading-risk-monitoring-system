"""Validation for the project's 2026 US equity/ETF trading calendar.
Calendar is deliberately bounded: extend the reviewed holiday list before using another year.
"""
from datetime import date, timedelta
import pandas as pd

HOLIDAYS_2026 = frozenset(date.fromisoformat(s) for s in (
    '2026-01-01','2026-01-19','2026-02-16','2026-04-03',
    '2026-05-25','2026-06-19','2026-07-03','2026-09-07',
    '2026-11-26','2026-12-25'))


def validate_calendar(data, instrument_ids, start, end):
    start, end = pd.Timestamp(start).date(), pd.Timestamp(end).date()
    if not date(2026,1,1) <= start < end <= date(2027,1,1):
        raise ValueError('Unsupported calendar range; review exchange holidays first.')
    expected = {start+timedelta(days=i) for i in range((end-start).days)
                if (start+timedelta(days=i)).weekday()<5 and start+timedelta(days=i) not in HOLIDAYS_2026}
    if not expected or set(data['instrument_id']) != set(instrument_ids):
        raise ValueError('Empty trading calendar or instrument coverage mismatch.')
    if data.duplicated(['instrument_id','price_date']).any():
        raise ValueError('Duplicate market prices.')
    for instrument, rows in data.groupby('instrument_id'):
        actual = set(pd.to_datetime(rows['price_date'],errors='raise').dt.date)
        if actual != expected:
            raise ValueError(f'Calendar mismatch for {instrument}: missing={sorted(expected-actual)}, unexpected={sorted(actual-expected)}')


def reject_splits(actions):
    required = {'action_type','action_value'}
    if not required.issubset(actions.columns):
        raise ValueError('Corporate action data missing required columns.')
    splits = actions.loc[actions['action_type'].eq('Stock Splits')]
    if not splits.empty:
        values = pd.to_numeric(splits['action_value'], errors='raise')
        if values.isna().any() or values.ne(0).any():
            raise ValueError('Stock split detected; split-aware price/quantity handling is not implemented.')
