"""Plotly figures for every dashboard chart.

Each function takes the rows that chart's SQL returned (see charts.py) plus the
current filters, and builds a plotly.graph_objects Figure. app.py sends the
figure to the browser as JSON, where plotly.js draws it.

Colors: blue / orange / aqua are the categorical colors (checked for color-blind
separation on the dark card background); the amber scale is a one-hue ramp for
magnitude (dark = fewer, bright = more).
"""

import datetime
import json
import math
from pathlib import Path

import plotly.graph_objects as go
from plotly.colors import sample_colorscale

BLUE, ORANGE, AQUA, GRAY = "#3987e5", "#d95926", "#199e70", "#3a4150"
AMBER, HILITE = "#e9a23b", "#8ec5ff"
# Crash-map highlight layers: one color each, all checked against the amber crash dots
# (only one layer shows at a time, and its tab label names it).
LAYER_COLORS = {"drinking": "#5aa2ff", "dark": "#2dd4bf", "nonmotorist": "#e879b9"}
INK, INK2, MUTED, GRID, AXIS = "#eef0f3", "#b4bac6", "#8a93a5", "#262c38", "#3a4150"
EMPTY = "#2a3140"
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


HOLIDAYS = {(1, 1): "New Year’s Day", (5, 27): "Memorial Day", (7, 4): "Independence Day", (9, 2): "Labor Day",
            (10, 31): "Halloween", (11, 28): "Thanksgiving", (12, 25): "Christmas Day", (12, 31): "New Year’s Eve"}


def fig_calendar(cols, rows, ctx):
    in_range = lambda m: ctx["m1"] <= m <= ctx["m2"]
    offset = rows[0][2] - 1                     # Jan 1, 2024 was a Monday; rows start on Sunday
    by_dow = {}
    for m, d, dw, deaths in rows:
        if in_range(m):
            by_dow.setdefault(dw, []).append(deaths)
    avg = {dw: sum(v) / len(v) for dw, v in by_dow.items()}
    z = [[None] * 53 for _ in range(7)]
    text = [[""] * 53 for _ in range(7)]
    hx, hy, htext = [], [], []
    month_ticks = {}
    for i, (m, d, dw, deaths) in enumerate(rows):
        week, row = (i + offset) // 7, (i + offset) % 7
        if d == 1:
            month_ticks[week] = MON[m - 1]
        day = datetime.date(2024, m, d)
        label = f"{day:%a} {day:%b} {day.day}"
        if not in_range(m):
            continue
        diff = pct(deaths - avg[dw], avg[dw])
        hol = HOLIDAYS.get((m, d))
        z[row][week] = deaths
        text[row][week] = (f"<b>{label}{' · ' + hol if hol else ''}</b><br>{deaths:,} deaths"
                           f"<br>{diff:+.1f}% vs an average {DAYS[dw - 1]}")
        if hol:
            hx.append(week); hy.append(row); htext.append(text[row][week])
    vals = [v for r in z for v in r if v]
    fig = go.Figure(layout=layout(
        250, margin=dict(l=40, r=8, t=24, b=8),
        xaxis=dict(tickvals=list(month_ticks), ticktext=list(month_ticks.values()), side="top", showgrid=False,
                   zeroline=False, showline=False, range=[-0.6, 52.6]),
        yaxis=dict(tickvals=[1, 3, 5], ticktext=["Mon", "Wed", "Fri"], autorange="reversed", showgrid=False,
                   zeroline=False, showline=False, scaleanchor="x", scaleratio=1)))
    fig.add_trace(go.Heatmap(z=z, text=text, hovertemplate="%{text}<extra></extra>", colorscale=AMBER_SCALE,
                             zmin=min(vals) if vals else 0, zmax=max(vals) if vals else 1, xgap=3, ygap=3,
                             colorbar=dict(orientation="h", thickness=10, len=0.25, x=1, xanchor="right", y=-0.04,
                                           yanchor="top", title=dict(text="deaths per day", side="right",
                                                                     font=dict(size=11, color=MUTED)),
                                           tickfont=dict(size=10, color=MUTED), outlinewidth=0)))
    fig.add_trace(go.Scatter(x=hx, y=hy, mode="markers", text=htext, hovertemplate="%{text}<extra></extra>",
                             marker=dict(symbol="square-open", size=17, color=INK, line=dict(width=2))))
    return fig


def fig_heat(cols, rows, ctx):
    z = [[0] * 24 for _ in range(7)]
    for dw, h, n in rows:
        z[dw - 1][h] = n
    hours = [f"{h % 12 or 12} {'am' if h < 12 else 'pm'}" for h in range(24)]
    fig = go.Figure(layout=layout(
        360, margin=dict(l=44, r=8, t=8, b=8),
        xaxis=dict(tickvals=hours[::3], showgrid=False, zeroline=False, showline=False),
        yaxis=dict(autorange="reversed", showgrid=False, zeroline=False, showline=False)))
    fig.add_trace(go.Heatmap(z=z, x=hours, y=[d[:3] for d in DAYS], colorscale=AMBER_SCALE, xgap=3, ygap=3,
                             customdata=[[d] * 24 for d in DAYS],
                             hovertemplate="<b>%{customdata} %{x}</b><br>%{z:,} fatal crashes<extra></extra>",
                             colorbar=dict(orientation="h", thickness=10, len=0.3, x=1, xanchor="right", y=-0.06,
                                           yanchor="top", title=dict(text="crashes", side="right",
                                                                     font=dict(size=11, color=MUTED)),
                                           tickfont=dict(size=10, color=MUTED), outlinewidth=0)))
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


# ---------------------------------------------------------------- behavior
SMALL_STATES = {"RI", "DE", "DC", "CT", "NJ", "MA", "VT", "NH", "MD", "HI"}


def _area(points):
    if len(points) < 3:
        return 0.0
    return abs(sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(points, points[1:] + points[:1]))) / 2


def _centroid(points):
    """Area-weighted centroid of a projected ring (where the state label goes)."""
    a = cx = cy = 0.0
    for (x0, y0), (x1, y1) in zip(points, points[1:] + points[:1]):
        cross = x0 * y1 - x1 * y0
        a += cross; cx += (x0 + x1) * cross; cy += (y0 + y1) * cross
    if abs(a) < 1e-9:
        return sum(p[0] for p in points) / len(points), sum(p[1] for p in points) / len(points)
    return cx / (3 * a), cy / (3 * a)


def fig_tilemap(cols, rows, ctx):
    """Choropleth: each state's outline filled by its share of crashes with a drinking driver."""
    project, frames = national_projector()
    shapes_by_state = geo()["states"]
    vals = {r[0]: pct(r[3], r[2]) for r in rows}
    solid = [pct(r[3], r[2]) for r in rows if r[2] >= 30]
    lo, hi = (min(solid), max(solid)) if solid else (0, 100)
    color_at = lambda v: sample_colorscale(AMBER_SCALE, [min(max((v - lo) / ((hi - lo) or 1), 0), 1)])[0]
    fig = go.Figure(layout=layout(
        560, showlegend=False, hoverlabel=dict(namelength=-1),
        shapes=[dict(type="rect", x0=b[0], x1=b[2], y0=b[1], y1=b[3], line=dict(color="rgba(255,255,255,0.10)", width=1))
                for b, _ in frames],
        **map_axes()))
    label_x, label_y, label_text, label_color, label_code = [], [], [], [], []
    selected = None
    for code, name, n, k in rows:
        polys = shapes_by_state.get(code)
        if not polys:
            continue
        v = vals[code]
        xs, ys = projected_lines([poly[0] for poly in polys], project)
        hover = (f"<b>{name}</b><br>{v:.1f}% of {n:,} fatal crashes<br>{k:,} with a drinking driver"
                 + ("<br>Small sample" if n < 30 else "") + "<br><i>Click to filter</i>")
        trace = go.Scatter(x=xs, y=ys, mode="lines", fill="toself", fillcolor=color_at(v), hoveron="fills",
                           hoverinfo="name", name=hover, meta=code,
                           line=dict(color="rgba(10,13,18,0.95)", width=0.8))
        if code == ctx["state"]:
            selected = trace          # drawn last so its outline sits on top
        else:
            fig.add_trace(trace)
        ab = FIPS.get(code, "")
        rings = [[p for p in (project(lat, lon) for lat, lon in poly[0]) if p] for poly in polys]
        pts = max(rings, key=_area) if rings else []   # label the largest piece (e.g. Michigan's lower peninsula)
        if pts:
            cx, cy = _centroid(pts)
            label_x.append(cx); label_y.append(cy); label_code.append(code)
            label_text.append(f"<b>{ab}</b><br>{v:.0f}%" if ab and ab not in SMALL_STATES else "")
            t = (v - lo) / ((hi - lo) or 1)
            label_color.append("#0b0b0b" if t > 0.62 else INK)
    if selected is not None:
        selected.line = dict(color=INK, width=2.5)
        fig.add_trace(selected)
    # labels double as click targets (invisible markers): clicking a state filters the dashboard
    fig.add_trace(go.Scatter(x=label_x, y=label_y, mode="markers+text", text=label_text, customdata=label_code,
                             textfont=dict(size=10, color=label_color), hoverinfo="none",
                             marker=dict(size=18, opacity=0)))
    # an invisible point that only carries the color scale's legend bar
    fig.add_trace(go.Scatter(x=[None], y=[None], mode="markers", hoverinfo="skip", marker=dict(
        colorscale=AMBER_SCALE, cmin=lo, cmax=hi, color=[lo], showscale=True,
        colorbar=dict(orientation="h", thickness=10, len=0.32, x=0.98, xanchor="right", y=0.02, yanchor="bottom",
                      ticksuffix="%", title=dict(text="crashes with a drinking driver", side="top",
                                                 font=dict(size=11, color=MUTED)),
                      tickfont=dict(size=10, color=MUTED), outlinewidth=0))))
    return fig


def fig_wrongway(cols, rows, ctx):
    by_hour = {h: (n, k) for h, n, k in rows}
    hours = list(range(24))
    labels = [f"{h % 12 or 12} {'am' if h < 12 else 'pm'}" for h in hours]
    drink = [by_hour.get(h, (0, 0))[1] for h in hours]
    other = [by_hour.get(h, (0, 0))[0] - by_hour.get(h, (0, 0))[1] for h in hours]
    total = sum(by_hour.get(h, (0, 0))[0] for h in hours)
    fig = go.Figure(layout=layout(
        400, margin=dict(l=30, r=30, t=20, b=10), showlegend=True, legend=dict(y=-0.02, x=0.5, xanchor="center"),
        polar=dict(bgcolor="rgba(0,0,0,0)", hole=0.22, barmode="stack",
                   angularaxis=dict(rotation=90, direction="clockwise", tickvals=[0, 90, 180, 270],
                                    ticktext=["midnight", "6 am", "noon", "6 pm"], gridcolor=GRID,
                                    linecolor=AXIS, tickfont=dict(color=MUTED)),
                   radialaxis=dict(showticklabels=False, gridcolor=GRID, linecolor="rgba(0,0,0,0)", ticks="")),
        annotations=[dict(text=f"<b>{total:,}</b><br><span style='font-size:11px'>crashes</span>", showarrow=False,
                          x=0.5, y=0.53, xref="paper", yref="paper", font=dict(size=18, color=INK))]))
    theta = [h * 15 + 7.5 for h in hours]
    fig.add_trace(go.Barpolar(r=drink, theta=theta, width=[13] * 24, name="Wrong-way driver drinking",
                              marker=dict(color=ORANGE, line=dict(color="#121720", width=1)), customdata=labels,
                              hovertemplate="<b>%{customdata}</b><br>%{r} with a drinking wrong-way driver<extra></extra>"))
    fig.add_trace(go.Barpolar(r=other, theta=theta, width=[13] * 24, name="Not reported drinking",
                              marker=dict(color=BLUE, line=dict(color="#121720", width=1)), customdata=labels,
                              hovertemplate="<b>%{customdata}</b><br>%{r} not reported drinking<extra></extra>"))
    return fig


def fig_dwi(cols, rows, ctx):
    groups = [r[0] for r in rows]
    vals = [pct(r[4], r[3]) if r[3] >= 5 else None for r in rows]
    fig = go.Figure(layout=layout(
        250, margin=dict(l=8, r=50, t=4, b=8), yaxis=dict(autorange="reversed", showgrid=False),
        xaxis=dict(range=[0, 100], ticksuffix="%", title=dict(text="Tested drivers at BAC 0.08+",
                                                              font=dict(color=MUTED)))))
    fig.add_trace(go.Bar(
        y=groups, x=vals, orientation="h", cliponaxis=False,
        marker=dict(color=[BLUE if g.startswith("No") else ORANGE for g in groups], cornerradius=4),
        text=[f"{v:.1f}%" if v is not None else "too few tested" for v in vals], textposition="outside",
        textfont=dict(color=INK, size=13),
        customdata=[[r[3], r[1], pct(r[2], r[1])] for r in rows],
        hovertemplate="<b>%{y}</b><br>%{x:.1f}% at BAC 0.08+<br>%{customdata[0]:,} tested of %{customdata[1]:,} drivers"
                      "<br>%{customdata[2]:.1f}% police-reported drinking<extra></extra>"))
    return fig


def fig_alcdrug(cols, rows, ctx):
    total = sum(r[1] for r in rows) or 1
    colors = [AQUA, ORANGE, BLUE, GRAY]
    fig = go.Figure(layout=layout(
        170, margin=dict(l=4, r=4, t=4, b=4), barmode="stack", showlegend=True, legend=dict(y=-0.08, traceorder="normal"),
        xaxis=hidden_axis(range=[0, 100]), yaxis=hidden_axis()))
    for (label, n), color in zip(rows, colors):
        p = pct(n, total)
        fig.add_trace(go.Bar(y=["Tested drivers"], x=[p], orientation="h", name=f"{label} · {n:,}",
                             marker=dict(color=color, line=dict(color="#121720", width=2)),
                             text=[f"{p:.0f}%" if p >= 7 else ""], textposition="inside", insidetextanchor="middle",
                             textfont=dict(color="#ffffff", size=13),
                             hovertemplate=f"<b>{label}</b><br>{n:,} drivers ({p:.1f}%)<extra></extra>"))
    return fig


def fig_combos(cols, rows, ctx):
    order = ["Drinking + speeding", "Drinking only", "Speeding only", "Neither"]
    get = {(r[0], r[1]): r for r in rows}
    fig = go.Figure(layout=layout(
        330, margin=dict(l=8, r=50, t=4, b=8), barmode="group", showlegend=True, bargap=0.25, bargroupgap=0.08,
        legend=dict(y=-0.14), yaxis=dict(autorange="reversed", showgrid=False),
        xaxis=dict(ticksuffix="%", range=[0, max(r[3] for r in rows if r[1] != "All crashes") * 1.18],
                   title=dict(text="Share of crashes in that light", font=dict(color=MUTED)))))
    for light, color in (("Daylight", ORANGE), ("Dark", BLUE)):
        vals = [get.get((light, o), (0, 0, 0, 0))[3] for o in order]
        counts = [get.get((light, o), (0, 0, 0, 0))[2] for o in order]
        fig.add_trace(go.Bar(y=order, x=vals, orientation="h", name=light, cliponaxis=False,
                             marker=dict(color=color, cornerradius=3), text=[f"{v:.1f}%" for v in vals],
                             textposition="outside", textfont=dict(color=INK2), customdata=counts,
                             hovertemplate=f"<b>%{{y}} · {light}</b><br>%{{x:.1f}}% of {light.lower()} crashes"
                                           "<br>%{customdata:,} crashes<extra></extra>"))
    return fig


def _pair(rows, what):
    one = next((r for r in rows if r[0] == "One vehicle"), ("One vehicle", 0, 0))
    multi = next((r for r in rows if r[0] != "One vehicle"), ("Multiple vehicles", 0, 0))
    a, b = pct(one[2], one[1]), pct(multi[2], multi[1])
    fig = go.Figure(layout=layout(
        300, margin=dict(l=48, r=8, t=24, b=8),
        yaxis=dict(ticksuffix="%", range=[0, max(a, b, 1) * 1.25],
                   title=dict(text=f"Vehicles that {what}", font=dict(color=MUTED)))))
    fig.add_trace(go.Bar(
        x=["One vehicle", "Multiple vehicles"], y=[a, b], marker=dict(color=[ORANGE, BLUE], cornerradius=4),
        text=[f"{a:.1f}%", f"{b:.1f}%"], textposition="outside", textfont=dict(color=INK, size=15),
        customdata=[[one[2], one[1]], [multi[2], multi[1]]], width=[0.5, 0.5],
        hovertemplate=f"<b>%{{x}} crashes</b><br>%{{customdata[0]:,}} of %{{customdata[1]:,}} vehicles {what}<extra></extra>"))
    return fig


def fig_speeding(cols, rows, ctx):
    return _pair(rows, "were speeding")


def fig_rollover(cols, rows, ctx):
    return _pair(rows, "rolled over")


# ---------------------------------------------------------------- survival
def fig_seatbelt(cols, rows, ctx):
    g = {r[0]: r for r in rows}
    belted, unbelted = g.get("Belted", ("Belted", 0, 0, 0)), g.get("Unbelted", ("Unbelted", 0, 0, 0))
    traces = {"Died, belted": ([], [], BLUE), "Died, unbelted": ([], [], ORANGE), "Survived": ([], [], EMPTY)}
    for offset, (r, died_name) in ((0, (belted, "Died, belted")), (12, (unbelted, "Died, unbelted"))):
        died = round(pct(r[2], r[1]))
        for i in range(100):
            key = died_name if i < died else "Survived"
            traces[key][0].append(offset + i % 10)
            traces[key][1].append(i // 10)
    hover = {"Died, belted": f"Wearing a seat belt<br>{belted[2]:,} of {belted[1]:,} died ({pct(belted[2], belted[1]):.1f}%)",
             "Died, unbelted": f"No restraint<br>{unbelted[2]:,} of {unbelted[1]:,} died ({pct(unbelted[2], unbelted[1]):.1f}%)",
             "Survived": "Survived"}
    notes = [dict(x=4.5, y=10.6, text=f"<b>{round(pct(belted[2], belted[1]))} died</b><br>wearing a seat belt · "
                                      f"{pct(belted[3], belted[1]):.1f}% ejected", showarrow=False, yanchor="top",
                  font=dict(color=INK, size=13)),
             dict(x=16.5, y=10.6, text=f"<b>{round(pct(unbelted[2], unbelted[1]))} died</b><br>no restraint · "
                                       f"{pct(unbelted[3], unbelted[1]):.1f}% ejected", showarrow=False, yanchor="top",
                  font=dict(color=INK, size=13))]
    fig = go.Figure(layout=layout(
        380, margin=dict(l=4, r=4, t=4, b=4), showlegend=True, legend=dict(y=-0.02, x=0.5, xanchor="center"),
        annotations=notes, xaxis=hidden_axis(range=[-1, 22], constrain="domain"),
        yaxis=hidden_axis(range=[12.6, -1], scaleanchor="x", scaleratio=1, constrain="domain")))
    for name, (x, y, color) in traces.items():
        fig.add_trace(go.Scatter(x=x, y=y, mode="markers", name=name, hovertemplate=hover[name] + "<extra></extra>",
                                 marker=dict(size=15, color=color, line=dict(width=0))))
    return fig


def fig_vehage(cols, rows, ctx):
    labels = ["2004 or older", "2005–09", "2010–14", "2015–19", "2020–25"]
    by = {r[0]: r for r in rows}
    def series(k, n):
        return [pct(by[i][k], by[i][n]) if i in by and by[i][n] >= 10 else None for i in range(1, 6)]
    unbelted, belted = series(5, 4), series(3, 2)
    fig = go.Figure(layout=layout(
        330, margin=dict(l=48, r=110, t=16, b=8), showlegend=True, legend=dict(y=-0.12),
        yaxis=dict(ticksuffix="%", range=[0, 85], title=dict(text="Occupants killed", font=dict(color=MUTED))),
        xaxis=dict(showgrid=False)))
    for name, vals, color, k in (("No restraint", unbelted, ORANGE, 4), ("Seat belt", belted, BLUE, 2)):
        counts = [by[i][k] if i in by else 0 for i in range(1, 6)]
        last = max((i for i, v in enumerate(vals) if v is not None), default=None)
        fig.add_trace(go.Scatter(
            x=labels, y=vals, mode="lines+markers+text", name=name, line=dict(color=color, width=2),
            marker=dict(size=10, color=color, line=dict(color="#121720", width=2)),
            text=[f"{v:.1f}%" if v is not None and (i in (0, last)) else "" for i, v in enumerate(vals)],
            textposition=["top center"] + ["middle right"] * 4, textfont=dict(color=INK, size=12),
            customdata=counts, cliponaxis=False,
            hovertemplate=f"<b>{name} · %{{x}}</b><br>%{{y:.1f}}% killed<br>%{{customdata:,}} occupants<extra></extra>"))
    return fig


def fig_timing(cols, rows, ctx):
    names = ["At the scene", "On the way to hospital", "Within 1 hour at hospital", "1–23 hours later", "1+ days later"]
    colors = [ORANGE, "#86b6ef", "#5598e7", "#2a78d6", "#1c5cab"]
    areas = {1: "Rural", 2: "Urban"}
    data = {}
    for a, b, n, p in rows:
        data.setdefault(a, {})[b] = (n, p)
    present = [a for a in (1, 2) if a in data]
    fig = go.Figure(layout=layout(
        240, margin=dict(l=8, r=8, t=4, b=8), barmode="stack", showlegend=True, legend=dict(y=-0.12, traceorder="normal"),
        xaxis=hidden_axis(range=[0, 100]), yaxis=dict(autorange="reversed", showgrid=False, tickfont=dict(size=13, color=INK))))
    for b, (name, color) in enumerate(zip(names, colors), start=1):
        vals = [data[a].get(b, (0, 0))[1] for a in present]
        counts = [data[a].get(b, (0, 0))[0] for a in present]
        fig.add_trace(go.Bar(
            y=[areas[a] for a in present], x=vals, orientation="h", name=name,
            marker=dict(color=color, line=dict(color="#121720", width=2)),
            text=[f"{v:.0f}%" if v >= 8 else "" for v in vals], textposition="inside", insidetextanchor="middle",
            textfont=dict(color="#ffffff", size=13), customdata=counts,
            hovertemplate=f"<b>%{{y}} · {name}</b><br>%{{x:.1f}}% of deaths<br>%{{customdata:,}} people<extra></extra>"))
    return fig


def fig_ems(cols, rows, ctx):
    areas = {1: "Rural", 2: "Urban"}
    top = max([r[3] for r in rows] + [15])
    fig = go.Figure(layout=layout(
        220, margin=dict(l=8, r=60, t=4, b=8), yaxis=dict(autorange="reversed", showgrid=False, tickfont=dict(size=13, color=INK)),
        xaxis=dict(range=[0, top * 1.2], ticksuffix=" min",
                   title=dict(text="Median minutes from notification to EMS arrival", font=dict(color=MUTED)))))
    fig.add_trace(go.Bar(
        y=[areas[r[0]] for r in rows], x=[r[3] for r in rows], orientation="h", cliponaxis=False,
        marker=dict(color=BLUE, cornerradius=4), text=[f"{r[3]:.0f} min" for r in rows], textposition="outside",
        textfont=dict(color=INK, size=15), customdata=[[r[2], r[1]] for r in rows],
        hovertemplate="<b>%{y}</b><br>Median %{x:.0f} min · average %{customdata[0]} min"
                      "<br>%{customdata[1]:,} crashes with valid times<extra></extra>"))
    return fig


def fig_nonmotor(cols, rows, ctx):
    fig = go.Figure(layout=layout(
        260, margin=dict(l=8, r=50, t=4, b=8), yaxis=dict(autorange="reversed", showgrid=False),
        xaxis=dict(ticksuffix="%", range=[0, max(pct(r[2], r[1]) for r in rows) * 1.2],
                   title=dict(text="People in fatal crashes who were pedestrians or cyclists",
                                              font=dict(color=MUTED)))))
    fig.add_trace(go.Bar(
        y=[r[0] for r in rows], x=[pct(r[2], r[1]) for r in rows], orientation="h", cliponaxis=False,
        marker=dict(color=BLUE, cornerradius=4), text=[f"{pct(r[2], r[1]):.1f}%" for r in rows],
        textposition="outside", textfont=dict(color=INK2), customdata=[[r[2], r[1]] for r in rows],
        hovertemplate="<b>%{y}</b><br>%{customdata[0]:,} of %{customdata[1]:,} people<extra></extra>"))
    return fig


def _short_body(label):
    return label.split(" (")[0].split(",")[0]


def fig_bodies(cols, rows, ctx):
    fig = go.Figure(layout=layout(
        280, margin=dict(l=8, r=50, t=4, b=8), yaxis=dict(autorange="reversed", showgrid=False),
        xaxis=dict(tickformat=",", range=[0, max(r[1] for r in rows) * 1.15], title=dict(text="Vehicles", font=dict(color=MUTED)))))
    fig.add_trace(go.Bar(
        y=[_short_body(r[0]) for r in rows], x=[r[1] for r in rows], orientation="h", cliponaxis=False,
        marker=dict(color=BLUE, cornerradius=4), text=[f"{r[1]:,}" for r in rows], textposition="outside",
        textfont=dict(color=INK2), customdata=[r[0] for r in rows],
        hovertemplate="<b>%{customdata}</b><br>%{x:,} vehicles<extra></extra>"))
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
    "map": fig_map, "calendar": fig_calendar, "heat": fig_heat, "monthly": fig_monthly,
    "vehstates": fig_vehstates, "tilemap": fig_tilemap, "wrongway": fig_wrongway, "dwi": fig_dwi,
    "alcdrug": fig_alcdrug, "combos": fig_combos, "speeding": fig_speeding, "seatbelt": fig_seatbelt,
    "vehage": fig_vehage, "timing": fig_timing, "ems": fig_ems, "nonmotor": fig_nonmotor,
    "bodies": fig_bodies, "weather": fig_weather, "rollover": fig_rollover,
}


def build(cid, cols, rows, ctx):
    """Return the chart's Figure, or None for charts with no rows or no figure (the KPI tiles)."""
    builder = BUILDERS.get(cid)
    if builder is None or not rows:
        return None
    return builder(cols, rows, ctx)
