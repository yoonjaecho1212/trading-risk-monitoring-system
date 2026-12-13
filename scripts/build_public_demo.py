"""Build a fresh, isolated demo from source only; never overwrite research inputs."""
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
DEMO = ROOT.parent / 'trading-risk-public-demo'
DB = 'trading_risk_demo_db'
PY = sys.executable


def run(*args):
    print('\n>>', ' '.join(map(str,args)), flush=True)
    subprocess.run([str(a) for a in args], cwd=DEMO, check=True)


def replace(path, old, new):
    text = path.read_text(encoding='utf-8')
    if text.count(old) != 1:
        raise ValueError(f'Expected one source match in {path.name}: {old}')
    path.write_text(text.replace(old,new), encoding='utf-8')


def sql(name):
    run('psql','-X','-d',DB,'-v','ON_ERROR_STOP=1','-f',name)


def main():
    if DEMO.exists():
        raise SystemExit(f'Refusing to overwrite existing demo directory: {DEMO}')
    if ROOT.name == DEMO.name:
        raise SystemExit('Run the builder from the research project, not the demo.')
    sources = ['risk_dashboard.py','risk_ui_logic.py','requirements.txt','requirements-dev.txt','.streamlit/config.toml','.gitignore','scripts/build_excel_report.py','scripts/build_excel_data.py','scripts/fetch_market_data.py','scripts/generate_trades.py','scripts/validate_trades.py','scripts/market_data_guards.py','scripts/generate_demo_market_data.py','scripts/build_public_demo.py','tests/test_data_guards.py','tests/test_financial_reconciliation.py','tests/test_policy_integrity.sql','tests/test_risk_audit.py']
    sources += [str(p.relative_to(ROOT)) for p in sorted((ROOT/'sql').glob('[0-9][0-9]_*.sql'))]
    if len([p for p in sources if p.startswith('sql/')]) != 13:
        raise SystemExit('Expected exactly 13 SQL scripts.')
    for name in sources:
        if not (ROOT/name).is_file(): raise FileNotFoundError(ROOT/name)
    # No copy of raw data, exports, workbooks, Git history, or environments.
    DEMO.mkdir()
    for name in sources:
        dest=DEMO/name; dest.parent.mkdir(parents=True,exist_ok=True); shutil.copy2(ROOT/name,dest)
    for folder in ['data/raw','data/synthetic','data/processed','excel']:
        (DEMO/folder).mkdir(parents=True,exist_ok=True)
    (DEMO/'DEMO_DATA.txt').write_text('PUBLIC DEMO: all market prices and transactions are simulated. Real ticker labels are illustrative only. No Yahoo Finance price inputs. Fictional firm. USD. Seed 20261212 (prices), 42 (trades).\n',encoding='utf-8')
    for name in ['generate_trades.py','validate_trades.py','fetch_market_data.py']:
        replace(DEMO/'scripts'/name,'DB_NAME = "trading_risk_db"',f'DB_NAME = "{DB}"')
    # Protect demo from inadvertently invoking the research-only download script.
    p=DEMO/'scripts/fetch_market_data.py'
    replace(p,'    main()','    raise SystemExit("Research-only downloader disabled in public demo; use generate_demo_market_data.py.")')
    replace(DEMO/'risk_dashboard.py','USD · Synthetic trades · End-of-day historical snapshot','PUBLIC DEMO · Simulated prices and trades · USD · End-of-day snapshot')
    replace(DEMO/'risk_dashboard.py','Fictional firm · Historical synthetic trading simulation','Fictional firm · Fully synthetic market and trading simulation')
    replace(DEMO/'scripts/build_excel_report.py','Risk Management Division  /  Synthetic trading data  /  USD  /  End-of-day price risk','PUBLIC DEMO  /  Simulated prices and trades  /  USD  /  End-of-day price risk')
    # Keep snapshot-specific assertions in research project; use reconciliation in demo.
    p=DEMO/'tests/test_risk_audit.py'
    t=p.read_text(encoding='utf-8'); start=t.index('def test_report_totals():'); end=t.index('def test_heatmap_uses_sql_status_not_rounded_pct():',start)
    t=t[:start]+'''def test_report_totals():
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

'''+t[end:]; p.write_text(t,encoding='utf-8')
    # createdb refuses existing database; no drop or reset is ever executed.
    run('createdb',DB)
    names={p.name[:2]:p.name for p in (DEMO/'sql').glob('*.sql')}
    for i in ['01','13','02']:
        sql('sql/'+names[i])
    run(PY,'scripts/generate_demo_market_data.py')
    sql('sql/'+names['03'])
    run(PY,'scripts/generate_trades.py')
    run(PY,'scripts/validate_trades.py')
    for i in range(4,13): sql('sql/'+names[f'{i:02}'])
    sql('tests/test_policy_integrity.sql')
    run(PY,'scripts/build_excel_report.py')
    run(PY,'-m','pytest','tests/','-v')
    print(f'\nDEMO BUILD COMPLETE: {DEMO}',flush=True)
    print(f'Run: cd "{DEMO}" && "{PY}" -m streamlit run risk_dashboard.py',flush=True)


if __name__ == '__main__':
    main()
