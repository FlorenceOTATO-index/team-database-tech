"""Plotly figures for every dashboard chart.

Each function takes the rows that chart's SQL returned (see charts.py) plus the
current filters, and builds a plotly.graph_objects Figure. app.py sends the
figure to the browser as JSON, where plotly.js draws it.

Colors: blue / orange / aqua are the categorical colors (checked for color-blind
separation on the dark card background); the amber scale is a one-hue ramp for
magnitude (dark = fewer, bright = more).
"""

import json
import math
from pathlib import Path

import plotly.graph_objects as go

BLUE, ORANGE, AQUA, GRAY = "#3987e5", "#d95926", "#199e70", "#3a4150"
AMBER = "#e9a23b"
# Crash-map highlight layers: one color each, all checked against the amber crash dots
# (only one layer shows at a time, and its tab label names it).
LAYER_COLORS = {"drinking": "#5aa2ff", "dark": "#2dd4bf", "nonmotorist": "#e879b9"}
INK, INK2, MUTED, GRID, AXIS = "#eef0f3", "#b4bac6", "#8a93a5", "#262c38", "#3a4150"
RAMP = ["#2a2118", "#4a3415", "#7a5114", "#a96d17", "#d98e24", "#f5b84f"]
AMBER_SCALE = [[i / (len(RAMP) - 1), c] for i, c in enumerate(RAMP)]
MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
DAYS = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]
FIPS = {1: "AL", 2: "AK", 4: "AZ", 5: "AR", 6: "CA", 8: "CO", 9: "CT", 10: "DE", 11: "DC", 12: "FL",
        13: "GA", 15: "HI", 16: "ID", 17: "IL", 18: "IN", 19: "IA", 20: "KS", 21: "KY", 22: "LA",
        23: "ME", 24: "MD", 25: "MA", 26: "MI", 27: "MN", 28: "MS", 29: "MO", 30: "MT", 31: "NE",
        32: "NV", 33: "NH", 34: "NJ", 35: "NM", 36: "NY", 37: "NC", 38: "ND", 39: "OH", 40: "OK",
        41: "OR", 42: "PA", 44: "RI", 45: "SC", 46: "SD", 47: "TN", 48: "TX", 49: "UT", 50: "VT",
        51: "VA", 53: "WA", 54: "WV", 55: "WI", 56: "WY"}


def pct(a, b):
    return 100 * a / b if b else 0.0


def layout(height, **overrides):
    """Shared dark layout; `overrides` are merged one level deep (e.g. xaxis=dict(...))."""
    base = dict(
        height=height,
        margin=dict(l=8, r=12, t=8, b=8),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, system-ui, sans-serif", size=12, color=INK2),
        hoverlabel=dict(bgcolor="#20283a", bordercolor="rgba(255,255,255,0.15)",
                        font=dict(family="Inter, sans-serif", size=12.5, color=INK)),
        showlegend=False,
        legend=dict(orientation="h", x=0, xanchor="left", y=-0.12, yanchor="top",
                    font=dict(color=INK2, size=12.5), bgcolor="rgba(0,0,0,0)"),
        xaxis=dict(gridcolor=GRID, zerolinecolor=AXIS, linecolor=AXIS, tickfont=dict(color=MUTED), fixedrange=True),
        yaxis=dict(gridcolor=GRID, zerolinecolor=AXIS, linecolor=AXIS, tickfont=dict(color=MUTED), fixedrange=True),
        bargap=0.3,
        dragmode=False,
    )
    for key, val in overrides.items():
        if isinstance(val, dict) and isinstance(base.get(key), dict):
            base[key] = {**base[key], **val}
        else:
            base[key] = val
    return go.Layout(**base)


def hidden_axis(**extra):
    return dict(visible=False, showgrid=False, zeroline=False, fixedrange=True, **extra)


# ---------------------------------------------------------------- overview
def albers(lat0, lon0, p1, p2):
    """Albers equal-area conic projection (the standard U.S. map projection)."""
    r = math.pi / 180
    n = (math.sin(p1 * r) + math.sin(p2 * r)) / 2
    c = math.cos(p1 * r) ** 2 + 2 * n * math.sin(p1 * r)
    rho0 = math.sqrt(c - 2 * n * math.sin(lat0 * r)) / n

    def project(lat, lon):
        rho = math.sqrt(c - 2 * n * math.sin(lat * r)) / n
        th = n * (lon - lon0) * r
        return rho * math.sin(th), rho0 - rho * math.cos(th)
    return project


def edge_bounds(proj, lat1, lat2, lon1, lon2):
    pts = [proj(lat, lon) for lon in range(int(lon1), int(lon2) + 1) for lat in (lat1, lat2)]
    pts += [proj(lat, lon) for lat in range(int(lat1), int(lat2) + 1) for lon in (lon1, lon2)]
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return min(xs), min(ys), max(xs), max(ys)


# ---- U.S. state boundaries (static/geo/states-10m.json: Census Bureau shapes, TopoJSON from us-atlas)
GEO_FILE = Path(__file__).resolve().parent / "static" / "geo" / "states-10m.json"
_GEO = {}


def geo():
    """Decode the TopoJSON once: `arcs` are shared border lines, `states` maps FIPS -> polygons.
    Every point is (lat, lon)."""
    if not _GEO:
        topo = json.loads(GEO_FILE.read_text())
        (sx, sy), (tx, ty) = topo["transform"]["scale"], topo["transform"]["translate"]
        arcs = []
        for arc in topo["arcs"]:                     # points are delta-encoded integers
            x = y = 0
            pts = []
            for dx, dy in arc:
                x += dx
                y += dy
                pts.append((y * sy + ty, x * sx + tx))
            arcs.append(pts)

        def ring(indexes):
            out = []
            for i in indexes:                        # a negative index means "that arc, reversed"
                a = arcs[i] if i >= 0 else arcs[~i][::-1]
                out.extend(a if not out else a[1:])
            return out
        states = {}
        for g in topo["objects"]["states"]["geometries"]:
            polys = g["arcs"] if g["type"] == "MultiPolygon" else [g["arcs"]]
            states[int(g["id"])] = [[ring(r) for r in poly] for poly in polys]
        _GEO.update(arcs=arcs, states=states)
    return _GEO


W_MAP, H_MAP = 1000.0, 600.0


def _fit(proj, box, bounds):
    x0, y0, x1, y1 = box
    s = min((x1 - x0) / (bounds[2] - bounds[0]), (y1 - y0) / (bounds[3] - bounds[1]))
    ox = x0 + ((x1 - x0) - s * (bounds[2] - bounds[0])) / 2
    oy = y0 + ((y1 - y0) - s * (bounds[3] - bounds[1])) / 2

    def to_xy(lat, lon):
        px, py = proj(lat, lon)
        return ox + (px - bounds[0]) * s, oy + (py - bounds[1]) * s
    return to_xy


def national_projector():
    """Lower 48 in Albers, with Alaska and Hawaii as insets in the bottom-left corner
    (the layout most U.S. maps use). Returns (project, inset_frames)."""
    l48, ak, hi = albers(37.5, -96, 29.5, 45.5), albers(58, -154, 55, 65), albers(20.5, -157, 8, 18)
    boxes = {"l48": (10, 10, W_MAP - 10, H_MAP - 10),
             "ak": (20, H_MAP * 0.02, W_MAP * 0.20, H_MAP * 0.30),
             "hi": (W_MAP * 0.215, H_MAP * 0.02, W_MAP * 0.33, H_MAP * 0.18)}
    fits = {"l48": _fit(l48, boxes["l48"], edge_bounds(l48, 24.5, 49.4, -124.8, -66.9)),
            "ak": _fit(ak, boxes["ak"], edge_bounds(ak, 51.2, 71.5, -188, -130)),
            "hi": _fit(hi, boxes["hi"], edge_bounds(hi, 18.9, 22.3, -160.3, -154.8))}

    def project(lat, lon):
        if lon > 0:                                  # Aleutian islands past the date line
            lon -= 360
        if lat > 50.5 and lon < -129:
            return fits["ak"](lat, lon)
        if lat < 23 and lon < -150:
            return fits["hi"](lat, lon)
        if 24 <= lat <= 50 and -125.5 <= lon <= -66:
            return fits["l48"](lat, lon)
        return None                                  # territories and stray points
    frames = [(boxes["ak"], "Alaska"), (boxes["hi"], "Hawaii")]
    return project, frames


def state_projector(code):
    """Zoomed projection that fits one state's outline to the canvas."""
    pts = [(lat, lon - 360 if lon > 0 else lon) for poly in geo()["states"].get(code, []) for lat, lon in poly[0]]
    lat0 = sum(p[0] for p in pts) / len(pts)
    lon0 = sum(p[1] for p in pts) / len(pts)
    proj = albers(lat0, lon0, lat0 - 4, lat0 + 4)
    xy = [proj(*p) for p in pts]
    bx, by = [p[0] for p in xy], [p[1] for p in xy]
    pad_x, pad_y = (max(bx) - min(bx)) * 0.05, (max(by) - min(by)) * 0.05
    fit = _fit(proj, (20, 20, W_MAP - 20, H_MAP - 20), (min(bx) - pad_x, min(by) - pad_y, max(bx) + pad_x, max(by) + pad_y))
    lat_lo, lat_hi = min(p[0] for p in pts) - 6, max(p[0] for p in pts) + 6
    lon_lo, lon_hi = min(p[1] for p in pts) - 8, max(p[1] for p in pts) + 8

    def project(lat, lon):
        if lon > 0:
            lon -= 360
        return fit(lat, lon) if lat_lo <= lat <= lat_hi and lon_lo <= lon <= lon_hi else None
    return project


def projected_lines(lines, project):
    """Project a list of (lat, lon) polylines into one x/y list with None between pieces
    (Plotly draws each None-separated piece as its own line)."""
    xs, ys = [], []
    for line in lines:
        piece = False
        for lat, lon in line:
            p = project(lat, lon)
            if p is None:
                if piece:
                    xs.append(None); ys.append(None); piece = False
                continue
            xs.append(round(p[0], 1)); ys.append(round(p[1], 1)); piece = True
        if piece:
            xs.append(None); ys.append(None)
    return xs, ys


def map_axes():
    return dict(xaxis=hidden_axis(range=[0, W_MAP], constrain="domain"),
                yaxis=hidden_axis(range=[0, H_MAP], scaleanchor="x", scaleratio=1, constrain="domain"))


def fig_map(cols, rows, ctx):
    if ctx["state"] and ctx["state"] in geo()["states"]:
        project, frames = state_projector(ctx["state"]), []
    else:
        project, frames = national_projector()
    xs, ys, flags = [], [], []
    for r in rows:
        p = project(r[0], r[1])
        if p:
            xs.append(round(p[0], 1)); ys.append(round(p[1], 1)); flags.append(r[2:5])
    ox, oy = projected_lines(geo()["arcs"], project)
    shapes = [dict(type="rect", x0=b[0], x1=b[2], y0=b[1], y1=b[3], line=dict(color="rgba(255,255,255,0.10)", width=1))
              for b, _ in frames]
    notes = [dict(x=b[0] + 6, y=b[3] - 4, text=label, showarrow=False, xanchor="left", yanchor="top",
                  font=dict(color=MUTED, size=11)) for b, label in frames]
    sparse = len(xs) < 6000
    size = 4 if sparse else 2.4
    fig = go.Figure(layout=layout(560, plot_bgcolor="#07090d", shapes=shapes, annotations=notes, showlegend=True,
                                  legend=dict(y=-0.02, itemsizing="constant"), **map_axes()))
    # trace 0 = every crash. app.js recolors it: amber on the "All crashes" tab, dim gray
    # ("Other crashes") when a layer is picked, so the picked layer clearly stands out.
    fig.add_trace(go.Scattergl(x=xs, y=ys, mode="markers", name=f"All crashes · {len(xs):,}", hoverinfo="skip",
                               meta="base",
                               marker=dict(size=size, color=AMBER, opacity=0.75 if sparse else 0.45, line=dict(width=0))))
    fig.add_trace(go.Scattergl(x=ox, y=oy, mode="lines", name="State borders", hoverinfo="skip", meta="outline",
                               line=dict(color="rgba(225,232,245,0.38)", width=1)))
    if ctx["state"] and ctx["state"] in geo()["states"]:
        sx, sy = projected_lines([poly[0] for poly in geo()["states"][ctx["state"]]], project)
        fig.add_trace(go.Scattergl(x=sx, y=sy, mode="lines", name="Selected state", hoverinfo="skip", meta="outline",
                                   showlegend=False, line=dict(color="rgba(238,240,243,0.9)", width=2)))
    for k, (key, name) in enumerate([("drinking", "Drinking driver"), ("dark", "After dark"),
                                     ("nonmotorist", "Pedestrian or cyclist killed")]):
        idx = [i for i, f in enumerate(flags) if f[k]]
        fig.add_trace(go.Scattergl(x=[xs[i] for i in idx], y=[ys[i] for i in idx], mode="markers",
                                   name=f"{name} · {len(idx):,}",
                                   hoverinfo="skip", visible=(key == ctx.get("highlight", "all")),
                                   meta=key, marker=dict(size=size, color=LAYER_COLORS[key], opacity=0.95 if sparse else 0.75,
                                                         line=dict(width=0))))
    return fig


HOURS = ["12 am"] + [f"{h} am" for h in range(1, 12)] + ["12 pm"] + [f"{h} pm" for h in range(1, 12)]


def fig_pedindex(cols, rows, ctx):
    """Pedestrian deaths by weekday (rows) and hour (columns), from Ryan's q31."""
    z = [[0] * 24 for _ in range(7)]
    for dw, hour, n in rows:
        z[dw - 1][hour] = n
    text = [[f"<b>{DAYS[d]}, {HOURS[h]}–{HOURS[(h + 1) % 24]}</b><br>{z[d][h]:,} pedestrian death{'s' if z[d][h] != 1 else ''}"
             for h in range(24)] for d in range(7)]
    peak = max(((d, h) for d in range(7) for h in range(24)), key=lambda c: z[c[0]][c[1]])
    fig = go.Figure(layout=layout(
        300, margin=dict(l=84, r=8, t=8, b=36),
        xaxis=dict(tickvals=list(range(0, 24, 3)), ticktext=[HOURS[h] for h in range(0, 24, 3)], showgrid=False,
                   zeroline=False, showline=False, range=[-0.6, 23.6]),
        yaxis=dict(tickvals=list(range(7)), ticktext=DAYS, autorange="reversed", showgrid=False, zeroline=False,
                   showline=False, tickfont=dict(color=INK2))))
    fig.add_trace(go.Heatmap(
        z=z, text=text, hovertemplate="%{text}<extra></extra>", colorscale=AMBER_SCALE, zmin=0,
        xgap=3, ygap=3,
        colorbar=dict(orientation="h", thickness=10, len=0.25, x=1, xanchor="right", y=-0.1, yanchor="top",
                      title=dict(text="deaths", side="right", font=dict(size=11, color=MUTED)),
                      tickfont=dict(size=10, color=MUTED), outlinewidth=0)))
    if z[peak[0]][peak[1]]:
        fig.add_trace(go.Scatter(x=[peak[1]], y=[peak[0]], mode="markers", text=[text[peak[0]][peak[1]]],
                                 hovertemplate="%{text}<extra></extra>",
                                 marker=dict(symbol="square-open", size=22, color=INK, line=dict(width=2))))
    return fig


def fig_monthly(cols, rows, ctx):
    deaths = {m: d for m, _c, d in rows}
    crashes = {m: c for m, c, _d in rows}
    months = [m for m in range(1, 13) if m in deaths]
    top, low = max(deaths.values()), min(deaths.values())
    fig = go.Figure(layout=layout(
        280, margin=dict(l=56, r=8, t=24, b=8),
        yaxis=dict(title=dict(text="Deaths", font=dict(color=MUTED)), tickformat=",", rangemode="tozero")))
    fig.add_trace(go.Bar(
        x=[MON[m - 1] for m in months], y=[deaths[m] for m in months],
        marker=dict(color=[AMBER if deaths[m] == top else BLUE for m in months], cornerradius=4),
        text=[f"{deaths[m]:,}" if deaths[m] in (top, low) and len(months) > 1 else "" for m in months],
        textposition="outside", textfont=dict(color=INK),
        customdata=[crashes[m] for m in months],
        hovertemplate="<b>%{x}</b><br>%{y:,} deaths<br>%{customdata:,} crashes<extra></extra>"))
    return fig


def fig_vehstates(cols, rows, ctx):
    sel = ctx["state"]
    fig = go.Figure(layout=layout(
        430, margin=dict(l=8, r=40, t=4, b=8), yaxis=dict(autorange="reversed", showgrid=False),
        xaxis=dict(tickformat=",", range=[0, max(r[2] for r in rows) * 1.15],
                   title=dict(text="Vehicles in fatal crashes", font=dict(color=MUTED)))))
    fig.add_trace(go.Bar(
        y=[r[1] for r in rows], x=[r[2] for r in rows], orientation="h", customdata=[r[0] for r in rows],
        marker=dict(color=[ORANGE if r[0] == sel else BLUE for r in rows], cornerradius=4),
        text=[f"{r[2]:,}" for r in rows], textposition="outside", textfont=dict(color=INK2), cliponaxis=False,
        hovertemplate="<b>%{y}</b><br>%{x:,} vehicles<br><i>Click to filter</i><extra></extra>"))
    return fig


# ---------------------------------------------------------------- risk


def fig_crashhours(cols, rows, ctx):
    """Tzu Yang's q05: fatal crashes in each hour of the day, the busiest hour in amber."""
    counts = {r[0]: r for r in rows}
    hours = list(range(24))
    top = max(r[2] for r in rows)
    fig = go.Figure(layout=layout(
        300, margin=dict(l=60, r=8, t=24, b=36),
        xaxis=dict(tickvals=list(range(0, 24, 3)), ticktext=[HOURS[h] for h in range(0, 24, 3)],
                   range=[-0.6, 23.6], showgrid=False),
        yaxis=dict(title=dict(text="Fatal crashes", font=dict(color=MUTED)), tickformat=",", rangemode="tozero")))
    fig.add_trace(go.Bar(
        x=hours, y=[counts[h][2] if h in counts else 0 for h in hours],
        marker=dict(color=[AMBER if h in counts and counts[h][2] == top else BLUE for h in hours], cornerradius=3),
        text=[f"<b>{HOURS[h]}–{HOURS[(h + 1) % 24]}</b><br>{counts[h][2]:,} fatal crashes<br>"
              f"{float(counts[h][3]):.1f}% of crashes with a known hour" if h in counts else "" for h in hours],
        textposition="none", hovertemplate="%{text}<extra></extra>"))
    return fig


def fig_rollover(cols, rows, ctx):
    """Tzu Yang's q08: share of vehicles that rolled over, one bar per crash type."""
    top = max(float(r[3]) for r in rows)
    fig = go.Figure(layout=layout(
        max(180, 90 + 56 * len(rows)), margin=dict(l=8, r=48, t=8, b=36),
        yaxis=dict(autorange="reversed", showgrid=False, tickfont=dict(color=INK2)),
        xaxis=dict(ticksuffix="%", range=[0, top * 1.3], title=dict(text="Vehicles that rolled over",
                                                                    font=dict(color=MUTED)))))
    fig.add_trace(go.Bar(
        y=[r[0] for r in rows], x=[float(r[3]) for r in rows], orientation="h",
        marker=dict(color=[AMBER if float(r[3]) == top else BLUE for r in rows], cornerradius=4),
        text=[f"{float(r[3]):.1f}%" for r in rows], textposition="outside", textfont=dict(color=INK),
        cliponaxis=False, customdata=[[r[2], r[1]] for r in rows],
        hovertemplate="<b>%{y}</b><br>%{customdata[0]:,} of %{customdata[1]:,} vehicles rolled over<extra></extra>"))
    return fig


def _seat_name(label):
    """'Front Seat, Left Side' -> 'Front left'; long FARS labels shortened for the axis."""
    if label == "Reported as Unknown":
        return "Unknown seat"
    if label.startswith("Other Passenger"):
        return "Cargo area"
    row, _, side = label.partition(",")
    return f"{row.replace(' Seat', '').strip()} {side.replace(' Side', '').strip().lower()}".strip()


def fig_seats(cols, rows, ctx):
    """Saida's seat ranking: % of occupants who died, rank 1 at the top. 'Reported as Unknown'
    is missing data, not a seat, so it is drawn gray (her caveat)."""
    people = sum(r[1] for r in rows)
    overall = pct(sum(r[2] for r in rows), people)
    top = max(float(r[3]) for r in rows)
    fig = go.Figure(layout=layout(
        max(220, 64 + 40 * len(rows)), margin=dict(l=8, r=56, t=24, b=8),
        yaxis=dict(autorange="reversed", showgrid=False),
        xaxis=dict(ticksuffix="%", range=[0, top * 1.22],
                   title=dict(text="Occupants who died", font=dict(color=MUTED))),
        shapes=[dict(type="line", x0=overall, x1=overall, y0=0, y1=1, yref="paper",
                     line=dict(color=MUTED, dash="dot", width=1.5))],
        annotations=[dict(x=overall, y=1, yref="paper", yanchor="bottom", showarrow=False,
                          text=f"all these seats {overall:.1f}%", font=dict(color=MUTED, size=11))]))
    fig.add_trace(go.Bar(
        y=[f"#{r[4]} {_seat_name(r[0])}" for r in rows], x=[float(r[3]) for r in rows], orientation="h",
        marker=dict(color=[GRAY if r[0] == "Reported as Unknown" else BLUE for r in rows], cornerradius=4),
        text=[f"{float(r[3]):.1f}%" for r in rows], textposition="outside", textfont=dict(color=INK2),
        cliponaxis=False, customdata=[[r[0], r[2], r[1]] for r in rows],
        hovertemplate="<b>%{customdata[0]}</b><br>%{x:.1f}% died<br>%{customdata[1]:,} of %{customdata[2]:,} "
                      "occupants<extra></extra>"))
    return fig


def fig_weather(cols, rows, ctx):
    overall = rows[0][4] if rows else 1
    fig = go.Figure(layout=layout(
        340, margin=dict(l=8, r=16, t=24, b=8), yaxis=dict(autorange="reversed", showgrid=False),
        xaxis=dict(title=dict(text="Deaths per crash", font=dict(color=MUTED)), tickformat=".2f"),
        shapes=[dict(type="line", x0=overall, x1=overall, y0=0, y1=1, yref="paper", line=dict(color=MUTED, dash="dot"))],
        annotations=[dict(x=overall, y=1, yref="paper", yanchor="bottom", showarrow=False,
                          text=f"average {overall:.3f}", font=dict(color=MUTED, size=11))]))
    fig.add_trace(go.Scatter(
        y=[r[0] for r in rows], x=[r[3] for r in rows], mode="markers",
        marker=dict(size=13, color=[ORANGE if r[3] > overall else MUTED for r in rows], line=dict(color="#121720", width=2)),
        customdata=[[r[1], r[2]] for r in rows],
        hovertemplate="<b>%{y}</b><br>%{x:.3f} deaths per crash<br>%{customdata[0]:,} crashes · "
                      "%{customdata[1]:,} deaths<extra></extra>"))
    return fig


BUILDERS = {
    "map": fig_map, "pedindex": fig_pedindex, "monthly": fig_monthly, "vehstates": fig_vehstates,
    "crashhours": fig_crashhours, "rollover": fig_rollover, "seats": fig_seats, "weather": fig_weather,
}


def build(cid, cols, rows, ctx):
    """Return the chart's Figure, or None for charts with no rows or no figure (the KPI tiles)."""
    builder = BUILDERS.get(cid)
    if builder is None or not rows:
        return None
    return builder(cols, rows, ctx)
