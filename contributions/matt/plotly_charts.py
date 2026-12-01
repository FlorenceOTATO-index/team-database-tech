"""Optional Plotly figures for Matt's seven new standalone SQL queries.

This module only transforms supplied columns/rows. It does not import Ryan's
dashboard, open files, connect to a database, or register any chart with an app.
Colors and typography follow Ryan's pinned-main figures.py; code is independent.
Author: Tzu-Yang Huang (Matt), developed with AI assistance.
"""
from __future__ import annotations

from html import escape
import textwrap
from typing import Any, Iterable, Mapping, Sequence

import plotly.graph_objects as go
from plotly.subplots import make_subplots

BLUE, ORANGE, AQUA, GRAY = '#3987e5', '#d95926', '#199e70', '#3a4150'
INK, INK2, MUTED, GRID, AXIS = '#eef0f3', '#b4bac6', '#8a93a5', '#262c38', '#3a4150'
RAMP = ['#2a2118', '#4a3415', '#7a5114', '#a96d17', '#d98e24', '#f5b84f']
AMBER_SCALE = [[i / (len(RAMP) - 1), color] for i, color in enumerate(RAMP)]
GROUP_COLORS = {'One vehicle': BLUE, 'Multiple vehicles': ORANGE}
GROUPS = ('One vehicle', 'Multiple vehicles')

METADATA = {
    'M01': {'title': 'Fatal crashes and deaths by area and crash type', 'level': 'basic',
            'chart': 'grouped count bars and mean-fatalities bars',
            'units': 'fatal crashes; mean deaths per fatal crash with known fatalities', 'optional': True},
    'M02': {'title': 'Vehicle body mix within each crash type', 'level': 'basic',
            'chart': 'grouped horizontal share bars', 'units': '% of vehicles in each crash stratum', 'optional': True},
    'M03': {'title': 'Hourly speeding involvement by crash type', 'level': 'advanced',
            'chart': 'two hourly lines with low-sample open markers', 'units': '% of known-speeding-status vehicles', 'optional': True},
    'M04': {'title': 'Body types above their own rollover baseline', 'level': 'advanced',
            'chart': 'horizontal baseline-gap bars', 'units': 'percentage points above the same-crash-type baseline', 'optional': True},
    'M05': {'title': 'Speeding and rollover on the same vehicle', 'level': 'advanced',
            'chart': 'two complete 2×2 heatmaps', 'units': '% of vehicles with both statuses valid', 'optional': True},
    'M06': {'title': 'Within-state speeding gaps by crash type', 'level': 'advanced',
            'chart': 'state gap dot plot with low-sample open markers', 'units': 'one-vehicle minus multiple-vehicle speeding share (pp)', 'optional': True},
    'M07': {'title': 'Speeding by area, crash type and hour band', 'level': 'advanced',
            'chart': 'detail heatmaps with separately identified rollup totals', 'units': '% of known-speeding-status vehicles', 'optional': True},
}
for _metadata in METADATA.values():
    _metadata['author'] = 'Tzu-Yang Huang (Matt)'


def _records(columns: Sequence[str], rows: Iterable[Sequence[Any]], required: Iterable[str]):
    if len(set(columns)) != len(columns):
        raise ValueError('Duplicate SQL column names are ambiguous')
    missing = set(required) - set(columns)
    if missing:
        raise ValueError('Missing SQL columns: ' + ', '.join(sorted(missing)))
    records = []
    for row in rows:
        if len(row) != len(columns):
            raise ValueError('SQL row width does not match columns')
        records.append(dict(zip(columns, row)))
    return records


def _pct(numerator, denominator):
    if numerator is None or denominator is None or denominator <= 0:
        return None
    return 100.0 * float(numerator) / float(denominator)


def _fmt(value):
    return 'not available' if value is None else f'{value:,.0f}'


def _label(value, width=40):
    return '<br>'.join(escape(line, quote=False) for line in textwrap.wrap(str(value), width=width,
        break_long_words=True, break_on_hyphens=False, max_lines=2, placeholder='…'))


def _axis(title):
    return dict(title=dict(text=title, font=dict(color=MUTED), standoff=12),
                gridcolor=GRID, zerolinecolor=AXIS, linecolor=AXIS,
                tickfont=dict(color=MUTED), fixedrange=True)


def _style(fig, query_id, height=510, **overrides):
    settings = dict(height=height, autosize=True, margin=dict(l=75, r=28, t=102, b=142),
        title=dict(text=METADATA[query_id]['title'], x=0, xanchor='left',
                   y=1, yref='container', yanchor='top', pad=dict(t=12),
                   font=dict(color=INK, size=18)),
        paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
        font=dict(family='Inter, system-ui, sans-serif', size=12, color=INK2),
        hoverlabel=dict(bgcolor='#20283a', bordercolor='rgba(255,255,255,0.15)',
                        font=dict(family='Inter, sans-serif', size=12.5, color=INK)),
        showlegend=True, legend=dict(orientation='h', x=0, xanchor='left',
            y=1.01, yanchor='bottom', font=dict(size=12, color=INK2)),
        bargap=0.25, bargroupgap=0.08, dragmode=False)
    settings.update(overrides)
    fig.update_layout(**settings)
    return fig


def _footer_text(fig, text):
    lines = []
    for line in text.split('<br>'):
        lines.extend(textwrap.wrap(line, width=125, break_long_words=False, break_on_hyphens=False) or [''])
    required = 82 + 15 * len(lines) + 18
    if required > fig.layout.margin.b:
        delta = required - fig.layout.margin.b
        fig.layout.height += delta
        fig.layout.margin.b = required
    return '<br>'.join(lines)


def _note(fig, text):
    # Pixel offset plus a reserved margin keeps notes clear of x-axis titles.
    fig.add_annotation(x=0, y=0, xref='paper', yref='paper', yshift=-82,
        xshift=16 - fig.layout.margin.l,
        xanchor='left', yanchor='top', align='left', text=_footer_text(fig, text),
        showarrow=False, font=dict(size=11, color=MUTED))


def _finish(fig, query_id, ctx):
    label = str((ctx or {}).get('scope_label', 'Provided SQL result scope'))
    fig.update_layout(meta={'query_id': query_id, 'author': 'Tzu-Yang Huang (Matt)',
        'optional': True, 'units': METADATA[query_id]['units'], 'scope_label': label})
    # Scope comes from the caller; do not infer national coverage from the rows.
    for annotation in reversed(fig.layout.annotations):
        if annotation.yref == 'paper' and annotation.y == 0 and annotation.yshift == -82:
            annotation.text = _footer_text(fig, annotation.text + '<br>Scope: ' + escape(label))
            break
    return fig


def _group_names(records):
    names = {r['crash_type'] for r in records}
    return [g for g in GROUPS if g in names] + sorted(names - set(GROUPS))


def _coverage(records, group_field, fields):
    """Take one repeated stratum-coverage record, never sum repeated baselines."""
    result = {}
    for row in records:
        key = row[group_field]
        values = tuple(row[field] for field in fields)
        if key in result and result[key] != values:
            raise ValueError('Inconsistent repeated coverage for ' + str(key))
        result[key] = values
    return result


def _m01(columns, rows, ctx):
    records = _records(columns, rows, ('area_code', 'area_label', 'crash_type', 'fatal_crashes',
        'fatalities', 'crashes_known_fatalities', 'mean_fatalities_per_crash', 'crashes_missing_fatalities'))
    areas = [r['area_label'] for r in sorted(records, key=lambda r: r['area_code'] if r['area_code'] is not None else 999)]
    areas = list(dict.fromkeys(areas))
    fig = make_subplots(rows=1, cols=2, horizontal_spacing=0.17,
        subplot_titles=('Fatal-crash count', 'Mean fatalities per crash'))
    for group in _group_names(records):
        found = {r['area_label']: r for r in records if r['crash_type'] == group}
        ordered = [found.get(area) for area in areas]
        data = [[r['fatalities'], r['crashes_known_fatalities'], r['crashes_missing_fatalities']]
                if r else [None] * 3 for r in ordered]
        color = GROUP_COLORS.get(group, AQUA)
        fig.add_trace(go.Bar(x=areas, y=[r['fatal_crashes'] if r else None for r in ordered],
            name=group, legendgroup=group, marker=dict(color=color), customdata=data,
            hovertemplate='<b>' + escape(group) + ' · %{x}</b><br>%{y:,} fatal crashes'
                '<br>%{customdata[0]:,} fatalities<br>%{customdata[1]:,} crashes with known fatalities'
                '<br>%{customdata[2]:,} crashes with missing fatalities<extra></extra>'), row=1, col=1)
        fig.add_trace(go.Bar(x=areas,
            y=[float(r['mean_fatalities_per_crash']) if r and r['mean_fatalities_per_crash'] is not None else None for r in ordered],
            name=group, legendgroup=group, showlegend=False,
            marker=dict(color=color, pattern=dict(shape=['/' if r and r['crashes_known_fatalities'] < 30 else '' for r in ordered])),
            customdata=data,
            hovertemplate='<b>' + escape(group) + ' · %{x}</b><br>%{y:.3f} fatalities per fatal crash'
                '<br>%{customdata[0]:,} fatalities / %{customdata[1]:,} known-fatality crashes'
                '<br>%{customdata[2]:,} missing-fatality crashes<extra></extra>'), row=1, col=2)
    _style(fig, 'M01', barmode='group')
    fig.update_layout(legend=dict(y=1.17))
    fig.update_xaxes(**_axis('Area'))
    fig.update_yaxes(**_axis('Fatal crashes (count)'), rangemode='tozero', row=1, col=1)
    fig.update_yaxes(**_axis('Mean fatalities per fatal crash'), rangemode='tozero', row=1, col=2)
    _note(fig, 'Crash n=' + _fmt(sum(r['fatal_crashes'] for r in records)) +
        '; known-fatality n=' + _fmt(sum(r['crashes_known_fatalities'] for r in records)) +
        '; missing-fatality n=' + _fmt(sum(r['crashes_missing_fatalities'] for r in records)) +
        '<br>Unknown area/crash types remain separate. Hatched mean bars: denominator n&lt;30.')
    return _finish(fig, 'M01', ctx)


def _m02(columns, rows, ctx):
    records = _records(columns, rows, ('crash_type', 'body_type_code', 'body_type', 'body_type_status',
        'vehicles', 'vehicles_with_unit_record', 'vehicles_missing_unit_record'))
    totals = {g: sum(r['vehicles'] for r in records if r['crash_type'] == g) for g in _group_names(records)}
    sizes = {}
    for row in records:
        if row['body_type_code'] not in (-1, 98, 99):
            sizes[row['body_type_code']] = sizes.get(row['body_type_code'], 0) + row['vehicles']
    # Preserve NULL/98/99 as individual categories; aggregate only remaining
    # reported codes. Every vehicle still contributes to exactly one share.
    top = sorted(sizes, key=lambda code: (-sizes[code], code))[:12]
    keep = set(top) | {-1, 98, 99}
    other = object()
    grouped = {}
    labels = {}
    for row in records:
        code = row['body_type_code'] if row['body_type_code'] in keep else other
        label = (str(row['body_type_code']) + ' · ' + str(row['body_type'])) if code is not other else 'Other reported body types'
        labels[code] = label
        key = (row['crash_type'], code)
        target = grouped.setdefault(key, {'vehicles': 0, 'missing': 0, 'status': row['body_type_status'] if code is not other else 'REPORTED_TYPES_GROUPED'})
        target['vehicles'] += row['vehicles']
        target['missing'] += row['vehicles_missing_unit_record']
    order = [code for code in top if code in labels]
    if other in labels:
        order.append(other)
    order += [code for code in (-1, 98, 99) if code in labels]
    ticks = [_label(labels[code]) for code in order]
    fig = go.Figure()
    for group, denominator in totals.items():
        found = [grouped.get((group, code)) for code in order]
        # Absent cells genuinely have zero vehicles in this complete composition.
        counts = [r['vehicles'] if r else 0 for r in found]
        fig.add_trace(go.Bar(y=ticks, x=[_pct(n, denominator) for n in counts], orientation='h',
            name=group, marker=dict(color=GROUP_COLORS.get(group, AQUA),
                pattern=dict(shape='/' if denominator < 30 else '')),
            customdata=[[n, denominator, r['missing'] if r else 0,
                         r['status'] if r else 'NO_OBSERVED_VEHICLES', escape(labels[code], quote=False)]
                        for n, r, code in zip(counts, found, order)],
            hovertemplate='<b>' + escape(group) + ' · %{customdata[4]}</b><br>%{x:.2f}%'
                '<br>%{customdata[0]:,} / %{customdata[1]:,} vehicles'
                '<br>%{customdata[2]:,} missing crash_unit records<br>%{customdata[3]}<extra></extra>'))
    _style(fig, 'M02', height=max(540, len(order) * 44 + 250), barmode='group',
        margin=dict(l=310, r=45, t=102, b=142))
    fig.update_xaxes(**_axis('Share of all vehicles in that crash type (%)'), ticksuffix='%', rangemode='tozero')
    fig.update_yaxes(**_axis('Body type'), type='category', autorange='reversed', showgrid=False)
    _note(fig, 'Vehicle n=' + _fmt(sum(totals.values())) + '; missing unit-record n=' +
        _fmt(sum(r['vehicles_missing_unit_record'] for r in records)) +
        '<br>Top 12 reported codes plus Other; NULL/98/99 stay distinct. No body-type rows excluded. Hatched series: group n&lt;30.')
    return _finish(fig, 'M02', ctx)


def _m03(columns, rows, ctx):
    records = _records(columns, rows, ('crash_type', 'crash_hour', 'vehicles_known_status', 'vehicles_speeding',
        'vehicles_excluded_speeding_status', 'sample_status', 'speeding_rank_within_crash_type',
        'change_from_previous_hour_pp', 'stratum_vehicles_excluded_hour', 'vehicles_excluded_unknown_crash_type'))
    fig = go.Figure()
    for group in GROUPS:
        found = {r['crash_hour']: r for r in records if r['crash_type'] == group}
        if not found:
            continue
        observed = [found.get(hour) for hour in range(24)]
        fig.add_trace(go.Scatter(x=list(range(24)),
            y=[_pct(r['vehicles_speeding'], r['vehicles_known_status']) if r else None for r in observed],
            name=group, mode='lines+markers', connectgaps=False,
            line=dict(color=GROUP_COLORS[group], width=2),
            marker=dict(size=7, color=GROUP_COLORS[group],
                symbol=['circle-open' if r and r['sample_status'] != 'OK' else 'circle' for r in observed]),
            customdata=[[r['vehicles_speeding'], r['vehicles_known_status'], r['vehicles_excluded_speeding_status'],
                         r['sample_status'], r['speeding_rank_within_crash_type'], r['change_from_previous_hour_pp']]
                        if r else [None] * 6 for r in observed],
            hovertemplate='<b>' + group + ' · %{x}:00</b><br>%{y:.2f}% speeding'
                '<br>%{customdata[0]:,} / %{customdata[1]:,} known-status vehicles'
                '<br>%{customdata[2]:,} excluded status · %{customdata[3]}'
                '<br>Within-group rank: %{customdata[4]}<br>Adjacent-hour change: %{customdata[5]} pp<extra></extra>'))
    _style(fig, 'M03')
    fig.update_xaxes(**_axis('Crash hour'), tickvals=[0, 4, 8, 12, 16, 20, 23],
                     ticktext=['00:00', '04:00', '08:00', '12:00', '16:00', '20:00', '23:00'])
    fig.update_yaxes(**_axis('Speeding among known-status vehicles (%)'), ticksuffix='%', rangemode='tozero')
    invalid_hours = sum(v[0] for v in _coverage(records, 'crash_type', ('stratum_vehicles_excluded_hour',)).values())
    unknown_type = max(r['vehicles_excluded_unknown_crash_type'] for r in records)
    _note(fig, 'Known-hour valid-status n=' + _fmt(sum(r['vehicles_known_status'] for r in records)) +
        '; excluded status n=' + _fmt(sum(r['vehicles_excluded_speeding_status'] for r in records)) +
        '<br>Excluded hour n=' + _fmt(invalid_hours) + '; unknown crash-type n=' + _fmt(unknown_type) +
        '. Open markers: n&lt;30; no rank/change. Gaps remain missing; no midnight wrap.')
    return _finish(fig, 'M03', ctx)


def _m04(columns, rows, ctx):
    records = _records(columns, rows, ('crash_type', 'body_type_code', 'body_type', 'vehicles_rollover_applicable',
        'vehicles_rolled_over', 'vehicles_excluded_rollover_status', 'stratum_vehicles_rollover_applicable',
        'stratum_vehicles_rolled_over', 'stratum_vehicles_excluded_body_type', 'stratum_vehicles_excluded_rollover_status',
        'minimum_applicable_sample', 'vehicles_excluded_unknown_crash_type'))
    def difference(row):
        rate = _pct(row['vehicles_rolled_over'], row['vehicles_rollover_applicable'])
        baseline = _pct(row['stratum_vehicles_rolled_over'], row['stratum_vehicles_rollover_applicable'])
        return None if rate is None or baseline is None else rate - baseline
    ranked = sorted(records, key=lambda r: (difference(r) is None, -(difference(r) or 0)))
    codes = list(dict.fromkeys(r['body_type_code'] for r in ranked))
    names = {r['body_type_code']: _label(str(r['body_type_code']) + ' · ' + str(r['body_type'])) for r in records}
    fig = go.Figure()
    for group in GROUPS:
        found = {r['body_type_code']: r for r in records if r['crash_type'] == group}
        present = [code for code in codes if code in found]
        source = [found[code] for code in present]
        gaps = [difference(r) for r in source]
        if source:
            fig.add_trace(go.Bar(y=[names[code] for code in present], x=gaps, orientation='h', name=group,
                marker=dict(color=GROUP_COLORS[group]),
                customdata=[[r['vehicles_rolled_over'], r['vehicles_rollover_applicable'],
                    _pct(r['vehicles_rolled_over'], r['vehicles_rollover_applicable']),
                    _pct(r['stratum_vehicles_rolled_over'], r['stratum_vehicles_rollover_applicable']),
                    r['vehicles_excluded_rollover_status'], escape(str(r['body_type_code']) + ' · ' + str(r['body_type']), quote=False)] for r in source],
                hovertemplate='<b>' + group + ' · %{customdata[5]}</b><br>+%{x:.4f} percentage points'
                    '<br>%{customdata[2]:.2f}% rollover vs %{customdata[3]:.2f}% stratum baseline'
                    '<br>%{customdata[0]:,} / %{customdata[1]:,} applicable vehicles'
                    '<br>%{customdata[4]:,} excluded rollover status<extra></extra>'))
    _style(fig, 'M04', height=max(540, len(codes) * 44 + 250), barmode='group',
        margin=dict(l=310, r=40, t=102, b=142))
    fig.update_xaxes(**_axis('Rollover share minus same-crash-type baseline (pp)'), rangemode='tozero')
    fig.update_yaxes(**_axis('Body type'), type='category', autorange='reversed', categoryorder='array',
                     categoryarray=[names[code] for code in codes], showgrid=False)
    coverage = _coverage(records, 'crash_type', ('stratum_vehicles_rollover_applicable',
        'stratum_vehicles_excluded_body_type', 'stratum_vehicles_excluded_rollover_status'))
    _note(fig, 'Applicable baseline n by returned stratum: ' + '; '.join(
        escape(group) + '=' + _fmt(values[0]) for group, values in coverage.items()) +
        '<br>Excluded body/status by returned stratum: ' + '; '.join(escape(group) + '=' +
            _fmt(values[1]) + '/' + _fmt(values[2]) for group, values in coverage.items()) +
        '; unknown crash type=' + _fmt(max(r['vehicles_excluded_unknown_crash_type'] for r in records)) +
        '<br>Above-baseline candidates only; n≥' + _fmt(min(r['minimum_applicable_sample'] for r in records)) +
        '. Baseline includes unknown body types. Body/status exclusions overlap; do not add.')
    return _finish(fig, 'M04', ctx)


def _m05(columns, rows, ctx):
    records = _records(columns, rows, ('crash_type', 'speeding_flag', 'rollover_flag', 'vehicles',
        'vehicles_both_valid', 'vehicles_excluded_either_status', 'vehicles_with_same_speeding_status',
        'rollover_vehicles_with_same_speeding_status', 'excluded_speeding_only', 'excluded_rollover_only',
        'excluded_both_statuses', 'vehicles_excluded_unknown_crash_type'))
    fig = make_subplots(rows=1, cols=2, horizontal_spacing=0.18)
    notes = []
    for col, group in enumerate(GROUPS, 1):
        found = {(r['speeding_flag'], r['rollover_flag']): r for r in records if r['crash_type'] == group}
        if not found:
            continue
        if set(found) != {(0, 0), (0, 1), (1, 0), (1, 1)}:
            raise ValueError('M05 needs the complete four joint cells per returned stratum')
        z, text, data = [], [], []
        for speed in (0, 1):
            zr, tr, dr = [], [], []
            for roll in (0, 1):
                row = found[speed, roll]
                share = _pct(row['vehicles'], row['vehicles_both_valid'])
                zr.append(share)
                tr.append(f"{row['vehicles']:,}<br>{share:.2f}%" if share is not None else 'No valid status')
                dr.append([row['vehicles'], row['vehicles_both_valid'], row['vehicles_with_same_speeding_status'],
                    row['rollover_vehicles_with_same_speeding_status'],
                    ('not available (n=0)' if not row['vehicles_with_same_speeding_status'] else
                     f"{_pct(row['rollover_vehicles_with_same_speeding_status'], row['vehicles_with_same_speeding_status']):.2f}%"),
                    row['excluded_speeding_only'], row['excluded_rollover_only'], row['excluded_both_statuses']])
            z.append(zr); text.append(tr); data.append(dr)
        first = next(iter(found.values()))
        fig.add_trace(go.Heatmap(x=['No rollover', 'Rollover'], y=['No speeding', 'Speeding'], z=z,
            coloraxis='coloraxis', text=text, texttemplate='%{text}', textfont=dict(color=INK, size=13),
            customdata=data, xgap=3, ygap=3,
            hovertemplate='<b>' + group + '</b><br>%{y} · %{x}'
                '<br>%{customdata[0]:,} / %{customdata[1]:,} both-valid vehicles (%{z:.2f}%)'
                '<br>Conditional rollover: %{customdata[4]}'
                '<br>%{customdata[3]:,} / %{customdata[2]:,} with this speeding status'
                '<br>Excluded speeding-only / rollover-only / both: %{customdata[5]:,} / %{customdata[6]:,} / %{customdata[7]:,}<extra></extra>'), row=1, col=col)
        fig.add_annotation(x=0.205 if col == 1 else 0.795, y=1, xref='paper', yref='paper', yshift=16,
            text=group + '; both-valid n=' + _fmt(first['vehicles_both_valid']) +
                (' (low N)' if first['vehicles_both_valid'] < 30 else ''), showarrow=False,
            font=dict(color=INK2, size=12))
        notes.append(group + ' excluded=' + _fmt(first['vehicles_excluded_either_status']))
    _style(fig, 'M05', showlegend=False, margin=dict(l=98, r=100, t=102, b=142),
        coloraxis=dict(colorscale=AMBER_SCALE, cmin=0, cmax=100,
            colorbar=dict(title=dict(text='% of<br>both-valid'), ticksuffix='%', thickness=10)))
    fig.update_xaxes(**_axis('Rollover status'), showgrid=False)
    fig.update_yaxes(**_axis('Speeding status'), showgrid=False)
    _note(fig, '; '.join(notes) + '<br>Cells share the both-valid denominator. Conditional rollover uses the speeding-status subtotal; repeated conditional rates are not added.')
    return _finish(fig, 'M05', ctx)


def _m06(columns, rows, ctx):
    records = _records(columns, rows, ('state_code', 'state', 'one_known_status', 'one_excluded_status',
        'one_speeding', 'multi_known_status', 'multi_excluded_status', 'multi_speeding',
        'scope_one_known_status', 'scope_one_speeding', 'scope_multi_known_status', 'scope_multi_speeding',
        'gap_rank', 'sample_status', 'minimum_known_per_group', 'vehicles_excluded_unknown_crash_type'))
    def gap(row):
        one, multi = _pct(row['one_speeding'], row['one_known_status']), _pct(row['multi_speeding'], row['multi_known_status'])
        return None if one is None or multi is None else one - multi
    ordered = sorted(records, key=lambda r: (gap(r) is None, -(gap(r) or 0), str(r['state_code'])))
    labels = [escape(str(r['state_code']) + ' · ' + str(r['state'])) +
              (' · unavailable' if gap(r) is None else '') for r in ordered]
    fig = go.Figure()
    for ranked, label, color in ((True, 'Meets ranking thresholds', BLUE), (False, 'Unranked / low sample', GRAY)):
        subset = [(name, r) for name, r in zip(labels, ordered) if (r['gap_rank'] is not None) == ranked]
        if subset:
            fig.add_trace(go.Scatter(x=[gap(r) for _, r in subset], y=[name for name, _ in subset],
                mode='markers', name=label, marker=dict(color=color, size=9,
                    symbol='circle' if ranked else 'circle-open'),
                customdata=[[_pct(r['one_speeding'], r['one_known_status']), r['one_speeding'], r['one_known_status'],
                    r['one_excluded_status'], _pct(r['multi_speeding'], r['multi_known_status']),
                    r['multi_speeding'], r['multi_known_status'], r['multi_excluded_status'],
                    r['sample_status'], r['gap_rank']] for _, r in subset],
                hovertemplate='<b>%{y}</b><br>One − multiple: %{x:.2f} pp'
                    '<br>One: %{customdata[0]:.2f}% (%{customdata[1]:,}/%{customdata[2]:,}); excluded %{customdata[3]:,}'
                    '<br>Multiple: %{customdata[4]:.2f}% (%{customdata[5]:,}/%{customdata[6]:,}); excluded %{customdata[7]:,}'
                    '<br>%{customdata[8]} · rank %{customdata[9]}<extra></extra>'))
    first = ordered[0]
    one_scope = _pct(first['scope_one_speeding'], first['scope_one_known_status'])
    multi_scope = _pct(first['scope_multi_speeding'], first['scope_multi_known_status'])
    benchmark = None if one_scope is None or multi_scope is None else one_scope - multi_scope
    if benchmark is not None:
        fig.add_trace(go.Scatter(x=[benchmark, benchmark], y=[labels[0], labels[-1]], mode='lines',
            line=dict(color=ORANGE, dash='dot'), hoverinfo='skip', name=f'Scoped pooled gap {benchmark:.2f} pp'))
    _style(fig, 'M06', height=max(540, len(ordered) * 23 + 250), margin=dict(l=180, r=35, t=102, b=142))
    fig.update_xaxes(**_axis('One-vehicle minus multiple-vehicle speeding share (pp)'), zeroline=True)
    fig.update_yaxes(**_axis('State'), autorange='reversed', type='category', categoryorder='array',
        categoryarray=labels, tickmode='array', tickvals=labels, ticktext=labels, showgrid=False)
    _note(fig, 'Scope known-status n: one=' + _fmt(first['scope_one_known_status']) +
        ', multiple=' + _fmt(first['scope_multi_known_status']) +
        '; unknown crash-type excluded=' + _fmt(first['vehicles_excluded_unknown_crash_type']) +
        '<br>Ranking requires n≥' + _fmt(first['minimum_known_per_group']) +
        ' in each type and a known state. All states remain; unavailable pairs are not zero. Benchmark is pooled counts, not mean state rates.')
    return _finish(fig, 'M06', ctx)


def _m07(columns, rows, ctx):
    records = _records(columns, rows, ('row_level', 'grouping_area', 'grouping_crash_type', 'grouping_hour_band',
        'area_label', 'crash_type', 'hour_band_order', 'hour_band', 'total_vehicles', 'vehicles_known_status',
        'vehicles_excluded_speeding_status', 'vehicles_speeding', 'sample_status', 'scope_total_vehicles',
        'vehicles_excluded_unknown_crash_type', 'vehicles_excluded_area', 'vehicles_excluded_hour'))
    detail = [r for r in records if (r['grouping_area'], r['grouping_crash_type'], r['grouping_hour_band']) == (0, 0, 0)]
    if not detail:
        return None
    subtotal = [r for r in records if (r['grouping_area'], r['grouping_crash_type'], r['grouping_hour_band']) != (0, 0, 0)]
    grand = [r for r in subtotal if (r['grouping_area'], r['grouping_crash_type'], r['grouping_hour_band']) == (1, 1, 1)]
    if len(grand) != 1 or any(sum(r[field] for r in detail) != grand[0][field]
                              for field in ('total_vehicles', 'vehicles_known_status', 'vehicles_speeding')):
        raise ValueError('M07 requires the complete detail rows and one matching grand total')
    bands = {0: '00-05', 1: '06-11', 2: '12-17', 3: '18-23'}
    pairs = list(dict.fromkeys((r['area_label'], r['crash_type']) for r in detail))
    lookup = {(r['area_label'], r['crash_type'], r['hour_band_order']): r for r in detail}
    z, text, data = [], [], []
    for area, group in pairs:
        zr, tr, dr = [], [], []
        for order in bands:
            row = lookup.get((area, group, order))
            value = _pct(row['vehicles_speeding'], row['vehicles_known_status']) if row else None
            zr.append(value)
            tr.append(f"{value:.1f}%{' *' if row['sample_status'] != 'OK' else ''}<br>n={_fmt(row['vehicles_known_status'])}"
                      if value is not None else 'No valid status')
            dr.append([row['vehicles_speeding'], row['vehicles_known_status'], row['total_vehicles'],
                       row['vehicles_excluded_speeding_status'], row['sample_status']] if row else [None] * 5)
        z.append(zr); text.append(tr); data.append(dr)
    fig = make_subplots(rows=2, cols=1, row_heights=[0.50, 0.50], vertical_spacing=0.22,
        subplot_titles=('Detail cells only', 'Separately computed weighted rollup rows'))
    fig.add_trace(go.Heatmap(x=list(bands.values()), y=[escape(area + ' / ' + group) for area, group in pairs],
        z=z, text=text, texttemplate='%{text}', textfont=dict(color=INK, size=12), customdata=data,
        coloraxis='coloraxis', xgap=3, ygap=3,
        hovertemplate='<b>%{y} · %{x}</b><br>%{z:.2f}% speeding'
            '<br>%{customdata[0]:,} / %{customdata[1]:,} known-status vehicles'
            '<br>%{customdata[2]:,} total; %{customdata[3]:,} excluded status · %{customdata[4]}<extra></extra>'), row=1, col=1)
    subtotal_labels = []
    for row in subtotal:
        if row['row_level'] == 'GRAND_TOTAL':
            name = 'Grand total'
        elif row['row_level'] == 'AREA_SUBTOTAL':
            name = str(row['area_label']) + ' / all crash types'
        else:
            name = str(row['area_label']) + ' / ' + str(row['crash_type'])
        subtotal_labels.append(escape(name))
    fig.add_trace(go.Bar(x=[_pct(r['vehicles_speeding'], r['vehicles_known_status']) for r in subtotal],
        y=subtotal_labels, orientation='h', showlegend=False,
        marker=dict(color=[GROUP_COLORS.get(r['crash_type'], AQUA) if r['row_level'] == 'CRASH_TYPE_SUBTOTAL' else AQUA
                           for r in subtotal], pattern=dict(shape=['/' if r['sample_status'] != 'OK' else '' for r in subtotal])),
        customdata=[[r['vehicles_speeding'], r['vehicles_known_status'], r['vehicles_excluded_speeding_status'], r['row_level']] for r in subtotal],
        hovertemplate='<b>%{y}</b><br>%{x:.2f}% speeding<br>%{customdata[0]:,} / %{customdata[1]:,} known-status vehicles'
            '<br>%{customdata[2]:,} excluded status<br>%{customdata[3]}<extra></extra>'), row=2, col=1)
    _style(fig, 'M07', height=850, showlegend=False, margin=dict(l=215, r=100, t=102, b=142),
        coloraxis=dict(colorscale=AMBER_SCALE, cmin=0, cmax=100, colorbar=dict(
            title=dict(text='Speeding %'), ticksuffix='%', thickness=10, y=0.83, len=0.35)))
    fig.update_xaxes(**_axis('Crash-hour band'), type='category', categoryorder='array',
        categoryarray=list(bands.values()), row=1, col=1)
    fig.update_yaxes(**_axis('Area / crash type'), autorange='reversed', row=1, col=1)
    fig.update_xaxes(**_axis('Speeding among known-status vehicles (%)'), ticksuffix='%', rangemode='tozero', row=2, col=1)
    fig.update_yaxes(**_axis('Rollup level'), autorange='reversed', showgrid=False, row=2, col=1)
    first = records[0]
    _note(fig, 'Detail valid n=' + _fmt(sum(r['vehicles_known_status'] for r in detail)) +
        '; excluded status n=' + _fmt(sum(r['vehicles_excluded_speeding_status'] for r in detail)) +
        '<br>Disjoint scope exclusions: type=' + _fmt(first['vehicles_excluded_unknown_crash_type']) +
        ', area=' + _fmt(first['vehicles_excluded_area']) + ', hour=' + _fmt(first['vehicles_excluded_hour']) +
        '. * / hatching: n&lt;30. Rollups use their own counts; never add subtotal rows to detail rows.')
    return _finish(fig, 'M07', ctx)


BUILDERS = {'M01': _m01, 'M02': _m02, 'M03': _m03, 'M04': _m04,
            'M05': _m05, 'M06': _m06, 'M07': _m07}


def build_figure(query_id: str, columns: Sequence[str], rows: Sequence[Sequence[Any]],
                 ctx: Mapping[str, Any] | None = None) -> go.Figure | None:
    """Build only the explicitly chosen figure; return None for an empty result.

    columns/rows must be the complete result of that query (not a preview LIMIT),
    especially for M02's composition denominator. ctx may supply scope_label.
    No query or database connection is created by this function.
    """
    key = query_id.strip().upper()
    if key not in BUILDERS:
        raise KeyError('Unknown Matt chart id: ' + query_id)
    if not rows:
        return None
    return BUILDERS[key](columns, rows, ctx)
