# FARS 2024 dashboard

An interactive web app on top of our MySQL database. Every chart is a live SQL
query: change a filter and the page re-runs the queries and redraws.

## Run it

You need the `fars` database built first (see [docs/database-setup.md](../docs/database-setup.md)).
From the repository root:

```bash
# 1. one-time: indexes and the saved view used by the dashboard and q21/q22
mysql -u root -p < sql/schema/indexes.sql
mysql -u root -p < sql/schema/views.sql

# 2. one-time: Python packages (Flask, Plotly, PyMySQL, python-dotenv)
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# 3. your MySQL login (never committed)
cp .env.example .env               # then type your password into .env

# 4. start it
python dashboard/app.py
```

Then open <http://127.0.0.1:8050>. (Not Flask's usual port 5000: on macOS, AirPlay Receiver already uses it. To pick another port: `DASHBOARD_PORT=5050 python dashboard/app.py`.) The green dot in the top bar means it reached
MySQL. If `views.sql` wasn't run, the app creates `v_crash_facts` on start.

**Presenting?** Follow [DEMO.md](DEMO.md): the setup checklist, a 3-minute click-by-click script mapped to the rubric, and what to do if something goes wrong.

## Architecture

```
browser (plotly.js)  --fetch-->  Flask (app.py)  --PyMySQL-->  MySQL 8 · fars (53 tables + v_crash_facts)
  Plotly.react(figure)           /api/chart/<id>      1. runs the chart's SQL (charts.py) with the filters as parameters
                                                      2. builds a Plotly figure from the rows (figures.py)
                                                      3. returns rows + figure + the exact SQL + timing
                                 /api/queries/<file>  runs a saved file from sql/queries/
                                 /api/schema          reads information_schema + COUNT(*) per table
```

- **`charts.py`**: the SQL behind each chart. Each one is a team query from
  `sql/queries/`, with `{f}` where the filter clause goes. Filter values are always
  sent as query parameters (`%(state)s`), never pasted into the SQL string.
- **`figures.py`**: one function per chart that turns the SQL rows into a Plotly
  figure with `plotly.graph_objects`, for example `go.Bar(x=..., y=...)`,
  `go.Heatmap(z=...)` or `go.Barpolar(r=..., theta=...)`. Colors, axis titles and
  hover text are set here.
- **`app.py`**: the Flask routes. Each chart response carries the rows, the Plotly
  figure, the exact SQL that ran, how long it took, and which saved file(s) it comes
  from. It also serves plotly.js from the installed `plotly` package, so the charts
  work without internet.
- **SQL button on every card**: opens a side panel with four things:
  - who wrote the query
  - the saved `.sql` file exactly as it is in the repo (`/api/source`)
  - the SQL as this chart ran it, with the current filters
  - the result rows as a table
  
  A short note says how the chart's version differs from the saved file, for example
  "returns raw counts; the chart computes the percentages". Those notes are `SOURCES`
  in `charts.py`.
- **`portfolio.py`**: the question, technique and insight shown next to each saved query.
- **`templates/index.html`**, **`static/app.css`**, **`static/app.js`**: the front end.
  `app.js` fetches each chart, hands the figure to `Plotly.react()`, and writes the
  one-line insight from the same rows. It also handles the filters, the SQL panel and
  the Portfolio and Database pages. The only things it loads from the internet are the
  Google Fonts; without a connection it falls back to system fonts.
- **Maps and state outlines:** Plotly's built-in U.S. maps download their state shapes
  from the internet, so this app ships its own copy instead:
  - **`static/geo/states-10m.json`:** U.S. Census Bureau state boundaries in TopoJSON
    form, from the open-source [us-atlas](https://github.com/topojson/us-atlas) package
    (ISC license; the Census data is public domain). Cite it in the report.
  - **Projection:** `figures.py` decodes the file and projects both the crash locations
    and the state outlines with the same Albers projection (Alaska and Hawaii as insets).
  - **Crash map:** a `go.Scattergl` of crash dots, with the borders drawn as lines.
  - **Drinking-driver map:** one filled `go.Scatter` shape per state, colored by its share.
  - **State filter:** both maps zoom to the selected state and outline it in white.
- **Resizing:** each chart's container follows its card's width (a `ResizeObserver` in
  `app.js` calls `Plotly.Plots.resize`). The maps, calendar and seat-belt grid also set
  their height from the width, so they keep their shape.

## What's on each page

| Page | Charts (query · member) |
|---|---|
| Overview | crash dot map + KPIs (`v_crash_facts` · Ryan), holiday calendar (q17 · Ryan), weekday × hour heatmap (q05 · Tzu Yang, q10 · Jue), vehicles by state (saida_q2 · Saida), deaths by month (q09 · Jue) |
| Behavior | drinking-driver state map (q01 · Ryan), wrong-way clock (q19 · Ryan), repeat DWI (q14 · Ryan), alcohol vs drugs (q20 · Ryan), drinking + speeding after dark (q22 · Ryan), speeding by crash type (q07 · Tzu Yang) |
| Survival | seat belts (q13 · Ryan), vehicle age (q15 · Ryan), rural vs urban time of death (q16 · Ryan), EMS response (q03 · Ryan), pedestrians by time of day (saida_q4 · Saida), vehicle types in pedestrian crashes (saida_q3 · Saida), weather (q11 · Jue), rollover (q08 · Tzu Yang) |
| Query Portfolio | every file in `sql/queries/`, run live: question → SQL → result → insight |
| Database | live table / PK / FK / row counts, the final EER diagram, the load pipeline |

That's 20 charts, and each member has at least 2 tied to their own SQL.

**Controls:**
- State, area (rural/urban) and month-range filters apply to every chart.
- Clicking a state on the drinking-driver map or the vehicles chart filters to that state.
- The map can highlight drinking-driver, after-dark or pedestrian crashes.
- Hovering any mark shows its numbers.
- Plotly's toolbar (top-right of each chart on hover) downloads the chart as a PNG,
  which is handy for the report and slides.

## Notes

- The monthly chart sums `FATALS` from `accident` directly. `09_monthly_stats.sql`
  sums it after joining to `person`, which counts each crash's deaths once per person.
- Charts that compare states (the state map, vehicles by state) ignore the state filter and
  highlight the selected state instead.
