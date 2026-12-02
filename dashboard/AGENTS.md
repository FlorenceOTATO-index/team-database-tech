# AGENTS.md — dashboard contribution rules

These instructions apply to every change under `dashboard/`. Read the whole file
before editing. The dashboard is graded project work: keep changes narrow,
preserve the existing design, and run the self-check before reporting success.

## 1. Non-negotiable rules

1. **Live data only.** Every number shown in a chart, KPI, tooltip, insight, or
   timing card must come from a live SQL result. Never hard-code a result.
2. **Keep the stack.** Use Flask, PyMySQL, Plotly's Python graph objects, and
   plain JavaScript. Do not add frameworks, npm packages, bundlers, or chart
   libraries.
3. **Offline operation.** Plotly.js is served from the installed Python package
   and state geometry comes from `static/geo/states-10m.json`. Do not add CDN
   scripts, remote images, or network map services.
4. **Preserve the design.** Reuse the colors, fonts, spacing, radii, and layout
   in `static/app.css` and the constants in `figures.py`. Do not introduce
   gradients, shadows, emoji, or new colors.
5. **Correct credit.** Credit each chart and saved query to the person who wrote
   the SQL. Do not change a credit to balance the counts.
6. **Do not edit another member's SQL.** If a saved query is wrong, report it to
   the owner. A dashboard-specific variation belongs in `charts.py` and must be
   explained in its `SOURCES` note.
7. **Parameterized filters.** Use placeholders such as `%(state)s` and
   `%(m1)s`. Never paste request values into SQL or construct SQL with an
   f-string from user input.
8. **Read-only chart queries.** Chart SQL may not use `INSERT`, `UPDATE`,
   `DELETE`, `DROP`, `ALTER`, or `TRUNCATE`. Saved-query setup may use the
   explicitly documented view/index cases only.
9. **Git safety.** Work on a branch. Never commit `.env`, `.venv/`, or
   `data/raw/`, and never push directly to `main`.

If a request requires a redesign, a new library, a new page, or a change to the
chart-count rule, stop and ask the project owner first.

## 2. How the app works

~~~text
browser → static/app.js → /api/chart/<id>
                         → charts.py SQL with filter parameters
                         → MySQL database fars
                         → figures.py Plotly figure
                         → rows, figure, SQL, timing, sources, notes
~~~

| File | Purpose |
|---|---|
| `app.py` | Routes, connection, filter clause, SQL execution, view/index setup |
| `charts.py` | `CHARTS` SQL plus `SOURCES`, `CHART_TYPES`, and `TALKING_POINTS` |
| `figures.py` | One `fig_<id>` function per chart and the `BUILDERS` registry |
| `portfolio.py` | Saved-query metadata, members, and author aliases |
| `static/app.js` | Page chart lists, filters, insights, SQL panel, portfolio, database page |
| `static/app.css` | Design system; do not restyle casually |
| `check.py` | Registry, SQL, metadata, live-query, and page checks |

The dashboard uses the final `fars` database described in
[`docs/database-setup.md`](../docs/database-setup.md). The optional
`fars_analysis_31` schema in `sql/tools/final_31_table.sql` is a Workbench
view workspace, not the dashboard's required database.

## 3. Adding a saved query

Create one file under `sql/queries/`. Use a header that can be read by both
people and the portfolio fallback parser:

~~~sql
-- ======================================================================
-- QXX (basic|advanced): <question>
-- Author: <Full Name>
-- Technique: <techniques>
--
-- <codes, exclusions, denominator, and caveats>
-- ======================================================================

USE fars;

SELECT ...;
~~~

Rules:

- End every statement with a semicolon on its own line.
- Avoid `DELIMITER` blocks, stored procedures, and semicolons inside string
  literals; the app splits saved files into statements.
- A view may use `CREATE OR REPLACE VIEW`. An index may use `CREATE INDEX` when
  the file is deliberately demonstrating indexing.
- Add the file to `PORTFOLIO` in `portfolio.py` with a real question, technique,
  and insight based on the actual result.
- Use the correct member name from `MEMBERS`:
  `Ryan`, `Tzu Yang`, `Jue`, or `Saida`.
- Run the file against the loaded database and then run
  `python dashboard/check.py`.

## 4. Adding or replacing a chart

The current presentation has exactly eight charts: two per member. A new chart
replaces one of the same member's charts only after that member agrees. The
presented set must continue to cover basic SQL, subquery, CTE, window function,
view, and indexing.

A chart id must be registered consistently:

1. Add its parameterized SQL to `CHARTS` in `charts.py`.
2. Add a source file and honest difference note to `SOURCES`.
3. Add one query type and technique to `CHART_TYPES`.
4. Add at least two talking points to `TALKING_POINTS`.
5. Add `fig_<id>` and its entry in `BUILDERS` in `figures.py`.
6. Add the card to the correct page in `static/app.js`.
7. Add/update the saved-query metadata in `portfolio.py` when applicable.

Chart SQL requirements:

- Put `{f}` in the WHERE clause or a relevant LEFT JOIN condition.
- Alias `accident` as `a` when it is used as the crash table.
- Keep chart SQL read-only.
- Do not put a literal percent sign in PyMySQL SQL strings. Return raw counts
  and calculate percentages in Python.
- Keep the saved query's codes, exclusions, and denominator logic.
- State-comparison charts set `state_filter: False` and highlight the selected
  state in the figure instead.
- Use course-level SQL: SELECT, JOIN, GROUP BY/HAVING, CASE, subqueries, CTEs,
  window functions, views, and indexes.
- Avoid clever rewrites that hide the method being demonstrated.

Figure requirements:

- Start with the shared `layout()` and do not invent a second theme.
- Label axes with units or provide a clear legend.
- Include exact hover values.
- Use the existing categorical/magnitude color constants.
- Do not use dual axes, pie charts, 3-D charts, rainbow scales, or remote geo
  traces.
- Use the existing projected map helpers for state maps.
- Guard empty rows, zero denominators, and missing values.
- Keep the card readable at approximately 1000 px and 1440 px wide.

JavaScript requirements:

- The title should be a question.
- Build the insight from `d.rows`, not from hard-coded results.
- Return an empty insight for empty results.
- Keep each grid row's spans totaling six columns.
- Use `clickState: true` only when the trace carries the documented state FIPS
  value in `customdata` or `meta`.
- Do not remove the `ResizeObserver` or change the Plotly responsive strategy.

## 5. Map and index-specific rules

The map's layer contract is shared by `charts.py`, `figures.py`, and
`static/app.js`. If a layer is added, update the SQL flags, figure flag slice,
layer colors, and JavaScript layer definition together.

The index chart runs the SQL twice with `EXPLAIN ANALYZE`: once with the index
hidden and once with the index available. Do not replace this with fabricated
timings or remove the plan evidence. With a selective state filter, the two
plans may be close; that is expected.

## 6. Current ownership

| Member | Presented charts |
|---|---|
| Ryan | map/KPIs and pedestrian timing/index chart |
| Tzu Yang | fatal crash hours and rollover |
| Jue | monthly deaths and weather |
| Saida | vehicles by state and seat ranking |

The saved-query portfolio contains more files than the eight presented charts.
Do not infer chart ownership from filename prefixes alone; use
`portfolio.py` and the SQL headers.

## 7. Known project conventions

- `09_monthly_stats.sql` is a saved-query portfolio file; the dashboard's
  monthly chart uses corrected crash-level logic and documents that difference.
- `10_deadliest_days_of_weeks.sql` may need `USE fars` when run from a fresh
  command-line session, even though the app can execute it in its current
  connection.
- View files are safe to rerun with `CREATE OR REPLACE VIEW`.
- Index files may already have been applied. Do not treat a duplicate-index
  message as proof that the query logic is wrong.

## 8. Run and verify

~~~bash
# From the repository root
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
python dashboard/check.py
python dashboard/app.py
~~~

Do not edit `check.py` to hide a failure. Fix the registry, SQL, metadata,
database, or environment problem that caused it. Before opening a PR, also run:

~~~bash
git diff --check
git status
~~~

