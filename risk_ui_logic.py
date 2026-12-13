"""Presentation and snapshot validation helpers; SQL risk status is authoritative."""
from collections import Counter, defaultdict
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


def validate_risk_snapshot(firm, desk, limits, events):
    """Reconcile report counts and the exact consecutive breach-event partition.

    Inputs are lists of records with null values represented by None.
    Dates may be Python dates or pandas timestamps from validated CSVs.
    """
    def day(value):
        return str(value)[:10]

    def check(condition, message):
        if not condition:
            raise ValueError(message)

    states = {'NORMAL': 'normal_limits', 'WARNING': 'warning_limits',
              'BREACH': 'breached_limits'}
    dates = sorted({day(r['report_date']) for r in firm})
    check(bool(dates), 'Empty firm report')
    check({day(r['risk_date']) for r in limits} == set(dates),
          'Limit date coverage mismatch')
    check({day(r['report_date']) for r in desk} == set(dates),
          'Desk date coverage mismatch')
    check(len({(day(r['risk_date']), r['limit_id']) for r in limits}) == len(limits),
          'Duplicate daily limit evaluation')
    firm_counts, desk_counts = Counter(), Counter()
    for r in limits:
        status = r['risk_status']
        check(status in states, 'Unknown limit status')
        d = day(r['risk_date'])
        firm_counts[d, status] += 1
        if r['desk_id'] is not None:
            desk_counts[d, r['desk_id'], status] += 1
    for rows, counts, key in (
        (firm, firm_counts, lambda r: (day(r['report_date']),)),
        (desk, desk_counts, lambda r: (day(r['report_date']), r['desk_id'])),
    ):
        for r in rows:
            check(all(r[col] == counts[key(r) + (status,)]
                      for status, col in states.items()),
                  f"Daily limit status mismatch: {key(r)}")
            check(r['evaluated_limits'] == sum(r[col] for col in states.values()),
                  f"Daily evaluation count mismatch: {key(r)}")
    check(sum(r['evaluated_limits'] for r in firm) == len(limits),
          'Firm evaluation total mismatch')
    check(sum(r['evaluated_limits'] for r in desk) ==
          sum(r['desk_id'] is not None for r in limits),
          'Desk evaluation total mismatch')

    # Reconstruct every maximal sequence of breached trading days by policy ID.
    index = {d: i for i, d in enumerate(dates)}
    by_limit = defaultdict(list)
    evaluations = {}
    for r in limits:
        d = day(r['risk_date'])
        evaluations[r['limit_id'], d] = r
        if r['risk_status'] == 'BREACH':
            by_limit[r['limit_id']].append(d)
    expected = {}
    for limit_id, breach_days in by_limit.items():
        groups = []
        for d in sorted(breach_days):
            if not groups or index[d] != index[groups[-1][-1]] + 1:
                groups.append([])
            groups[-1].append(d)
        for number, group in enumerate(groups, 1):
            first, last = group[0], group[-1]
            next_index = index[last] + 1
            next_day = dates[next_index] if next_index < len(dates) else None
            next_row = evaluations.get((limit_id, next_day))
            policy_end = evaluations[limit_id, last]['effective_to']
            if next_row and next_row['risk_status'] in ('NORMAL', 'WARNING'):
                status, resolution = 'RESOLVED', next_day
            elif next_day is None:
                status, resolution = 'OPEN', None
            elif policy_end is not None and day(policy_end) < next_day:
                status, resolution = 'POLICY_EXPIRED', None
            else:
                status, resolution = 'DATA_GAP', None
            expected[limit_id, number] = (first, last, len(group), status, resolution)

    actual = {}
    for r in events:
        key = (r['limit_id'], r['breach_event_number'])
        check(key not in actual, 'Duplicate breach event sequence')
        check(r['breach_event_id'] == f"{int(key[0])}-{int(key[1])}",
              'Breach event ID mismatch')
        actual[key] = (day(r['breach_start_date']), day(r['last_breach_date']),
                       r['breach_duration_days'], r['event_status'],
                       day(r['resolution_date']) if r['resolution_date'] is not None else None)
    check(actual == expected, 'Breach event reconciliation mismatch')
