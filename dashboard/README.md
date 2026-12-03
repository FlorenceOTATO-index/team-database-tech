# FARS 2024 dashboard

The dashboard is a Flask web application that runs the team's SQL live against
the MySQL `fars` database. Filters are sent as query parameters, the chart is
rebuilt from the returned rows, and each card exposes the SQL, author, source
file, timing, and result rows.

## Start the dashboard

Build the database first with [`docs/database-setup.md`](../docs/database-setup.md).
Then run from the repository root:

```bash
# 1. one-time: indexes (q21, q31 and the index chart) and the saved view used by the dashboard and q22
mysql -u root -p < sql/schema/indexes.sql
mysql -u root -p < sql/schema/views.sql

cp .env.example .env                  # fill in MYSQL_* values; never commit it
python dashboard/check.py
python dashboard/app.py
~~~

Open <http://127.0.0.1:8050>. Use another port when necessary:

~~~bash
DASHBOARD_PORT=5050 python dashboard/app.py
~~~

The app reads `MYSQL_HOST`, `MYSQL_PORT`, `MYSQL_USER`, `MYSQL_PASSWORD`,
`MYSQL_DB`, and `DASHBOARD_PORT` from `.env` or the process environment.
The default database is `fars`.

Before saying that a dashboard change is complete, run:

~~~bash
python dashboard/check.py
~~~

The check needs a running MySQL server with the final database loaded. It
verifies the chart registries, SQL rules, query metadata, live chart responses,
saved query responses, and page routes.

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
- **Query type on every card**: a tag such as WINDOW FUNCTION or INDEXING, with the
  techniques next to it (`CHART_TYPES` in `charts.py`). The strip under each page title
  lists all six types the rubric asks for (basic SQL, subquery, CTE, window function,
  view, indexing) and which chart shows each one; click a chart name to jump to it.
- **SQL button on every card** (it shows the author's name): opens a side panel with:
  - the query type and who wrote the query
  - **our notes**: why we picked this query type, how we built it, and anything to
    watch out for (`TALKING_POINTS` in `charts.py`; each member should check their own)
  - two tabs: the **Query** as this chart runs it, with the current filters, and the
    **Result** rows as a table
  - a note on how the chart's version differs from the saved file (`SOURCES` in
    `charts.py`) and the path of the full saved file
- **Index timing (Ryan's index chart)**: `app.py` runs that chart's query under
  `EXPLAIN ANALYZE` twice on every load, once with `IGNORE INDEX`, and the card shows
  both times and the first step of each plan.
- **Query tabs (`query_pages.py`, `query_figures.py`)**: one tab per presented query, one
  per member. Each tab runs the saved file exactly as saved (the filters don't apply) through
  `/api/page/<id>` and shows domain question → SQL → result → insight (why it matters) →
  two Plotly charts. `query_pages.py` holds the question, coverage tags, which statements of
  the file to show and run, and the insight text (computed from the live rows);
  `query_figures.py` draws the two charts.
- **`templates/index.html`**, **`static/app.css`**, **`static/app.js`**: the front end.
  `app.js` fetches each chart, hands the figure to `Plotly.react()`, and writes the
  one-line insight from the same rows. It also handles the filters, the SQL panel and
  the query tabs and the Database page. The only things it loads from the internet are the
  Google Fonts; without a connection it falls back to system fonts.
- **Maps and state outlines:** Plotly's built-in U.S. maps download their state shapes
  from the internet, so this app ships its own copy instead:
  - **`static/geo/states-10m.json`:** U.S. Census Bureau state boundaries in TopoJSON
    form, from the open-source [us-atlas](https://github.com/topojson/us-atlas) package
    (ISC license; the Census data is public domain). Cite it in the report.
  - **Projection:** `figures.py` decodes the file and projects both the crash locations
    and the state outlines with the same Albers projection (Alaska and Hawaii as insets).
  - **Crash map:** a `go.Scattergl` of crash dots, with the borders drawn as lines.
  - **State filter:** the map zooms to the selected state and outlines it in white.
- **Resizing:** each chart's container follows its card's width (a `ResizeObserver` in
  `app.js` calls `Plotly.Plots.resize`). The map and the pedestrian heatmap also set
  their height from the width, so they keep their shape.

## What's on each page

| Page | Charts (query · member) |
|---|---|
| Overview | crash dot map + KPIs (view `v_crash_facts` · Ryan · **View**), when pedestrians are killed, with live index timing (q31 · Ryan · **Indexing**), deaths by month (q09 · Jue · **Basic**), vehicles by state (saida_q2 · Saida · **Basic**) |
| Q31 · Indexing | Ryan's q31: rows read and query time with and without `idx_person_type_severity` (live `EXPLAIN ANALYZE`), pedestrian deaths by hour of day |
| M08 · Subquery | Tzu Yang's m08: deaths per fatal crash (grouped bars) and fatal-crash counts (stacked bars) by area and speeding status |
| Q13 · CTE + Window | Jue's q13: pedestrian deaths by weekday and hour (heatmap of the `ped_hour` CTE, rank-1 hours outlined), deadliest hour per day |
| Q12 · View | Saida's q12: occupants by age group, death rate by age group (both from the view `v_occupant`) |
| Database | live table / PK / FK / row counts, the final EER diagram, the load pipeline |

The four query tabs hold the 8 presented charts: exactly 2 per member, each drawn from
that member's own query. With the Overview charts (basic SQL, the view and the index) they
show every query type the rubric lists at least once; the coverage strip on every page
links each type to where it is shown.

**Controls:**
- State, area (rural/urban) and month-range filters apply to every chart.
- Clicking a state's bar on the vehicles chart filters to that state.
- The map can highlight drinking-driver, after-dark or pedestrian crashes.
- Hovering any mark shows its numbers.
- Plotly's toolbar (top-right of each chart on hover) downloads the chart as a PNG,
  which is handy for the report and slides.

## Notes

- The monthly chart sums `FATALS` from `accident` directly. `09_monthly_stats.sql`
  sums it after joining to `person`, which counts each crash's deaths once per person.
- The vehicles-by-state chart compares states, so it ignores the state filter and
  highlights the selected state instead. The crash map does use the state filter: it
  shows only that state's crashes and zooms to it.
