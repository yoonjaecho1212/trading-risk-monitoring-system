"""YOONJAECHO SECURITIES | Read-only end-of-day risk monitoring.
Run from the project root: python -m streamlit run risk_dashboard.py
All financial risk metrics originate in the SQL reporting views.
"""
from pathlib import Path
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from risk_ui_logic import status_heatmap, discrete_colorscale, STATUS_CODES, validate_report_keys, validate_risk_snapshot

ROOT = Path(__file__).resolve().parent
DATA = ROOT / 'data' / 'processed'
FILES = {'firm':'firm_report.csv','desk':'desk_report.csv','limits':'limit_monitoring.csv','events':'breach_events.csv','positions':'single_name_risk.csv','sectors':'sector_risk.csv','assets':'asset_class_exposure.csv'}
COLORS = {'NORMAL':'#39B59A','WARNING':'#E2B04C','BREACH':'#E26D78','NOT_EVALUATED':'#8895A7'}
PALETTE = ['#527EAC','#93B2D0','#39B59A','#E2B04C','#A69ACB']
st.set_page_config(page_title='Yoonjaecho Securities | Risk Monitoring',layout='wide',page_icon='📊')
st.markdown('''<style>
.stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"] {background:#10243D;color:#F1F5F9;}
[data-testid="stHeader"] {background:#10243D;}
[data-testid="stSidebar"] {background:#0A192D;border-right:1px solid #2C4561;}
[data-testid="stMetric"] {background:#172E49;border:1px solid #2C4561;border-top:2px solid #7797B9;padding:14px;border-radius:6px;}
[data-testid="stMetricValue"] {color:#F1F5F9;}
[data-testid="stMetricLabel"], [data-testid="stCaptionContainer"] {color:#B9C9DD;}
.block-container {padding-top:2.5rem;}
.brand {display:flex;align-items:center;gap:15px;margin:0 0 16px;}
.brand-name {font-size:25px;font-weight:700;letter-spacing:.5px;color:#F1F5F9;line-height:1.12;}
.brand-sub {font-size:12px;letter-spacing:4px;color:#B9C9DD;}
.brand-division {font-size:11px;color:#7797B9;letter-spacing:1.1px;margin-top:7px;}
[data-testid="stRadio"] div[role="radiogroup"] {gap:0;flex-wrap:wrap;border-bottom:1px solid #2C4561;}
[data-testid="stRadio"] div[role="radiogroup"] label {padding:10px 13px 12px;margin:0;border-bottom:3px solid transparent;cursor:pointer;}
[data-testid="stRadio"] div[role="radiogroup"] label:has(input:checked) {border-bottom-color:#93B2D0;background:#172E49;}
[data-testid="stRadio"] div[role="radiogroup"] label:has(input:checked) p {color:#F1F5F9;font-weight:600;}
[data-testid="stRadio"] div[role="radiogroup"] label p {color:#B9C9DD;}
[data-testid="stRadio"] div[role="radiogroup"] label > div:first-child {width:0;min-width:0;opacity:0;overflow:hidden;margin:0;}
[data-testid="stRadio"] div[role="radiogroup"] label:focus-within {outline:2px solid #93B2D0;outline-offset:-2px;}
[data-testid="stDataFrame"] {border:1px solid #2C4561;border-radius:6px;}
[data-testid="stAlert"] {border:1px solid #2C4561;}
</style>''', unsafe_allow_html=True)

BRAND = '''<div class="brand"><svg viewBox="0 0 48 48" width="56" height="56" role="img" aria-label="Y monogram"><path d="M5 5 L19 24 V43 H28 V24 L43 5 H32 L23.5 17 L15 5 Z" fill="#FFFFFF"/><path d="M34 24 H43 V43 H34 Z" fill="#7797B9"/></svg><div><div class="brand-name">YOONJAECHO</div><div class="brand-sub">SECURITIES</div><div class="brand-division">RISK MANAGEMENT DIVISION</div></div></div>'''

@st.cache_data(show_spinner=False)
def load_data(folder, fingerprints):
    data = {}
    for key, filename in FILES.items():
        df = pd.read_csv(Path(folder)/filename, dtype={'breach_event_id':str})
        for col in df.columns:
            if col.endswith('_date') or col in ('effective_from','effective_to'):
                df[col] = pd.to_datetime(df[col],errors='raise')
        data[key] = df
    for key, cols in {'firm':['report_date'],'desk':['report_date','desk_id'],'limits':['risk_date','limit_id'],'events':['breach_event_id'],'positions':['position_date','desk_id','instrument_id'],'sectors':['position_date','desk_id','sector'],'assets':['position_date','asset_class']}.items():
        validate_report_keys(data[key], cols, FILES[key], allow_empty=(key == 'events'))
    records = {key: data[key].astype(object).where(data[key].notna(), None).to_dict('records')
               for key in ('firm', 'desk', 'limits', 'events')}
    validate_risk_snapshot(**records)
    return data

def usd(v): return f'${v:,.2f}'
def pct(v): return f'{v:,.2f}%'
def chart(fig):
    fig.update_layout(template='plotly_dark',paper_bgcolor='#172E49',plot_bgcolor='#172E49',font=dict(color='#F1F5F9'),colorway=PALETTE,margin=dict(l=15,r=15,t=50,b=15),legend_title_text='',hovermode='closest')
    fig.update_xaxes(gridcolor='#2C4561',linecolor='#2C4561',zerolinecolor='#2C4561')
    fig.update_yaxes(gridcolor='#2C4561',linecolor='#2C4561',zerolinecolor='#2C4561')
    st.plotly_chart(fig,width="stretch")

def table(df):
    df=df.copy()
    for c in df.columns:
        if pd.api.types.is_datetime64_any_dtype(df[c]): df[c]=df[c].dt.strftime('%Y-%m-%d')
    st.dataframe(df,hide_index=True,width="stretch")

def status(s):
    if s=='BREACH': st.error('Overall risk status: BREACH')
    elif s=='WARNING': st.warning('Overall risk status: WARNING')
    elif s=='NORMAL': st.success('Overall risk status: NORMAL')
    else: st.info(f'Overall risk status: {s}')

def label_limits(df):
    df=df.copy()
    df['risk_scope']=df['desk_name']+' | '+df['limit_type']+df['ticker'].fillna('').map(lambda x: ' | '+x if x else '')+df['sector'].fillna('').map(lambda x: ' | '+x if x else '')
    return df

try:
    fingerprints=tuple((f,(DATA/f).stat().st_mtime_ns,(DATA/f).stat().st_size) for f in FILES.values())
    d=load_data(str(DATA),fingerprints)
except Exception as exc:
    st.error(f'Cannot load SQL exports: {exc}')
    st.info('Run sql/12_export_report_data.sql from the project root first.')
    st.stop()

firm=d['firm'].sort_values('report_date'); desk=d['desk']; limits=label_limits(d['limits']); events=d['events']; positions=d['positions']; sectors=d['sectors']; assets=d['assets']
dates=firm.report_date.tolist()
st.markdown(BRAND, unsafe_allow_html=True)
st.title('Trading Risk Monitoring System')
st.caption('PUBLIC DEMO · Simulated prices and trades · USD · End-of-day snapshot')
left,right=st.columns([1,2])
with left:
    asof=st.selectbox('Reporting date',list(reversed(dates)),index=0,format_func=lambda x:x.strftime('%Y-%m-%d'))
with right:
    xlsx=ROOT/'excel'/'Daily_Risk_Report.xlsx'
    if xlsx.is_file():
        st.caption('Reporting workbook')
        st.download_button('Download Excel workbook (full period)',xlsx.read_bytes(),file_name=xlsx.name,mime='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
page=st.radio('Navigation',['Executive Overview','Desk Monitoring','Limit Monitor','Breach Register','Concentration Risk','Historical Trends','Stress Scenario'],horizontal=True,label_visibility='collapsed',key='risk_navigation')
f=firm.loc[firm.report_date.eq(asof)].iloc[0]; ds=desk.loc[desk.report_date.eq(asof)].sort_values('desk_id'); lm=limits.loc[limits.risk_date.eq(asof)]; history=firm.loc[firm.report_date.le(asof)]
st.header(page)
st.caption(f'YOONJAECHO SECURITIES  /  {asof:%d %B %Y}  /  USD')

if page=='Executive Overview':
    status(f.overall_risk_status)
    a,b,c,e=st.columns(4)
    a.metric('Firm NAV',usd(f.nav)); b.metric('Gross exposure',usd(f.gross_exposure)); c.metric('Daily price P&L',usd(f.daily_price_pnl)); e.metric('Firm limit utilization',pct(f.firm_limit_utilization_pct))
    a,b,c,e=st.columns(4)
    a.metric('Closing cash',usd(f.closing_cash)); b.metric('Evaluated limits',int(f.evaluated_limits)); c.metric('Warning limits',int(f.warning_limits)); e.metric('Breached limits',int(f.breached_limits))
    a,b=st.columns([2,1])
    with a:
        fig=px.bar(ds,x='desk_name',y='desk_limit_utilization_pct',color='desk_exposure_status',color_discrete_map=COLORS,title='Desk exposure limit utilization',labels={'desk_limit_utilization_pct':'Utilization (%)','desk_name':'Desk'})
        fig.add_hline(y=100,line_dash='dash',line_color='#E26D78'); fig.add_hline(y=80,line_dash='dot',line_color='#E2B04C'); chart(fig)
    with b:
        chart(px.pie(assets[assets.position_date.eq(asof)],names='asset_class',values='gross_exposure',hole=.55,title='Asset class exposure',color_discrete_sequence=PALETTE))
    st.subheader('Current breached limits')
    br=lm[lm.risk_status.eq('BREACH')].sort_values('breach_amount',ascending=False)
    if br.empty: st.success('No breached limits on the selected date.')
    else: table(br[['risk_scope','current_value','limit_amount','limit_utilization_pct','breach_amount']])
    chart(px.line(history,x='report_date',y='nav',title='Firm NAV through reporting date',color_discrete_sequence=PALETTE))

elif page=='Desk Monitoring':
    choice=st.selectbox('Desk',ds.desk_name.tolist()); r=ds[ds.desk_name.eq(choice)].iloc[0]; status(r.overall_risk_status)
    a,b,c,e=st.columns(4); a.metric('NAV',usd(r.nav)); b.metric('Daily price P&L',usd(r.daily_price_pnl)); c.metric('Cash ratio',pct(r.cash_ratio_pct)); e.metric('HHI',f'{r.hhi:.6f}')
    table(ds[['desk_name','nav','gross_exposure','daily_price_pnl','desk_limit_utilization_pct','daily_loss_utilization_pct','warning_limits','breached_limits','overall_risk_status']])
    p=desk[(desk.desk_name.eq(choice)) & desk.report_date.le(asof)].sort_values('report_date')
    fig=px.line(p,x='report_date',y='desk_limit_utilization_pct',title='Desk exposure limit utilization (%)'); fig.add_hline(y=100,line_dash='dash',line_color='#E26D78'); chart(fig)
    chart(px.bar(p,x='report_date',y='daily_price_pnl',title='Daily price P&L',color_discrete_sequence=PALETTE))

elif page=='Limit Monitor':
    a,b,c=st.columns(3); a.metric('Evaluated',len(lm)); b.metric('Warning',int(lm.risk_status.eq('WARNING').sum())); c.metric('Breach',int(lm.risk_status.eq('BREACH').sum()))
    types=st.multiselect('Limit types',sorted(lm.limit_type.unique()),default=sorted(lm.limit_type.unique())); states=st.multiselect('Risk status',list(COLORS),default=list(COLORS))
    scopes=st.multiselect('Desk / Firm',sorted(lm.desk_name.unique()),default=sorted(lm.desk_name.unique()))
    selected=lm[lm.limit_type.isin(types)&lm.risk_status.isin(states)&lm.desk_name.isin(scopes)].sort_values('limit_utilization_pct',ascending=False)
    table(selected[['limit_id','risk_scope','current_value','limit_amount','limit_utilization_pct','remaining_limit','breach_amount','risk_status']])
    if not selected.empty:
        h=limits[limits.limit_id.isin(selected.limit_id)&limits.risk_date.le(asof)].copy(); h['row']=h.limit_id.astype(str)+' | '+h.risk_scope
        pivot=h.pivot(index='row',columns='risk_date',values='limit_utilization_pct').iloc[:,-30:]
        codes, statuses = status_heatmap(h, pivot.index, pivot.columns)
        custom = [[[value, state] for value, state in zip(vrow, srow)] for vrow, srow in zip(pivot.values, statuses.values)]
        fig=go.Figure(go.Heatmap(z=codes.values,x=pivot.columns,y=pivot.index,customdata=custom,colorscale=discrete_colorscale(),zmin=-.5,zmax=3.5,colorbar=dict(title='SQL status',tickvals=list(STATUS_CODES.values()),ticktext=list(STATUS_CODES)),hoverongaps=False,hovertemplate='%{y}<br>%{x|%Y-%m-%d}<br>%{customdata[0]:.4f}%<br>%{customdata[1]}<extra></extra>'))
        fig.update_layout(title='Last 30 observed trading days | selected limits',height=max(420,len(pivot)*23)); chart(fig)
    st.download_button('Export filtered limit records',selected.to_csv(index=False).encode('utf-8'),file_name='selected_limits.csv',mime='text/csv')

elif page=='Breach Register':
    st.caption('Historical event register, reconstructed as of the selected date. Resolution means numerical return within the limit, not operational approval.')
    rows=[]
    for e in events[events.breach_start_date.le(asof)].itertuples(index=False):
        end=min(e.last_breach_date,asof)
        rec=limits[(limits.limit_id.eq(e.limit_id))&limits.risk_date.between(e.breach_start_date,end)&limits.risk_status.eq('BREACH')]
        if rec.empty: continue
        resolved=pd.notna(e.resolution_date) and e.resolution_date<=asof
        event_status='RESOLVED' if resolved else 'OPEN'
        if not resolved and e.event_status in ('DATA_GAP','POLICY_EXPIRED'):
            later=[dt for dt in dates if dt>e.last_breach_date]
            if later and later[0]<=asof: event_status=e.event_status
        rows.append(dict(breach_event_id=e.breach_event_id,limit_type=e.limit_type,desk_name=e.desk_name,ticker=e.ticker,sector=e.sector,breach_start_date=e.breach_start_date,last_breach_date=rec.risk_date.max(),resolution_date=e.resolution_date if resolved else pd.NaT,breach_duration_days=len(rec),peak_utilization_pct=rec.limit_utilization_pct.max(),max_breach_amount=rec.breach_amount.max(),event_status=event_status))
    reg=pd.DataFrame(rows,columns=['breach_event_id','limit_type','desk_name','ticker','sector','breach_start_date','last_breach_date','resolution_date','breach_duration_days','peak_utilization_pct','max_breach_amount','event_status'])
    a,b,c,e=st.columns(4); a.metric('Events',len(reg)); b.metric('Resolved',int(reg.event_status.eq('RESOLVED').sum())); c.metric('Open',int(reg.event_status.eq('OPEN').sum())); e.metric('Breach records',int(reg.breach_duration_days.sum()))
    states=st.multiselect('Event status',['OPEN','RESOLVED','DATA_GAP','POLICY_EXPIRED'],default=['OPEN','RESOLVED','DATA_GAP','POLICY_EXPIRED']); selected=reg[reg.event_status.isin(states)].sort_values('breach_start_date',ascending=False); table(selected)
    if not reg.empty: chart(px.histogram(reg,x='limit_type',color='event_status',barmode='group',title='Breach events by type',color_discrete_map={'OPEN':'#E26D78','RESOLVED':'#39B59A'}))
    st.download_button('Export event register',selected.to_csv(index=False).encode('utf-8'),file_name='breach_register.csv',mime='text/csv')

elif page=='Concentration Risk':
    choice=st.selectbox('Desk',ds.desk_name.tolist()); r=ds[ds.desk_name.eq(choice)].iloc[0]; p=positions[positions.position_date.eq(asof)&positions.desk_name.eq(choice)].sort_values('gross_exposure',ascending=False)
    a,b,c=st.columns(3); a.metric('Largest position',str(r.largest_position_ticker)); b.metric('Top 5 concentration',pct(r.top5_concentration_pct)); c.metric('HHI',f'{r.hhi:.6f}')
    chart(px.bar(p,x='ticker',y='desk_concentration_pct',title='Instrument share of desk gross exposure (%)',color_discrete_sequence=PALETTE)); table(p[['ticker','gross_exposure','desk_concentration_pct','firm_concentration_pct','desk_exposure_rank']])
    sec=sectors[sectors.position_date.eq(asof)&sectors.desk_name.eq(choice)]
    if not sec.empty: chart(px.bar(sec,x='sector',y='sector_exposure',title='Direct stock sector exposure (USD)',color_discrete_sequence=PALETTE))
    else: st.info('Sector analysis applies to Equity Desk direct stocks only. ETF look-through is excluded.')

elif page=='Historical Trends':
    start_dates=[dt for dt in reversed(dates) if dt<=asof]; start=st.selectbox('Start date',start_dates,index=len(start_dates)-1,format_func=lambda x:x.strftime('%Y-%m-%d')); h=history[history.report_date.ge(start)]
    chart(px.line(h,x='report_date',y=['nav','gross_exposure','closing_cash'],title='Firm balance and exposure (USD)',color_discrete_sequence=PALETTE)); chart(px.bar(h,x='report_date',y='daily_price_pnl',title='Daily price P&L (USD)'))
    fig=px.line(h,x='report_date',y='firm_limit_utilization_pct',title='Firm exposure limit utilization (%)'); fig.add_hline(y=100,line_dash='dash',line_color='#E26D78'); chart(fig)
    chart(px.bar(h,x='report_date',y=['normal_limits','warning_limits','breached_limits'],title='Daily risk evaluation counts',color_discrete_map={'normal_limits':'#39B59A','warning_limits':'#E2B04C','breached_limits':'#E26D78'}))

elif page=='Stress Scenario':
    st.caption('Synthetic position expansion and concentration: 5–9 Oct 2026; recovery rebalance: 13 Oct. This tests limit monitoring, not market-price shock losses. Outcomes use SQL evaluations.')
    h=limits[limits.risk_date.between(pd.Timestamp('2026-10-01'),min(asof,pd.Timestamp('2026-10-16'))) & ((limits.limit_type.eq('FIRM_EXPOSURE')) | (limits.desk_id.eq(1)&(limits.limit_type.eq('DESK_EXPOSURE')|limits.ticker.eq('NVDA')|(limits.limit_type.eq('SECTOR_EXPOSURE')&limits.sector.eq('Technology')))))]
    if h.empty: st.info('No stress scenario observations as of this reporting date.')
    else:
        fig=px.line(h.sort_values('risk_date'),x='risk_date',y='limit_utilization_pct',color='risk_scope',markers=True,title='Stress and recovery | limit utilization (%)',color_discrete_sequence=PALETTE); fig.add_hline(y=100,line_dash='dash',line_color='#E26D78'); chart(fig); table(h[['risk_date','risk_scope','limit_utilization_pct','breach_amount','risk_status']].sort_values(['risk_date','risk_scope']))

st.divider(); st.caption('Fictional firm · Fully synthetic market and trading simulation · Source: PostgreSQL CSV reporting snapshots · Price P&L excludes dividends, fees and taxes · No live intraday monitoring.')
