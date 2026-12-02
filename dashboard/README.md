# FARS 2024 dashboard

The dashboard is a Flask web application that runs the team's SQL live against
the MySQL `fars` database. Filters are sent as query parameters, the chart is
rebuilt from the returned rows, and each card exposes the SQL, author, source
file, timing, and result rows.

## Start the dashboard

Build the database first with [`docs/database-setup.md`](../docs/database-setup.md).
Then run from the repository root:

~~~bash
source .venv/bin/activate
python -m pip install -r requirements.txt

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

~~~text
browser
  └─ static/app.js + bundled plotly.js
       └─ /api/chart/<id>?state=&area=&m1=&m2=
            └─ Flask app.py
                 ├─ charts.py: parameterized SQL
                 ├─ figures.py: Plotly figure builders
                 └─ PyMySQL → MySQL 8 / fars
~~~

The response for a chart includes:

- the SQL columns and rows returned;
- the exact SQL text after the dashboard filter is applied;
- query timing;
- the Plotly figure;
- author, saved-file source, query type, and talking points;
- index timing when the chart has an `index` specification.

Other routes provide the saved-query portfolio, schema metadata, the EER image,
and the bundled Plotly JavaScript.

## Main files

| File | Responsibility |
|---|---|
| `dashboard/app.py` | Flask routes, database connection, filters, SQL execution, view/index setup |
| `dashboard/charts.py` | Chart SQL, sources, authors, query types, and talking points |
| `dashboard/figures.py` | Plotly builders, layout, colors, map projection, and chart-specific formatting |
| `dashboard/portfolio.py` | Saved-query questions, techniques, insights, member names, and aliases |
| `dashboard/static/app.js` | Page layout, filters, API calls, SQL panel, portfolio, and database page |
| `dashboard/static/app.css` | Dashboard design tokens and responsive layout |
| `dashboard/templates/index.html` | HTML shell |
| `dashboard/check.py` | Self-check used before a change is considered complete |

## Presentation charts

The app intentionally presents exactly two charts per member, for eight charts
total, while retaining KPI tiles as a separate dashboard component.

| Page | Chart | Saved SQL | Member | Type |
|---|---|---|---|---|
| Overview | Crash map and KPI tiles | `sql/schema/views.sql` | Ryan | View |
| Overview | When pedestrians are killed | `q31_pedestrian_deaths_index.sql` | Ryan | Indexing |
| Overview | Deaths by month | `09_monthly_stats.sql` | Jue | Basic SQL |
| Overview | Vehicles by state | `saida_q2_basic.sql` | Saida | Basic SQL |
| Risk | Fatal crashes by hour | `q05_fatal_crashes_by_time.sql` | Tzu Yang | Subquery |
| Risk | Vehicle rollover rate | `q08_rollover_by_vehicle_count.sql` | Tzu Yang | Basic SQL |
| Risk | Most dangerous seat | `saida_q08_advanced_window_seat_rank.sql` | Saida | Window function |
| Risk | Deaths by weather | `11_weather_when_avg_death.sql` | Jue | CTE |

Together the presented charts cover the six required query types: basic SQL,
subquery, CTE, window function, view, and indexing. The Query Portfolio page
still lists and runs every file in `sql/queries/`.

## Dashboard rules

- Every displayed number must come from live SQL rows; do not hard-code data.
- Use PyMySQL parameters for filters. Never interpolate request values into SQL.
- Chart SQL must be read-only.
- Keep the existing Flask, PyMySQL, Plotly, and plain-JavaScript stack.
- Keep the dashboard usable offline. Plotly.js and state geometry are bundled
  locally; only the optional font request may be remote.
- Reuse the existing layout and color constants.
- Never use Plotly geo/map traces that fetch shapes from the internet. The map
  uses the bundled TopoJSON and the projection helpers in `figures.py`.
- Keep one author per chart and exactly two presented charts per member.
- Do not silently edit another member's saved SQL. Ask the owner and document
  any dashboard-specific variation in `SOURCES`.

## Filters and interactions

The global controls are state, rural/urban area, and month range. State-comparison
charts intentionally ignore the state filter and highlight the selected state.
The map has risk-layer tabs, the vehicle-by-state chart supports click-to-filter,
and the SQL button opens the query/result panel.

Chart heights are adjusted by the browser's `ResizeObserver`. Do not add fixed
widths or remove the responsive resize logic without checking both a narrow and
wide viewport.

## Offline map assets

`static/geo/states-10m.json` contains the bundled state boundaries. The map
projection in `figures.py` draws both crash points and state borders locally,
including Alaska and Hawaii insets. It does not need a network map service.

