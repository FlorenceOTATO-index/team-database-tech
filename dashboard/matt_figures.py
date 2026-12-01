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
    'M04': {'title': 'Rollover by body type in non-speeding crashes', 'level': 'advanced',
            'chart': 'grouped horizontal rollover-share bars', 'units': '% of rollover-applicable vehicles', 'optional': True},
    'M05': {'title': 'Speeding and rollover on the same vehicle', 'level': 'advanced',
            'chart': 'joint-status heatmaps', 'units': '% of vehicles with both statuses valid', 'optional': True},
    'M06': {'title': 'Within-state speeding gaps by crash type', 'level': 'advanced',
            'chart': 'state gap dot plot with low-sample open markers', 'units': 'one-vehicle minus multiple-vehicle speeding share (pp)', 'optional': True},
    'M07': {'title': 'Speeding by area, crash type and hour band', 'level': 'advanced',
            'chart': 'detail heatmap; rollup totals used for reconciliation', 'units': '% of known-speeding-status vehicles', 'optional': True},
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
    records = _records(columns, rows, ('crash_type', 'crash_hour', 'known_vehicles',
        'speeding_vehicles', 'speeding_percentile'))
    fig = go.Figure()
    for group in _group_names(records):
        found = {r['crash_hour']: r for r in records if r['crash_type'] == group}
        observed = [found.get(hour) for hour in range(24)]
        fig.add_trace(go.Scatter(x=list(range(24)),
            y=[_pct(r['speeding_vehicles'], r['known_vehicles']) if r else None for r in observed],
            name=group, mode='lines+markers', connectgaps=False,
            line=dict(color=GROUP_COLORS.get(group, AQUA), width=2),
            marker=dict(size=7, symbol=['circle-open' if r and r['known_vehicles'] < 30 else 'circle'
                                        for r in observed]),
            customdata=[[r['speeding_vehicles'], r['known_vehicles'], r['speeding_percentile']]
                        if r else [None] * 3 for r in observed],
            hovertemplate='<b>' + escape(group) + ' · %{x}:00</b><br>%{y:.2f}% speeding'
                '<br>%{customdata[0]:,} / %{customdata[1]:,} known-status vehicles'
                '<br>Hourly-group percentile: %{customdata[2]:.1f}<extra></extra>'))
    _style(fig, 'M03')
    fig.update_xaxes(**_axis('Crash hour'), tickvals=[0, 4, 8, 12, 16, 20, 23],
                     ticktext=['00:00', '04:00', '08:00', '12:00', '16:00', '20:00', '23:00'])
    fig.update_yaxes(**_axis('Speeding among known-status vehicles (%)'), ticksuffix='%', rangemode='tozero')
    _note(fig, 'Known-status vehicle n=' + _fmt(sum(r['known_vehicles'] for r in records)) +
        '<br>Valid hours and known crash types only. Open markers: n&lt;30. Missing hours stay gaps.'
        '<br>PERCENT_RANK compares observed hourly groups within each crash type; it does not rank vehicles.')
    return _finish(fig, 'M03', ctx)


def _m04(columns, rows, ctx):
    records = _records(columns, rows, ('crash_type', 'body_type_code', 'body_type', 'vehicles', 'rolled_over'))
    codes = sorted({r['body_type_code'] for r in records})
    labels = {r['body_type_code']: str(r['body_type_code']) + ' · ' + str(r['body_type']) for r in records}
    fig = go.Figure()
    for group in _group_names(records):
        source = [r for r in records if r['crash_type'] == group]
        fig.add_trace(go.Bar(y=[_label(labels[r['body_type_code']]) for r in source],
            x=[_pct(r['rolled_over'], r['vehicles']) for r in source], orientation='h', name=group,
            marker=dict(color=GROUP_COLORS.get(group, AQUA)),
            customdata=[[r['rolled_over'], r['vehicles'], escape(labels[r['body_type_code']], quote=False)] for r in source],
            hovertemplate='<b>' + escape(group) + ' · %{customdata[2]}</b><br>%{x:.2f}% rollover'
                '<br>%{customdata[0]:,} / %{customdata[1]:,} applicable vehicles<extra></extra>'))
    _style(fig, 'M04', height=max(540, len(codes) * 44 + 250), barmode='group',
        margin=dict(l=310, r=40, t=102, b=142))
    fig.update_xaxes(**_axis('Rollover among applicable vehicles (%)'), ticksuffix='%', rangemode='tozero')
    fig.update_yaxes(**_axis('Body type'), type='category', autorange='reversed', categoryorder='array',
                     categoryarray=[_label(labels[code]) for code in codes], showgrid=False)
    _note(fig, 'Returned applicable vehicle n=' + _fmt(sum(r['vehicles'] for r in records)) +
        '<br>Every in-transport vehicle in each included crash has SPEEDREL=0; unknown statuses reject the crash.'
        '<br>Known crash types; BODY_TYP NULL/98/99 excluded; ROLLOVER 0/3 only. Each displayed group has n≥30.')
    return _finish(fig, 'M04', ctx)


def _m05(columns, rows, ctx):
    records = _records(columns, rows, ('crash_type', 'speeding_flag', 'rollover_flag', 'vehicles'))
    groups = _group_names(records)
    fig = make_subplots(rows=1, cols=len(groups), horizontal_spacing=0.18, subplot_titles=groups)
    for col, group in enumerate(groups, 1):
        found = {(r['speeding_flag'], r['rollover_flag']): r['vehicles']
                 for r in records if r['crash_type'] == group}
        total = sum(found.values())
        counts = [[found.get((speed, roll), 0) for roll in (0, 1)] for speed in (0, 1)]
        z = [[_pct(n, total) for n in row] for row in counts]
        text = [[f'{n:,}<br>{value:.2f}%' if value is not None else 'No observations'
                 for n, value in zip(row, shares)] for row, shares in zip(counts, z)]
        fig.add_trace(go.Heatmap(x=['No rollover', 'Rollover'], y=['No speeding', 'Speeding'], z=z,
            coloraxis='coloraxis', text=text, texttemplate='%{text}', textfont=dict(color=INK, size=13),
            customdata=[[[n, total] for n in row] for row in counts], xgap=3, ygap=3,
            hovertemplate='<b>' + escape(group) + '</b><br>%{y} · %{x}'
                '<br>%{customdata[0]:,} / %{customdata[1]:,} both-valid vehicles (%{z:.2f}%)<extra></extra>'), row=1, col=col)
    _style(fig, 'M05', showlegend=False, margin=dict(l=98, r=100, t=102, b=142),
        coloraxis=dict(colorscale=AMBER_SCALE, cmin=0, cmax=100,
            colorbar=dict(title=dict(text='% of<br>both-valid'), ticksuffix='%', thickness=10)))
    fig.update_xaxes(**_axis('Rollover status'), type='category', showgrid=False)
    fig.update_yaxes(**_axis('Speeding status'), type='category', showgrid=False)
    _note(fig, 'Both-valid vehicle n=' + _fmt(sum(r['vehicles'] for r in records)) +
        '<br>Same vehicle, matched by ST_CASE + VEH_NO. Known crash type, SPEEDREL 0/2/3/4/5 and ROLLOVER 0/3 only.'
        '<br>Four cells sum to 100% within each crash type. Unobserved combinations are zero; absent crash types are omitted.')
    return _finish(fig, 'M05', ctx)


def _m06(columns, rows, ctx):
    records = _records(columns, rows, ('state_code', 'state', 'one_known_status', 'one_speeding',
        'multi_known_status', 'multi_speeding'))
    def gap(row):
        one = _pct(row['one_speeding'], row['one_known_status'])
        multi = _pct(row['multi_speeding'], row['multi_known_status'])
        return None if one is None or multi is None else one - multi
    ordered = sorted(records, key=lambda r: (gap(r) is None, -(gap(r) or 0), str(r['state_code'])))
    labels = [escape(str(r['state_code']) + ' · ' + str(r['state'])) +
              (' · unavailable' if gap(r) is None else '') for r in ordered]
    fig = go.Figure(go.Scatter(x=[gap(r) for r in ordered], y=labels, mode='markers',
        marker=dict(color=BLUE, size=9, symbol=['circle-open' if min(r['one_known_status'], r['multi_known_status']) < 100
                                             else 'circle' for r in ordered]),
        customdata=[[_pct(r['one_speeding'], r['one_known_status']), r['one_speeding'], r['one_known_status'],
                     _pct(r['multi_speeding'], r['multi_known_status']), r['multi_speeding'], r['multi_known_status']]
                    for r in ordered],
        hovertemplate='<b>%{y}</b><br>One − multiple: %{x:.2f} pp'
            '<br>One: %{customdata[0]:.2f}% (%{customdata[1]:,}/%{customdata[2]:,})'
            '<br>Multiple: %{customdata[3]:.2f}% (%{customdata[4]:,}/%{customdata[5]:,})<extra></extra>'))
    _style(fig, 'M06', height=max(540, len(ordered) * 23 + 250), showlegend=False,
        margin=dict(l=190, r=35, t=102, b=142))
    fig.update_xaxes(**_axis('One-vehicle minus multiple-vehicle speeding share (pp)'), zeroline=True)
    fig.update_yaxes(**_axis('State'), autorange='reversed', type='category', categoryorder='array',
        categoryarray=labels, tickmode='array', tickvals=labels, ticktext=labels, showgrid=False)
    _note(fig, 'Known-status vehicle n=' + _fmt(sum(r['one_known_status'] + r['multi_known_status'] for r in records)) +
        '<br>Open markers: either type has n&lt;100. Known SPEEDREL and crash types only.'
        '<br>Separate denominators for the two types; an absent type makes the gap unavailable, not zero.')
    return _finish(fig, 'M06', ctx)


def _m07(columns, rows, ctx):
    records = _records(columns, rows, ('area_code', 'crash_type', 'hour_band', 'grouping_area',
        'grouping_crash_type', 'grouping_hour_band', 'known_vehicles', 'speeding_vehicles'))
    detail = [r for r in records if (r['grouping_area'], r['grouping_crash_type'], r['grouping_hour_band']) == (0, 0, 0)]
    if not detail:
        return None
    grand = [r for r in records if (r['grouping_area'], r['grouping_crash_type'], r['grouping_hour_band']) == (1, 1, 1)]
    if len(grand) != 1 or any(sum(r[field] for r in detail) != grand[0][field]
                              for field in ('known_vehicles', 'speeding_vehicles')):
        raise ValueError('M07 needs complete detail rows and one matching grand total')
    bands = ['00-05', '06-11', '12-17', '18-23']
    pairs = sorted({(r['area_code'], r['crash_type']) for r in detail})
    lookup = {(r['area_code'], r['crash_type'], r['hour_band']): r for r in detail}
    z, text, data = [], [], []
    for area, group in pairs:
        found = [lookup.get((area, group, band)) for band in range(4)]
        shares = [_pct(r['speeding_vehicles'], r['known_vehicles']) if r else None for r in found]
        z.append(shares)
        text.append([f"{value:.1f}%{' *' if r['known_vehicles'] < 30 else ''}<br>n={_fmt(r['known_vehicles'])}"
                     if value is not None else 'No observations' for r, value in zip(found, shares)])
        data.append([[r['speeding_vehicles'], r['known_vehicles']] if r else [None, None] for r in found])
    fig = go.Figure(go.Heatmap(x=bands, y=[{1: 'Rural', 2: 'Urban'}[area] + ' / ' + group for area, group in pairs],
        z=z, text=text, texttemplate='%{text}', textfont=dict(color=INK, size=12), customdata=data,
        coloraxis='coloraxis', xgap=3, ygap=3,
        hovertemplate='<b>%{y} · %{x}</b><br>%{z:.2f}% speeding'
            '<br>%{customdata[0]:,} / %{customdata[1]:,} known-status vehicles<extra></extra>'))
    _style(fig, 'M07', height=550, showlegend=False, margin=dict(l=215, r=100, t=102, b=142),
        coloraxis=dict(colorscale=AMBER_SCALE, cmin=0, cmax=100,
            colorbar=dict(title=dict(text='Speeding %'), ticksuffix='%', thickness=10)))
    fig.update_xaxes(**_axis('Crash hour band'), type='category', showgrid=False)
    fig.update_yaxes(**_axis('Area / crash type'), type='category', autorange='reversed', showgrid=False)
    _note(fig, 'Detail known-status vehicle n=' + _fmt(grand[0]['known_vehicles']) +
        '<br>Rural/urban, valid-hour, known-type and known-speeding vehicles only. * marks n&lt;30.'
        '<br>Only detail cells are plotted. ROLLUP totals use summed counts; never add them to detail or average percentages.')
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
