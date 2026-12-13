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


def validate_report_keys(frame, columns, filename, allow_empty=False):
    """Allow a header-only event register, but reject missing or duplicate keys."""
    if not set(columns).issubset(frame.columns):
        raise ValueError(f'Missing key columns in {filename}')
    if (frame.empty and not allow_empty) or frame[columns].isna().any().any() or frame.duplicated(columns).any():
        raise ValueError(f'Empty, missing or duplicate keys in {filename}')
