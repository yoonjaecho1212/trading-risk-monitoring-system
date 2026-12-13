"""Independent reconciliation of the fixed portfolio snapshot, without SQL."""
import csv
from collections import defaultdict
from decimal import Decimal as D
from pathlib import Path
import pytest

ROOT = Path(__file__).resolve().parents[1] / 'data'
CAPITAL = {1: D(20000000), 2: D(15000000), 3: D(10000000), 4: D(5000000)}

def read(path):
    with (ROOT / path).open(newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))

def eq(actual, expected, tolerance=D('0.000001')):
    assert abs(D(actual)-expected) <= tolerance, (actual, expected)

@pytest.fixture(scope='module')
def snapshot():
    prices = {(r['price_date'], int(r['instrument_id'])): r for r in read('raw/market_prices.csv')}
    positions = read('processed/single_name_risk.csv')
    desks = read('processed/desk_report.csv')
    firms = read('processed/firm_report.csv')
    trades = defaultdict(list)
    for r in read('synthetic/trades.csv'):
        trades[r['trade_timestamp'][:10]].append(r)
    mapping = {}
    for r in positions:
        i, d = int(r['instrument_id']), int(r['desk_id'])
        assert mapping.setdefault(i,d)==d
    dates = sorted({day for day,i in prices})
    assert len(prices)==len(dates)*len(mapping)
    assert set(trades)<=set(dates)
    qty = defaultdict(int)
    cash = CAPITAL.copy()
    previous = CAPITAL.copy()
    result = {}; pos = {}
    for day in dates:
        opening = cash.copy(); turnover=defaultdict(D); counts=defaultdict(int)
        for r in sorted(trades[day], key=lambda r:(r['trade_timestamp'],int(r['trade_id']))):
            i,d=int(r['instrument_id']),int(r['desk_id'])
            assert mapping[i]==d
            q=int(r['quantity']); p=D(r['execution_price']); assert q>0 and p>0
            assert r['side'] in ('BUY','SELL')
            assert D(prices[day,i]['low_price'])<=p<=D(prices[day,i]['high_price'])
            signed=q if r['side']=='BUY' else -q
            qty[i]+=signed; cash[d]-=signed*p
            assert qty[i]>=0 and cash[d]>=0
            turnover[d]+=q*p; counts[d]+=1
        for d in CAPITAL:
            values=[]
            for i in mapping:
                if mapping[i]!=d: continue
                price=D(prices[day,i]['close_price']); value=qty[i]*price
                pos[day,i]=(qty[i],price,value); values.append(value)
            exposure=sum(values); nav=cash[d]+exposure
            result[day,d]={'opening_cash':opening[d],'closing_cash':cash[d],'market_value':exposure,'gross_exposure':exposure,'nav':nav,'daily_price_pnl':nav-previous[d],'cumulative_price_pnl':nav-CAPITAL[d],'daily_turnover':turnover[d],'trade_count':D(counts[d]),'active_positions':D(sum(v>0 for v in values)),'hhi':sum((v/exposure)**2 for v in values) if exposure else None,'top5_concentration_pct':sum(sorted(values,reverse=True)[:5])/exposure*100 if exposure else None}
            previous[d]=nav
    return positions,desks,firms,pos,result

def test_independent_positions(snapshot):
    rows,_,_,expected,_=snapshot
    assert len(rows)==len(expected)==len({(r['position_date'],r['instrument_id']) for r in rows})
    for r in rows:
        q,p,v=expected[r['position_date'],int(r['instrument_id'])]
        eq(r['position_quantity'],D(q)); eq(r['close_price'],p)
        eq(r['market_value'],v); eq(r['gross_exposure'],v)

def test_independent_desk_cash_nav_pnl(snapshot):
    _,rows,_,_,expected=snapshot
    assert len(rows)==len(expected)==len({(r['report_date'],r['desk_id']) for r in rows})
    for r in rows:
        e=expected[r['report_date'],int(r['desk_id'])]
        for k,v in e.items():
            if k in ('hhi','top5_concentration_pct'): continue
            eq(r[k],v)

def test_independent_firm_totals(snapshot):
    _,_,rows,_,expected=snapshot
    dates={day for day,d in expected}
    assert len(rows)==len(dates)==len({r['report_date'] for r in rows})
    for r in rows:
        for k in ('closing_cash','market_value','gross_exposure','nav','daily_price_pnl','cumulative_price_pnl','daily_turnover','trade_count','active_positions'):
            eq(r[k],sum(expected[r['report_date'],d][k] for d in CAPITAL))

def test_independent_concentration(snapshot):
    positions,desks,_,pos,expected=snapshot
    for r in desks:
        e=expected[r['report_date'],int(r['desk_id'])]
        for k,tol in [('hhi',D('.0000005')),('top5_concentration_pct',D('.00005'))]:
            if e[k] is None: assert not r[k]
            else: eq(r[k],e[k],tol)
    for r in positions:
        day,i,d=r['position_date'],int(r['instrument_id']),int(r['desk_id'])
        v=pos[day,i][2]
        for k,denom in [('desk_concentration_pct',expected[day,d]['gross_exposure']),('firm_concentration_pct',sum(expected[day,j]['gross_exposure'] for j in CAPITAL))]:
            if denom: eq(r[k],v/denom*100,D('.00005'))
            else: assert not r[k]
