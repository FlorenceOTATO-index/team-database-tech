"""The two Plotly charts on each query tab (see query_pages.py).

Each builder takes the tab's result dict from app.py:
  columns, rows   the query result
  bench           EXPLAIN ANALYZE timings (index tab only)
  cells           every day/hour cell of the ped_hour CTE (CTE tab only)
and returns a plotly Figure. The designs follow the charts each member made for
the slides: same chart type, highlight, hatching and labels, on the dashboard's
dark card. Hatching repeats every color difference, so color is never the only cue.
"""

import plotly.graph_objects as go
from plotly.subplots import make_subplots

from figures import AMBER, AXIS, BLUE, GRID, INK, INK2, MUTED, ORANGE, layout

DAYS = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]
RED = "#ff5a4f"          # rank-1 outline on the heatmap (as on the slide)


def hour_label(h):
    return "12 AM" if h == 0 else "12 PM" if h == 12 else f"{h % 12} {'AM' if h < 12 else 'PM'}"


def cols(res):
    return {name: i for i, name in enumerate(res["columns"])}


def clean_x(fig):
    """Category axes: no vertical gridlines and no zero line (values are read off the y grid)."""
    fig.update_xaxes(showgrid=False, zeroline=False)
    return fig


def hatch(color):
    """Bar marker with a white diagonal hatch, for the highlighted series."""
    return dict(color=color, pattern=dict(shape="/", fgcolor="rgba(255,255,255,.75)", size=9, solidity=0.25),
                line=dict(width=0))


def legend_below(**kw):
    return {**dict(orientation="h", x=0.5, xanchor="center", y=-0.2, yanchor="top"), **kw}


# ---------------------------------------------------------------- Q31 · Ryan · indexing
def fig_q31_index_work(res):
    """Rows of person MySQL reads, and total query time, with and without the index."""
    off, on = res["bench"]["runs"]
    labels = ["Without index<br>(table scan)", "With index<br>(covering lookup)"]
    fig = make_subplots(rows=1, cols=2, horizontal_spacing=0.16,
                        subplot_titles=("Rows read from person", "Total query time (ms)"))
    fig.update_layout(layout(330, margin=dict(l=8, r=8, t=36, b=8)))
    rows_read = [off["rows"] or 0, on["rows"] or 0]
    ms = [off["ms"], on["ms"]]
    for i, (vals, fmt) in enumerate(((rows_read, "{:,}"), (ms, "{:.1f} ms")), start=1):
        fig.add_trace(go.Bar(
            x=labels, y=vals, showlegend=False, cliponaxis=False,
            # gray = without the index; amber + hatch = with it
            marker=dict(color=["#5b6475", AMBER], line=dict(width=0),
                        pattern=dict(shape=["", "/"], fgcolor="rgba(255,255,255,.7)", size=9, solidity=0.25)),
            text=[fmt.format(v) for v in vals], textposition="outside", textfont=dict(color=INK, size=13),
            hovertemplate="%{x}<br>%{text}<extra></extra>"), row=1, col=i)
        fig.update_yaxes(rangemode="tozero", range=[0, max(vals) * 1.22], gridcolor=GRID, tickformat=",",
                         zerolinecolor=AXIS, linecolor=AXIS,
                         tickfont=dict(color=MUTED), fixedrange=True, row=1, col=i)
        fig.update_xaxes(tickfont=dict(color=INK2, size=12), fixedrange=True, row=1, col=i)
    for a in fig.layout.annotations:
        a.font = dict(color=INK2, size=13)
    return clean_x(fig)


def fig_q31_hourly(res):
    """Pedestrian deaths in each hour (all weekdays added), night hours highlighted."""
    c = cols(res)
    by_hour = [0] * 24
    for r in res["rows"]:
        by_hour[r[c["HOUR"]]] += r[c["pedestrian_deaths"]]
    night = [h >= 18 or h < 6 for h in range(24)]
    fig = go.Figure(layout=layout(
        330, margin=dict(l=56, r=8, t=12, b=8), showlegend=True, legend=legend_below(),
        bargap=0.18,
        xaxis=dict(tickvals=list(range(0, 24, 2)), ticktext=[hour_label(h) for h in range(0, 24, 2)],
                   title=dict(text="Hour of day (crash time)", font=dict(color=MUTED))),
        yaxis=dict(title=dict(text="Pedestrian deaths", font=dict(color=MUTED)), tickformat=",", rangemode="tozero")))
    for is_night, name, marker in ((False, "6 am – 6 pm", dict(color=BLUE, line=dict(width=0))),
                                   (True, "6 pm – 6 am", hatch(AMBER))):
        hs = [h for h in range(24) if night[h] == is_night]
        fig.add_trace(go.Bar(x=hs, y=[by_hour[h] for h in hs], name=name, marker=marker,
                             customdata=[hour_label(h) for h in hs],
                             hovertemplate="<b>%{customdata}</b><br>%{y:,} pedestrian deaths<extra></extra>"))
    return clean_x(fig)


# ---------------------------------------------------------------- M08 · Tzu Yang · subquery
STATUS = ["No speeding recorded", "Speeding recorded"]
STATUS_STYLE = {"No speeding recorded": dict(color=BLUE, line=dict(width=0)), "Speeding recorded": hatch(ORANGE)}


def _m08(res):
    c = cols(res)
    return c, {(r[c["area"]], r[c["speeding_status"]]): r for r in res["rows"]}


def fig_m08_severity(res):
    """Grouped bars: deaths per fatal crash, two bars (speeding status) per area."""
    c, g = _m08(res)
    areas = ["Rural", "Urban"]
    top = max(float(r[c["fatalities_per_crash"]]) for r in res["rows"])
    fig = go.Figure(layout=layout(
        340, margin=dict(l=60, r=8, t=12, b=8), showlegend=True, legend=legend_below(), barmode="group",
        bargap=0.3, bargroupgap=0.08,
        xaxis=dict(title=dict(text="Area", font=dict(color=MUTED)), tickfont=dict(color=INK2, size=13)),
        yaxis=dict(title=dict(text="Deaths per fatal crash", font=dict(color=MUTED)), range=[0, top * 1.15],
                   tickformat=".2f")))
    for s in STATUS:
        vals = [float(g[(a, s)][c["fatalities_per_crash"]]) for a in areas]
        fig.add_trace(go.Bar(
            x=areas, y=vals, name=s, marker=STATUS_STYLE[s],
            text=[f"{v:.4f}" for v in vals], textposition="outside", textfont=dict(color=INK, size=13),
            cliponaxis=False, customdata=[g[(a, s)][c["fatal_crashes"]] for a in areas],
            hovertemplate="<b>%{x} · " + s + "</b><br>%{y:.4f} deaths per crash<br>%{customdata:,} crashes<extra></extra>"))
    return clean_x(fig)


def fig_m08_counts(res):
    """Stacked bars: fatal crashes per area, stacked by speeding status, each segment labeled."""
    c, g = _m08(res)
    areas = ["Rural", "Urban"]
    totals = {a: sum(g[(a, s)][c["fatal_crashes"]] for s in STATUS) for a in areas}
    fig = go.Figure(layout=layout(
        340, margin=dict(l=64, r=8, t=12, b=8), showlegend=True, legend=legend_below(traceorder="normal"),
        barmode="stack", bargap=0.45,
        xaxis=dict(title=dict(text="Area", font=dict(color=MUTED)), tickfont=dict(color=INK2, size=13)),
        yaxis=dict(title=dict(text="Fatal crashes", font=dict(color=MUTED)), tickformat=",",
                   range=[0, max(totals.values()) * 1.12])))
    for s in STATUS:
        vals = [g[(a, s)][c["fatal_crashes"]] for a in areas]
        fig.add_trace(go.Bar(
            x=areas, y=vals, name=s, marker=STATUS_STYLE[s],
            text=[f"{v:,}" for v in vals], textposition="inside", insidetextanchor="middle",
            textfont=dict(color="#ffffff", size=13),
            customdata=[100 * v / totals[a] for v, a in zip(vals, areas)],
            hovertemplate="<b>%{x} · " + s + "</b><br>%{y:,} crashes (%{customdata:.1f}%)<extra></extra>"))
    for a in areas:
        fig.add_annotation(x=a, y=totals[a], text=f"<b>{totals[a]:,}</b> total", showarrow=False, yshift=12,
                           font=dict(color=INK, size=13))
    return clean_x(fig)


# ---------------------------------------------------------------- Q13 · Jue · CTE + window
def fig_q13_heatmap(res):
    """Every day x hour cell of the ped_hour CTE, each day's rank-1 hour outlined."""
    z = [[0] * 24 for _ in range(7)]
    for dw, h, n in res["cells"]:
        z[dw - 1][h] = n
    c = cols(res)
    fig = go.Figure(layout=layout(
        390, margin=dict(l=84, r=8, t=8, b=8), showlegend=True, legend=legend_below(y=-0.24),
        xaxis=dict(tickvals=list(range(24)), ticktext=[hour_label(h) for h in range(24)], tickangle=-45,
                   showgrid=False, zeroline=False, showline=False, range=[-0.5, 23.5],
                   title=dict(text="Hour of day (crash time)", font=dict(color=MUTED))),
        yaxis=dict(tickvals=list(range(7)), ticktext=DAYS, autorange="reversed", showgrid=False, zeroline=False,
                   showline=False, tickfont=dict(color=INK2))))
    fig.add_trace(go.Heatmap(
        z=z, colorscale="Viridis", zmin=0, xgap=2, ygap=2, texttemplate="%{z}",
        textfont=dict(size=11), customdata=[[hour_label(h) for h in range(24)] for _ in range(7)],
        y=list(range(7)), x=list(range(24)), showlegend=False,
        hovertemplate="<b>%{customdata}</b> on day %{y}<extra></extra>",
        text=[[f"{DAYS[d]}, {hour_label(h)}: {z[d][h]} pedestrian deaths" for h in range(24)] for d in range(7)],
        colorbar=dict(thickness=12, len=0.9, title=dict(text="Pedestrian deaths", side="right",
                                                         font=dict(size=11, color=MUTED)),
                      tickfont=dict(size=10, color=MUTED), outlinewidth=0)))
    fig.data[0].hovertemplate = "%{text}<extra></extra>"
    for r in res["rows"]:
        d, h = r[c["DAY_WEEK"]] - 1, r[c["HOUR"]]
        fig.add_shape(type="rect", x0=h - 0.5, x1=h + 0.5, y0=d - 0.5, y1=d + 0.5,
                      line=dict(color=RED, width=3), fillcolor="rgba(0,0,0,0)")
    # legend entry for the outline
    fig.add_trace(go.Scatter(x=[None], y=[None], mode="markers", name="Deadliest hour of the day (rank 1)",
                             marker=dict(symbol="square-open", size=14, color=RED, line=dict(width=3))))
    return clean_x(fig)


def fig_q13_deadliest(res):
    """The query's 7 rows: deaths in each day's rank-1 hour; weekend bars hatched."""
    c = cols(res)
    rows = sorted(res["rows"], key=lambda r: r[c["DAY_WEEK"]])
    top = max(r[c["deaths"]] for r in rows)
    fig = go.Figure(layout=layout(
        360, margin=dict(l=60, r=8, t=12, b=8), showlegend=True, legend=legend_below(), barmode="overlay",
        bargap=0.3,
        xaxis=dict(title=dict(text="Day of week", font=dict(color=MUTED)), tickfont=dict(color=INK2),
                   categoryorder="array", categoryarray=DAYS),
        yaxis=dict(title=dict(text="Pedestrian deaths in the deadliest hour", font=dict(color=MUTED)),
                   range=[0, top * 1.25])))
    for weekend, name, marker in ((False, "Weekday", dict(color=BLUE, line=dict(width=0))),
                                  (True, "Weekend", hatch(AMBER))):
        rs = [r for r in rows if (r[c["DAY_WEEK"]] in (1, 7)) == weekend]
        fig.add_trace(go.Bar(
            x=[DAYS[r[c["DAY_WEEK"]] - 1] for r in rs], y=[r[c["deaths"]] for r in rs], name=name, marker=marker,
            text=[f"{r[c['deaths']]} deaths<br>at {hour_label(r[c['HOUR']])}" for r in rs],
            textposition="outside", textfont=dict(color=INK, size=12), cliponaxis=False,
            hovertemplate="<b>%{x}</b><br>%{text}<extra></extra>"))
    return clean_x(fig)


# ---------------------------------------------------------------- Q12 · Saida · view
def _age_bars(res, value, highlight_label, ytitle, fmt, hover):
    c = cols(res)
    rows = res["rows"]
    pick = max(rows, key=lambda r: r[c[value]])
    fig = go.Figure(layout=layout(
        340, margin=dict(l=64, r=8, t=12, b=8), showlegend=True, legend=legend_below(), barmode="overlay",
        bargap=0.22,
        xaxis=dict(title=dict(text="Occupant age group (years)", font=dict(color=MUTED)),
                   tickfont=dict(color=INK2), categoryorder="array", categoryarray=[r[c["age_group"]] for r in rows]),
        yaxis=dict(title=dict(text=ytitle, font=dict(color=MUTED)), tickformat=",",
                   range=[0, float(pick[c[value]]) * 1.15])))
    for is_pick, name, marker in ((True, f"{highlight_label} ({pick[c['age_group']]})", hatch(ORANGE)),
                                  (False, "Other age groups", dict(color=BLUE, line=dict(width=0)))):
        rs = [r for r in rows if (r is pick) == is_pick]
        fig.add_trace(go.Bar(
            x=[r[c["age_group"]] for r in rs], y=[r[c[value]] for r in rs], name=name, marker=marker,
            text=[fmt(r[c[value]]) for r in rs], textposition="outside", cliponaxis=False,
            textfont=dict(color=INK, size=13),
            customdata=[[r[c["people"]], r[c["deaths"]], r[c["pct_died"]]] for r in rs],
            hovertemplate=hover))
    return clean_x(fig)


def fig_q12_people(res):
    return _age_bars(res, "people", "Largest group", "Occupants in fatal crashes (count)", lambda v: f"{v:,}",
                     "<b>Age %{x}</b><br>%{customdata[0]:,} occupants<br>%{customdata[1]:,} died<extra></extra>")


def fig_q12_rate(res):
    return _age_bars(res, "pct_died", "Highest death rate", "Occupants who died (%)", lambda v: f"{float(v):.1f}",
                     "<b>Age %{x}</b><br>%{customdata[2]}% died<br>%{customdata[1]:,} of %{customdata[0]:,}<extra></extra>")


BUILDERS = {
    "q31_index_work": fig_q31_index_work, "q31_hourly": fig_q31_hourly,
    "m08_severity": fig_m08_severity, "m08_counts": fig_m08_counts,
    "q13_heatmap": fig_q13_heatmap, "q13_deadliest": fig_q13_deadliest,
    "q12_people": fig_q12_people, "q12_rate": fig_q12_rate,
}
