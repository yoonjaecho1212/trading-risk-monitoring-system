"""Build the complete Excel risk report from the seven SQL-exported CSVs.
Run from the project with: python scripts/build_excel_report.py
Requires openpyxl 3.1+. No database connection or internet is required.
"""
from pathlib import Path
from datetime import date, datetime
from collections import Counter
import csv
import math
import os
import shutil
import tempfile

from openpyxl import Workbook, load_workbook
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.formatting.rule import FormulaRule, DataBarRule
from openpyxl.styles import Alignment, Font, PatternFill, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.workbook.defined_name import DefinedName
from openpyxl.workbook.properties import CalcProperties
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.worksheet.table import Table, TableStyleInfo

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data' / 'processed'
OUTPUT = ROOT / 'excel' / 'Daily_Risk_Report.xlsx'
NAVY, BLUE, TEAL = '17365D', '32679B', '087F8C'
INK, MUTED, PALE, WHITE = '20344A', '596D80', 'EAF0F6', 'FFFFFF'
RED, AMBER, GREEN = 'A52B36', '8A5A00', '176B4A'
MONEY = '"$"#,##0.00;[Red]("$"#,##0.00);"$"0.00'
MILLIONS = '"$"0.00,,"M";[Red]("$"0.00,,"M");"$"0.00,,"M"'
PCT, SQL_PCT, NUM, DATE = '0.00%', '0.00"%"', '#,##0', 'yyyy-mm-dd'
SPECS = [
    ('firm_report.csv','Data_Firm','tblFirm',None,'report_date',None),
    ('desk_report.csv','Data_Desk','tblDesk',None,'report_date','desk_id'),
    ('limit_monitoring.csv','Data_Limits','tblLimits',None,'risk_date','limit_id'),
    ('breach_events.csv','Data_Breaches','tblBreaches',None,None,None),
    ('single_name_risk.csv','Data_Positions','tblPositions',None,'position_date','ticker'),
    ('sector_risk.csv','Data_Sectors','tblSectors',None,'position_date','sector'),
    ('asset_class_exposure.csv','Data_Assets','tblAssets',None,'position_date','asset_class'),
]
REPORTS = ['Dashboard','Desk Risk','Limit Monitor','Breach Register','Concentration','Historical Trend']
TEXT = {'breach_event_id','limit_type','desk_name','ticker','sector','asset_class',
        'risk_status','event_status','overall_risk_status','firm_exposure_status',
        'desk_exposure_status','daily_loss_status','largest_position_ticker','instrument_type'}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def parse(col, value):
    if value == '':
        return None
    if col.endswith('_date') or col in ('effective_from','effective_to'):
        return date.fromisoformat(value)
    if col in TEXT:
        return value
    try:
        n = int(value)
        return n
    except ValueError:
        try:
            n = float(value)
        except ValueError:
            return value
        require(math.isfinite(n), f'Non-finite numeric value: {col}')
        return n


def read_data():
    result = {}
    for filename, sheet, table, count, date_col, key_col in SPECS:
        with (DATA / filename).open(encoding='utf-8-sig', newline='') as f:
            reader = csv.DictReader(f)
            fields = list(reader.fieldnames or [])
            rows = [{k: parse(k, v) for k,v in r.items()} for r in reader]
        require(bool(rows) or table == 'tblBreaches', f'Empty dataset: {filename}')
        keys = ([date_col, key_col] if key_col else [date_col]) if date_col else ['breach_event_id']
        require(len({tuple(r[k] for k in keys) for r in rows}) == len(rows), f'Duplicate key: {filename}')
        result[table] = (fields, rows)
    firm = result['tblFirm'][1]; desk = result['tblDesk'][1]
    limits = result['tblLimits'][1]; events = result['tblBreaches'][1]
    dates = [r['report_date'] for r in firm]
    require(dates == sorted(dates), 'Firm dates not sorted')
    # This report layout intentionally supports the original fixed universe.
    for table, date_field, key_field, size in [
        ('tblDesk','report_date','desk_id',4),
        ('tblPositions','position_date','ticker',30),
        ('tblSectors','position_date','sector',6),
        ('tblAssets','position_date','asset_class',3),
    ]:
        by_date = {}
        for r in result[table][1]:
            by_date.setdefault(r[date_field], set()).add(r[key_field])
        require(set(by_date) == set(dates), f'{table}: date coverage mismatch')
        universe = by_date[dates[0]]
        require(len(universe)==size and all(v==universe for v in by_date.values()),
                f'{table}: unsupported universe change or missing rows')
    counts = Counter((r['risk_date'],r['risk_status']) for r in limits)
    desk_counts = Counter((r['risk_date'],r['desk_id'],r['risk_status']) for r in limits if r['desk_id'] is not None)
    require(set(r['risk_date'] for r in limits)==set(dates), 'Limit date coverage mismatch')
    states = [('NORMAL','normal_limits'),('WARNING','warning_limits'),('BREACH','breached_limits')]
    for rows, counter, key in [(firm,counts,lambda r:(r['report_date'],)),(desk,desk_counts,lambda r:(r['report_date'],r['desk_id']))]:
        for r in rows:
            require(all(r[col]==counter[key(r)+(status,)] for status,col in states), 'Daily limit status mismatch')
            require(r['evaluated_limits']==sum(r[col] for _,col in states), 'Daily evaluation count mismatch')
    require(sum(r['evaluated_limits'] for r in firm)==len(limits), 'Firm evaluation total mismatch')
    require(sum(r['evaluated_limits'] for r in desk)==sum(r['desk_id'] is not None for r in limits), 'Desk evaluation total mismatch')
    require(sum(r['breach_duration_days'] for r in events)==sum(r['risk_status']=='BREACH' for r in limits), 'Event duration mismatch')
    return result


def fill(color):
    return PatternFill('solid', fgColor=color)


def write(ws, row, col, value, fmt=None, bold=False, color=None, bg=None):
    c = ws.cell(row,col,value)
    c.font = Font(name='Arial', size=10, bold=bold, color=color or INK)
    c.alignment = Alignment(vertical='center', horizontal='left' if isinstance(value,str) and not value.startswith('=') else None)
    if fmt: c.number_format = fmt
    if bg: c.fill = fill(bg)
    return c


def title(ws, name, note, end=10):
    ws.sheet_view.showGridLines = False
    ws.sheet_properties.tabColor = NAVY
    ws.merge_cells(start_row=1,start_column=1,end_row=1,end_column=end)
    c=write(ws,1,1,name,bold=True,color=WHITE,bg=NAVY)
    c.font=Font(name='Arial',size=19,bold=True,color=WHITE)
    for col in range(1,end+1): ws.cell(1,col).fill=fill(NAVY)
    ws.row_dimensions[1].height=34
    ws.merge_cells(start_row=2,start_column=1,end_row=2,end_column=end)
    write(ws,2,1,note,color=MUTED)
    ws.row_dimensions[2].height=23
    ws.freeze_panes='B7'
    ws.sheet_view.zoomScale=85
    for col in range(1,end+1): ws.column_dimensions[get_column_letter(col)].width=18


def headers(ws,row,labels):
    for col,label in enumerate(labels,1):
        c=write(ws,row,col,label,bold=True,color=WHITE,bg=BLUE)
        c.alignment=Alignment(vertical='center',wrap_text=True)
    ws.row_dimensions[row].height=30


def widths(ws, values):
    for i,w in enumerate(values,1): ws.column_dimensions[get_column_letter(i)].width=w


def body(ws,row,values,formats=None):
    formats=formats or {}
    for i,v in enumerate(values,1):
        write(ws,row,i,v,formats.get(i),bg=PALE if row%2==0 else WHITE)
    ws.row_dimensions[row].height=19


def status_cf(ws, col, first, last):
    for status, fg, bg in [('BREACH',RED,'FCE8E9'),('OPEN',RED,'FCE8E9'),('WARNING',AMBER,'FFF1D1'),('NORMAL',GREEN,'E3F2E9'),('RESOLVED',GREEN,'E3F2E9'),('DATA_GAP',RED,'FCE8E9'),('NOT_EVALUATED',MUTED,'E5E8EC')]:
        ws.conditional_formatting.add(f'{col}{first}:{col}{last}',FormulaRule(formula=[f'{col}{first}="{status}"'],font=Font(color=fg,bold=True),fill=fill(bg)))


def data_sheet(wb, spec, dataset):
    filename,sheet,table,_,d,k=spec
    fields,rows=dataset
    ws=wb.create_sheet(sheet)
    ws.sheet_view.showGridLines=False; ws.freeze_panes='A2'; ws.sheet_properties.tabColor='93A9BF'
    ws.append(fields+(['lookup_key'] if k else []))
    for r in rows:
        ws.append([r[c] for c in fields]+([f'{r[d].isoformat()}|{r[k]}'] if k else []))
    if not rows: ws.append([None]*len(fields))
    tab=Table(displayName=table,ref=f'A1:{get_column_letter(ws.max_column)}{ws.max_row}')
    tab.tableStyleInfo=TableStyleInfo(name='TableStyleMedium2',showRowStripes=True)
    ws.add_table(tab)
    for i,col in enumerate(fields,1):
        ws.column_dimensions[get_column_letter(i)].width=min(34,max(15,len(col)+3))
        if col.endswith('_date') or col in ('effective_from','effective_to'): fmt=DATE
        elif col.endswith('_pct'): fmt=SQL_PCT
        elif col=='hhi': fmt='0.000000'
        elif col=='close_price': fmt='0.000000'
        elif any(x in col for x in ('exposure','value','cash','capital','pnl','nav','amount','limit','turnover','loss')) and not any(x in col for x in ('status','type','id','count','limits')): fmt='#,##0.00'
        else: fmt=None
        if fmt:
            for row in range(2,ws.max_row+1):
                cell=ws.cell(row,i)
                if cell.value is not None and not isinstance(cell.value,str): cell.number_format=fmt
    if k: ws.column_dimensions[get_column_letter(ws.max_column)].hidden=True


DSEL='Dashboard!$B$4'

def lookup(table, field, key=None, pct=False, date_cell=DSEL):
    if key is None:
        match=f'MATCH({date_cell},tblFirm[report_date],0)'
    else:
        match=f'MATCH(TEXT({date_cell},"yyyy-mm-dd")&"|"&{key},{table}[lookup_key],0)'
    expr=f'INDEX({table}[{field}],{match})'
    if pct: expr+='/100'
    if table == 'tblLimits':
        absent = '"NOT_EVALUATED"' if field == 'risk_status' else '""'
        return f'=IF(ISNA({match}),{absent},{expr})'
    return f'={expr}'


def selected_label(ws):
    write(ws,4,1,'Reporting Date',bold=True)
    write(ws,4,2,'=Dashboard!$B$4',DATE,bold=True,bg=PALE)


def dashboard(wb, data):
    ws=wb['Dashboard']
    title(ws,'YOONJAECHO SECURITIES  |  DAILY RISK REPORT','PUBLIC DEMO  /  Simulated prices and trades  /  USD  /  End-of-day price risk',10)
    widths(ws,[29,23,18,21,17,20,18,18,18,18])
    write(ws,4,1,'Reporting Date',bold=True)
    write(ws,4,2,data['tblFirm'][1][-1]['report_date'],DATE,bold=True,color=BLUE,bg='FFF1D1')
    write(ws,4,4,'Base Currency',bold=True); write(ws,4,5,'USD')
    wb.defined_names.add(DefinedName('ReportDates',attr_text=f"'Data_Firm'!$A$2:$A${len(data['tblFirm'][1])+1}"))
    dv=DataValidation(type='list',formula1='ReportDates',allow_blank=False,showErrorMessage=True,errorTitle='Invalid date',error='Select a trading date from the list.',errorStyle='stop')
    ws.add_data_validation(dv); dv.add(ws['B4'])
    headers(ws,7,['FIRM METRIC','VALUE','','RISK CONTROL','VALUE'])
    metrics=[('Firm NAV','nav',MONEY),('Gross Exposure','gross_exposure',MONEY),('Daily Price P&L','daily_price_pnl',MONEY),('Closing Cash','closing_cash',MONEY),('Firm Limit Utilization','firm_limit_utilization_pct',PCT),('Breached Limits','breached_limits',NUM),('Warning Limits','warning_limits',NUM),('Overall Risk Status','overall_risk_status',None)]
    for r,(label,field,fmt) in enumerate(metrics,8):
        write(ws,r,1,label,bold=True,bg=PALE)
        write(ws,r,2,lookup('tblFirm',field,pct=fmt==PCT),fmt,bold=True)
        ws.row_dimensions[r].height=23
    for r,(label,field,fmt) in enumerate([('Initial Capital','allocated_capital',MONEY),('Exposure Limit','firm_exposure_limit',MONEY),('Cash Ratio','cash_ratio_pct',PCT),('Cumulative Price P&L','cumulative_price_pnl',MONEY),('Evaluated Limits','evaluated_limits',NUM),('Active Positions','active_positions',NUM),('Daily Trades','trade_count',NUM),('Firm Exposure Status','firm_exposure_status',None)],8):
        write(ws,r,4,label,bold=True,bg=PALE); write(ws,r,5,lookup('tblFirm',field,pct=fmt==PCT),fmt,bold=True)
    status_cf(ws,'B',15,15); status_cf(ws,'E',15,15)
    headers(ws,18,['DESK','GROSS EXPOSURE','LIMIT','UTILIZATION','DAILY P&L','BREACHED','WARNINGS','OVERALL STATUS'])
    desk_names={r['desk_id']:r['desk_name'] for r in data['tblDesk'][1]}
    for r,(desk_id,name) in enumerate(sorted(desk_names.items()),19):
        k=f'{desk_id}'
        body(ws,r,[name,lookup('tblDesk','gross_exposure',k),lookup('tblDesk','desk_exposure_limit',k),lookup('tblDesk','desk_limit_utilization_pct',k,True),lookup('tblDesk','daily_price_pnl',k),lookup('tblDesk','breached_limits',k),lookup('tblDesk','warning_limits',k),lookup('tblDesk','overall_risk_status',k)],{2:MONEY,3:MONEY,4:PCT,5:MONEY,6:NUM,7:NUM})
    status_cf(ws,'H',19,22)
    ws.conditional_formatting.add('D19:D22',DataBarRule(start_type='num',start_value=0,end_type='num',end_value=1,color='739CC4',showValue=True))
    headers(ws,25,['BREACHED LIMIT','DESK','TICKER / SECTOR','UTILIZATION','EXCESS USD'])
    limit_last = 6 + len({r['limit_id'] for r in data['tblLimits'][1]})
    for row in range(26,31):
        n=row-25
        # The rank is generated on Limit Monitor for the selected date only.
        m=f'MATCH({n},\'Limit Monitor\'!$J$7:$J${limit_last},0)'
        vals=[f'=IF({n}>$B$13,"",INDEX(\'Limit Monitor\'!${c}$7:${c}${limit_last},{m}))' for c in ('B','C','D','G','I')]
        body(ws,row,vals,{4:PCT,5:MONEY})
    ws.merge_cells('A32:H32'); write(ws,32,1,'=IF(B13=0,"No breached limits on selected date",IF(B13>5,"Showing first 5 breached limits; see Limit Monitor for all.","All breached limits shown above."))',color=MUTED)
    ws.merge_cells('A34:H34'); write(ws,34,1,'Source: SQL reporting views | Price P&L excludes dividends, fees and taxes.',color=MUTED)
    ws.freeze_panes='B7'
    ws.print_options.horizontalCentered=True
    ws.print_area='A1:H34'
    ws.sheet_properties.pageSetUpPr.fitToPage=True
    ws.page_setup.orientation='landscape'; ws.page_setup.fitToWidth=1; ws.page_setup.fitToHeight=1


def desk_report(wb,data):
    ws=wb['Desk Risk']; title(ws,'DESK RISK  |  Daily overview','Selected date follows Dashboard. All monetary values in USD.',15); selected_label(ws)
    fields=[('NAV','nav',MONEY),('Gross Exposure','gross_exposure',MONEY),('Closing Cash','closing_cash',MONEY),('Daily Price P&L','daily_price_pnl',MONEY),('Cumulative P&L','cumulative_price_pnl',MONEY),('Cash Ratio','cash_ratio_pct',PCT),('Exposure Limit','desk_exposure_limit',MONEY),('Limit Utilization','desk_limit_utilization_pct',PCT),('Loss Utilization','daily_loss_utilization_pct',PCT),('Largest Position','largest_position_ticker',None),('Top 5 Weight','top5_concentration_pct',PCT),('HHI','hhi','0.000000'),('Breached Limits','breached_limits',NUM),('Overall Status','overall_risk_status',None)]
    headers(ws,6,['Desk']+[f[0] for f in fields])
    names={r['desk_id']:r['desk_name'] for r in data['tblDesk'][1]}
    for row,(k,name) in enumerate(sorted(names.items()),7):
        body(ws,row,[name]+[lookup('tblDesk',f,str(k),fmt==PCT) for _,f,fmt in fields],{i+2:fmt for i,(_,_,fmt) in enumerate(fields) if fmt})
    widths(ws,[21,22,22,22,20,22,14,20,17,17,18,16,14,16,18]); status_cf(ws,'O',7,10)
    ws.auto_filter.ref='A6:O10'
    chart=BarChart(); chart.type='col'; chart.title='Desk exposure limit utilization'; chart.y_axis.title='Utilization'; chart.y_axis.numFmt='0%'; chart.legend=None
    chart.add_data(Reference(ws,min_col=9,min_row=6,max_row=10),titles_from_data=True); chart.set_categories(Reference(ws,min_col=1,min_row=7,max_row=10)); chart.width=23; chart.height=10; ws.add_chart(chart,'A13')


def limits_report(wb,data):
    ws=wb['Limit Monitor']; title(ws,'LIMIT MONITOR  |  Daily policy evaluation','Selected date follows Dashboard. Filter Status to review exceptions. Status is taken directly from SQL.',9); selected_label(ws)
    headers(ws,6,['Limit ID','Limit Type','Desk','Instrument / Sector','Current Value','Limit Amount','Utilization','Status','Breach Amount','Breach rank'])
    latest={r['limit_id']:r for r in data['tblLimits'][1]}
    last = 6 + len(latest)
    for row,(k,r) in enumerate(sorted(latest.items()),7):
        key=f'$A{row}'
        body(ws,row,[k,r['limit_type'],r['desk_name'],r['ticker'] or r['sector'] or '—',lookup('tblLimits','current_value',key),lookup('tblLimits','limit_amount',key),lookup('tblLimits','limit_utilization_pct',key,True),lookup('tblLimits','risk_status',key),lookup('tblLimits','breach_amount',key),f'=IF(H{row}="BREACH",COUNTIF($H$7:H{row},"BREACH"),"")'],{1:NUM,5:MONEY,6:MONEY,7:PCT,9:MONEY})
    widths(ws,[12,24,19,24,22,22,17,17,22,14]); ws.column_dimensions['J'].hidden=True
    status_cf(ws,'H',7,last); ws.auto_filter.ref=f'A6:I{last}'; ws.freeze_panes='E7'


def breach_register(wb,data):
    ws=wb['Breach Register']; title(ws,'BREACH REGISTER  |  Full-period history',f"Full sample through {data['tblFirm'][1][-1]['report_date']}; independent of Dashboard date. Resolved means numerical return within limit, not approval.",13)
    for col,label,formula in [(1,'Total events','=COUNTA(tblBreaches[breach_event_id])'),(4,'Resolved','=COUNTIF(tblBreaches[event_status],"RESOLVED")'),(7,'Open at sample end','=COUNTIF(tblBreaches[event_status],"OPEN")')]:
        write(ws,4,col,label,bold=True); write(ws,4,col+1,formula,NUM,bold=True,bg=PALE)
    headers(ws,6,['Event ID','Limit Type','Desk','Ticker','Sector','Start','Last Breach','Resolution','Trading Days','Peak Utilization','Max Excess','Status','Suggested Follow-up'])
    events=sorted(data['tblBreaches'][1],key=lambda r:(r['event_status']!='OPEN',-r['breach_start_date'].toordinal(),r['limit_id']))
    for row,r in enumerate(events,7):
        body(ws,row,[r['breach_event_id'],r['limit_type'],r['desk_name'],r['ticker'],r['sector'],r['breach_start_date'],r['last_breach_date'],r['resolution_date'],r['breach_duration_days'],r['peak_utilization_pct']/100,r['max_breach_amount'],r['event_status'],'Review cause and proposed reduction' if r['event_status']=='OPEN' else 'Historical record'],{6:DATE,7:DATE,8:DATE,9:NUM,10:PCT,11:MONEY})
    widths(ws,[15,24,19,12,24,15,15,15,15,18,22,15,42]); status_cf(ws,'L',7,max(7,6+len(events))); ws.auto_filter.ref=f'A6:M{max(7,6+len(events))}'; ws.freeze_panes='F7'


def concentration(wb,data):
    ws=wb['Concentration']; title(ws,'CONCENTRATION  |  Instrument and sector risk','Selected date follows Dashboard. Direct listed exposures only; no ETF look-through.',8); selected_label(ws)
    headers(ws,6,['Ticker','Desk','Asset Class','Position Qty','Gross Exposure','Desk Weight','Firm Weight','Desk Rank'])
    positions={r['ticker']:r for r in data['tblPositions'][1]}
    for row,(ticker,r) in enumerate(sorted(positions.items(),key=lambda x:(x[1]['desk_id'],x[0])),7):
        key=f'$A{row}'
        body(ws,row,[ticker,r['desk_name'],r['asset_class'],lookup('tblPositions','position_quantity',key),lookup('tblPositions','gross_exposure',key),lookup('tblPositions','desk_concentration_pct',key,True),lookup('tblPositions','firm_concentration_pct',key,True),lookup('tblPositions','desk_exposure_rank',key)],{4:NUM,5:MONEY,6:PCT,7:PCT,8:NUM})
    headers(ws,39,['Equity Sector','Sector Exposure','Desk Weight','Active Positions'])
    for row,sector in enumerate(sorted({r['sector'] for r in data['tblSectors'][1]}),40):
        key=f'$A{row}'
        body(ws,row,[sector,lookup('tblSectors','sector_exposure',key),lookup('tblSectors','sector_concentration_pct',key,True),lookup('tblSectors','active_positions',key)],{2:MONEY,3:PCT,4:NUM})
    headers(ws,48,['Asset Class','Gross Exposure','Firm Weight','Active Positions'])
    for row,asset in enumerate(sorted({r['asset_class'] for r in data['tblAssets'][1]}),49):
        key=f'$A{row}'
        body(ws,row,[asset,lookup('tblAssets','gross_exposure',key),lookup('tblAssets','exposure_weight_pct',key,True),lookup('tblAssets','active_positions',key)],{2:MONEY,3:PCT,4:NUM})
    widths(ws,[29,23,22,18,23,17,17,15]); ws.auto_filter.ref='A6:H36'


def historical(wb,data):
    ws=wb['Historical Trend']; title(ws,'HISTORICAL TREND  |  Full sample',f"Full period {data['tblFirm'][1][0]['report_date']} to {data['tblFirm'][1][-1]['report_date']}; independent of Dashboard date.",15)
    headers(ws,6,['Date','NAV','Gross Exposure','Daily Price P&L','Firm Utilization','Breached Limits','Warning Limits','Cumulative P&L'])
    firm=data['tblFirm'][1]; fields=data['tblFirm'][0]
    for row,r in enumerate(firm,7):
        src=row-5
        def ref(field,pct=False): return f'=Data_Firm!{get_column_letter(fields.index(field)+1)}{src}'+('/100' if pct else '')
        body(ws,row,[ref('report_date'),ref('nav'),ref('gross_exposure'),ref('daily_price_pnl'),ref('firm_limit_utilization_pct',True),ref('breached_limits'),ref('warning_limits'),ref('cumulative_price_pnl')],{1:DATE,2:MONEY,3:MONEY,4:MONEY,5:PCT,6:NUM,7:NUM,8:MONEY})
    widths(ws,[16,22,22,22,18,17,17,22]+[15]*7)
    for anchor,chart_title,start,end,fmt in [('J6','NAV and gross exposure',2,3,'$0,,"M"'),('J25','Firm exposure limit utilization',5,5,'0%'),('J44','Breached and warning limits',6,7,'0'),('J63','Cumulative price P&L',8,8,'$0,,"M"')]:
        chart=LineChart(); chart.title=chart_title; chart.y_axis.numFmt=fmt; chart.width=24; chart.height=10
        chart.add_data(Reference(ws,min_col=start,max_col=end,min_row=6,max_row=6+len(firm)),titles_from_data=True)
        chart.set_categories(Reference(ws,min_col=1,min_row=7,max_row=6+len(firm))); chart.x_axis.tickLblSkip=25
        if start==end: chart.legend=None
        ws.add_chart(chart,anchor)
    ws.auto_filter.ref=f'A6:H{6+len(firm)}'


def main():
    data=read_data()
    wb=Workbook(); wb.remove(wb.active)
    for name in REPORTS: wb.create_sheet(name)
    for spec in SPECS: data_sheet(wb,spec,data[spec[2]])
    dashboard(wb,data); desk_report(wb,data); limits_report(wb,data); breach_register(wb,data); concentration(wb,data); historical(wb,data)
    wb.calculation=CalcProperties(calcMode='auto',fullCalcOnLoad=True,forceFullCalc=True)
    wb.active=0
    OUTPUT.parent.mkdir(parents=True,exist_ok=True)
    fd,tmp=tempfile.mkstemp(suffix='.xlsx',dir=OUTPUT.parent); os.close(fd)
    try:
        wb.save(tmp)
        # Verify workbook serialization and presence of formulas, not Excel calculation.
        check=load_workbook(tmp,read_only=True,data_only=False)
        try:
            require(check.sheetnames==REPORTS+[s[1] for s in SPECS],'Unexpected sheet list')
            require(check['Dashboard']['B8'].value.startswith('=INDEX('),'Missing dashboard formula')
            for _,sheet,table,_,_,_ in SPECS:
                require(check[sheet].max_row==max(2,len(data[table][1])+1),f'Excel row count mismatch: {sheet}')
        finally: check.close()
        if OUTPUT.exists():
            backup=OUTPUT.parent/'.backups'/f'Daily_Risk_Report_{datetime.now():%Y%m%d_%H%M%S_%f}.xlsx'
            backup.parent.mkdir(exist_ok=True)
            shutil.copy2(OUTPUT,backup)
            print(f'Previous workbook backed up: {backup}')
        os.replace(tmp,OUTPUT)
    finally:
        if os.path.exists(tmp): os.unlink(tmp)
    print('EXCEL REPORT BUILD COMPLETE')
    print(f'Report sheets: 6 | Data sheets: 7 | Data rows: {sum(len(v[1]) for v in data.values()):,}')
    print('CSV reconciliation and workbook structure: PASSED')
    print(f'Saved to: {OUTPUT}')
    print('Open in Excel to calculate formulas and verify the selected-date dashboard.')


if __name__=='__main__': main()
