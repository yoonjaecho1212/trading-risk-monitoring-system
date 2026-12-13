"""Presentation helpers: SQL risk status is authoritative."""
STATUS_CODES = {'NORMAL': 0, 'WARNING': 1, 'BREACH': 2, 'NOT_EVALUATED': 3}
STATUS_COLORS = ['#39B59A', '#E2B04C', '#E26D78', '#8895A7']

def status_heatmap(frame, row_order, date_order):
    status = frame.pivot(index='row', columns='risk_date', values='risk_status').reindex(index=row_order, columns=date_order)
    unknown = set(frame['risk_status'].dropna()) - set(STATUS_CODES)
    if unknown:
        raise ValueError(f'Unexpected SQL risk statuses: {unknown}')
    return status.apply(lambda col: col.map(STATUS_CODES)), status


def discrete_colorscale():
    return [[edge, color] for i, color in enumerate(STATUS_COLORS) for edge in (i/4, (i+1)/4)]
