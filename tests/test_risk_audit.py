from pathlib import Path
from decimal import Decimal
import sys
import csv
from collections import Counter
import pandas as pd
import pytest
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from risk_ui_logic import status_heatmap, validate_report_keys

def read(name):
    with (ROOT/'data'/'processed'/name).open(newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))

def test_limit_status_exact():
    rows=read('limit_monitoring.csv')
    assert len(rows)==10305
    assert len({(r['risk_date'],r['limit_id']) for r in rows})==len(rows)
    for r in rows:
        v, lim, warn=map(Decimal,(r['current_value'],r['limit_amount'],r['warning_threshold_pct']))
        assert lim>0
        expected='BREACH' if v>lim else 'WARNING' if v*100>=lim*warn else 'NORMAL'
        assert r['risk_status']==expected
        assert Decimal(r['breach_amount'])==max(v-lim,0)

def test_report_totals():
    firm=read('firm_report.csv'); desk=read('desk_report.csv'); events=read('breach_events.csv'); limits=read('limit_monitoring.csv')
    assert len(firm)==229 and len(desk)==916
    assert sum(int(r['evaluated_limits']) for r in firm)==len(limits)==10305
    assert sum(int(r['evaluated_limits']) for r in desk)==sum(bool(r['desk_id']) for r in limits)
    breaches=[r for r in limits if r['risk_status']=='BREACH']
    assert sum(int(r['breached_limits']) for r in firm)==len(breaches)
    assert sum(int(r['breached_limits']) for r in desk)==sum(bool(r['desk_id']) for r in breaches)
    assert sum(int(r['breach_duration_days']) for r in events)==len(breaches)
    assert all(r['event_status'] in ('OPEN','RESOLVED','DATA_GAP','POLICY_EXPIRED') for r in events)
    assert len({r['breach_event_id'] for r in events})==len(events)

def test_heatmap_uses_sql_status_not_rounded_pct():
    df=pd.DataFrame({'row':['a','b','c','d'],'risk_date':[pd.Timestamp('2026-01-02')]*4,'risk_status':['NORMAL','WARNING','WARNING','BREACH'],'limit_utilization_pct':[80.,80.,100.,100.]})
    codes, statuses=status_heatmap(df,['a','b','c','d'],[pd.Timestamp('2026-01-02')])
    assert codes.iloc[:,0].tolist()==[0,1,1,2]

def test_heatmap_missing_not_normal():
    df=pd.DataFrame({'row':['a'],'risk_date':[1],'risk_status':['WARNING']})
    codes,_=status_heatmap(df,['a','b'],[1,2])
    assert pd.isna(codes.loc['b',1]) and pd.isna(codes.loc['a',2])


def test_empty_event_register_and_invalid_keys():
    columns = ['breach_event_id']
    empty = pd.DataFrame(columns=columns)
    validate_report_keys(empty, columns, 'breach_events.csv', allow_empty=True)
    with pytest.raises(ValueError):
        validate_report_keys(empty, columns, 'required.csv')
    with pytest.raises(ValueError):
        validate_report_keys(pd.DataFrame(), columns, 'breach_events.csv', allow_empty=True)
    with pytest.raises(ValueError):
        validate_report_keys(pd.DataFrame({'breach_event_id': ['1-1','1-1']}), columns, 'breach_events.csv', allow_empty=True)
    with pytest.raises(ValueError):
        validate_report_keys(pd.DataFrame({'breach_event_id': [None]}), columns, 'breach_events.csv', allow_empty=True)
