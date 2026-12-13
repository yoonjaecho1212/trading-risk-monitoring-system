from pathlib import Path
import sys
import pandas as pd
import pytest
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from market_data_guards import validate_calendar, reject_splits
import build_excel_report as report


def test_actual_market_calendar_and_actions():
    prices = pd.read_csv(ROOT/'data/raw/market_prices.csv')
    validate_calendar(prices,prices.instrument_id.unique(),'2026-01-01','2026-12-01')
    reject_splits(pd.read_csv(ROOT/'data/raw/corporate_actions.csv'))


def test_common_missing_day_rejected():
    prices = pd.DataFrame({'instrument_id':[1,2],'price_date':['2026-01-02']*2})
    with pytest.raises(ValueError,match='Calendar mismatch'):
        validate_calendar(prices,[1,2],'2026-01-02','2026-01-06')


def test_split_rejected():
    with pytest.raises(ValueError,match='Stock split detected'):
        reject_splits(pd.DataFrame({'action_type':['Stock Splits'],'action_value':[2]}))


def test_report_accepts_shorter_period_without_breaches(tmp_path,monkeypatch):
    for filename,_,_,_,date_col,_ in report.SPECS:
        df=pd.read_csv(ROOT/'data/processed'/filename)
        if date_col:
            df=df.loc[df[date_col]=='2026-01-02']
        else:
            df=df.iloc[:0]
        df.to_csv(tmp_path/filename,index=False)
    monkeypatch.setattr(report,'DATA',tmp_path)
    data=report.read_data()
    assert len(data['tblFirm'][1])==1
    assert not data['tblBreaches'][1]
    assert 'IFERROR' not in report.lookup('tblFirm','nav')


def test_report_rejects_inconsistent_counts(tmp_path,monkeypatch):
    import shutil
    for filename,*_ in report.SPECS:
        shutil.copy(ROOT/'data/processed'/filename,tmp_path/filename)
    p=tmp_path/'firm_report.csv'
    df=pd.read_csv(p); df.loc[0,'normal_limits']+=1; df.to_csv(p,index=False)
    monkeypatch.setattr(report,'DATA',tmp_path)
    with pytest.raises(ValueError,match='Daily limit status mismatch'):
        report.read_data()
