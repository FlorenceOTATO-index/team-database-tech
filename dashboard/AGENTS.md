# AGENTS.md: rules for AI agents working on the dashboard

You are working on the FARS 2024 dashboard for a DATA 201 group project, which is
graded. **Your job is narrow:** add saved queries, add charts for queries, and fix
data or credit mistakes. Do not redesign, restyle, restructure, or swap libraries.
If a request seems to need any of that, stop and ask the human first.

Read this whole file before changing anything, and run the check at the end before
you say you're done.

---

## 1. Ground rules (do not break these)

1. **Every number comes from a live SQL query.** Never hard-code data in Python or JS.
   A chart's figure is built from the rows its SQL returned, and its insight sentence
   is computed from those same rows.
2. **Keep the stack:** Flask + PyMySQL + Plotly (`plotly.graph_objects`, built in
   Python) + plain JavaScript. No new frameworks, chart libraries, npm, bundlers,
   or build steps.
3. **It must work offline** (the demo is on a laptop in a classroom):
   - plotly.js is served from the installed Python package (`/vendor/plotly.min.js`).
   - State shapes are bundled in `static/geo/states-10m.json`.
   - Do not add CDN links, remote images, or anything else fetched from the internet.
     Google Fonts is the only exception, and it already falls back to system fonts.
4. **Do not change the look.** Colors, fonts, spacing, radii and the card layout come
   from `static/app.css` (`:root` variables) and the color constants at the top of
   `figures.py`. Reuse them. Do not add new colors, fonts, gradients, shadows or emoji.
5. **Credit goes to the real author.** Every chart and every saved query is credited
   to the team member who wrote the SQL (see §6). Never change a credit to make
   counts look even.
6. **Don't edit teammates' `.sql` files.** If you think a teammate's query is wrong,
   tell the human. If a chart needs a variation of a saved query (for example to add
   the filters), write that version in `charts.py` and explain the difference in the
   chart's `SOURCES` note. Never quietly change what a query means.
7. **Filters are always query parameters** (`%(state)s` and so on). Never paste a
   value into a SQL string, and never build SQL with f-strings from request input.
8. **Saved queries and charts must not change data.** No `INSERT`, `UPDATE`, `DELETE`,
   `DROP TABLE` or `ALTER`. The only allowed exceptions, inside saved queries only,
   are `CREATE OR REPLACE VIEW` and `CREATE INDEX` (see §3).
9. **Git:** work on a branch, open a pull request, never push to `main`. Never commit
   `.env`, `.venv/` or `data/raw/`.

---

## 2. How it fits together

```
browser (static/app.js + plotly.js)
   │  fetch /api/chart/<id>?state=&area=&m1=&m2=
   ▼
Flask (app.py)
   1. charts.py   CHARTS[id]["sql"]       run with the filters as parameters (PyMySQL → MySQL `fars`)
   2. figures.py  BUILDERS[id](cols, rows, ctx)   → plotly Figure
   3. returns rows + figure + the exact SQL + timing + source files/authors (charts.SOURCES)
   ▼
app.js  Plotly.react(figure) · insight sentence from the rows · SQL panel (who wrote it, saved file, SQL as run, rows)
```

| File | What it holds | You will touch it to… |
|---|---|---|
| `charts.py` | `CHARTS`: SQL per chart. `SOURCES`: saved file(s) + a note per chart | add a chart |
| `figures.py` | one `fig_<id>()` per chart + the `BUILDERS` registry + shared `layout()` and colors | add a chart |
| `portfolio.py` | `PORTFOLIO`: question / technique / insight per saved query; `MEMBERS`; `AUTHOR_ALIASES` | add a saved query |
| `static/app.js` | `CHARTS` per page (title, grid span, insight), filters, SQL panel, Portfolio and Database pages | add a chart |
| `app.py` | Flask routes, filter clause, statement splitter, view setup | almost never |
| `static/app.css`, `templates/index.html` | the design | don't |
| `check.py` | the self-check | run it |

Pages: **Overview** (the first chart must stay `map`; it's the hero), **Behavior**,
**Survival**, **Query Portfolio** (runs every file in `sql/queries/` live), and
**Database** (live schema, keys and row counts).

---

## 3. Recipe A: add a saved query (it appears on the Query Portfolio page)

1. **Create** `sql/queries/<name>.sql` with this header. Copy it exactly; the app and
   `check.py` read these lines:

   ```sql
   -- ======================================================================
   -- Q23 (advanced): <the question, one or two lines>
   -- Author: <Full Name>
   -- Technique: <e.g. CTE, window function RANK(), view, subquery, index>
   --
   -- <what the codes mean, what is excluded and why, caveats>
   -- ======================================================================

   USE fars;

   SELECT ...;
   ```

   Statement rules (the app splits files on `;`):
   - End each statement with `;` at the end of a line. A trailing `-- comment` after
     the `;` is fine.
   - No `DELIMITER` blocks, stored procedures, or `;` inside string literals.
   - A view: `CREATE OR REPLACE VIEW ...`. The app runs every view defined in a saved
     query at startup, so a query that reads the view works on its own.
   - An index: `CREATE INDEX ...`. Running the file again is fine; the app skips the
     "index already exists" error.

2. **Run it** against the real database and read the result.

3. **Add an entry to `PORTFOLIO`** in `portfolio.py`, under the author's section:

   ```python
   {"file": "q23_....sql", "member": "Ryan", "level": "advanced",
    "question": "...?", "technique": "CTE · RANK() OVER (...)",
    "insight": "<one sentence with the real numbers you just saw>"},
   ```

   - `member` must be one of `MEMBERS`.
   - `level` is `basic` or `advanced`.
   - The insight must state numbers from the actual output, never guesses.

4. **Run `python dashboard/check.py`.**

If a file has no `PORTFOLIO` entry, the page still lists it and credits it from the
`-- Author:` line, but it shows no insight. Always add the entry.

---

## 4. Recipe B: add a chart for a query

A chart's id (lowercase, e.g. `seatpos`) must appear in **four places**. `check.py`
fails if they don't match.

1. **`charts.py` → `CHARTS[id]`**

   ```python
   "seatpos": {
       "file": "saida_q06_basic_seat_position.sql", "member": "Saida",
       "sql": """
   SELECT ...
   FROM person p
   JOIN accident a ON a.ST_CASE = p.ST_CASE
   WHERE {f}
     AND ...
   GROUP BY ...""",
   },
   ```

   - Alias `accident` as `a` and put `{f}` in the `WHERE` clause (or a `LEFT JOIN ... ON`
     condition). `{f}` becomes the month / state / rural-urban filter.
   - **No literal `%` anywhere in the SQL.** PyMySQL treats `%` as a parameter marker.
     Return raw counts and compute percentages in `figures.py`.
   - Charts that compare states set `"state_filter": False`. The state filter is then
     not applied, and the figure highlights `ctx["state"]` instead.
   - Keep the saved query's logic: same codes, same exclusions.

2. **`charts.py` → `SOURCES[id]`**

   ```python
   "seatpos": (["queries/saida_q06_basic_seat_position.sql"],
               "saida_q06 plus the dashboard filters; returns raw counts."),
   ```

   Paths are relative to `sql/`. The note is shown to viewers, so say honestly how
   the chart's SQL differs from the saved file.

3. **`figures.py` → `def fig_<id>(cols, rows, ctx)`, then add it to `BUILDERS`**
   - Start from `go.Figure(layout=layout(<height>, ...))`. `layout()` applies the dark
     theme, so don't set colors or fonts yourself.
   - `rows` are lists in the SQL's column order.
   - `ctx` holds `state`, `area`, `m1`, `m2` and `highlight`.
   - Colors, by the job they do:
     - Categorical, in this order: `BLUE`, `ORANGE`, `AQUA` (`GRAY` for "other/neither").
     - Magnitude: `AMBER_SCALE` (one hue, dark → bright).
     - Text: `INK` / `INK2` / `MUTED`.
     - Never more than 3 categorical colors in one chart, and never invent new ones.
   - Every chart needs:
     - an axis title with units (or a clear legend)
     - a `hovertemplate` with the exact numbers
     - bars that start at zero (`cornerradius=4`)
     - a legend whenever there are 2 or more series
     - value labels only where they help, not on every point
   - Never use a dual y-axis, pie chart, 3-D chart or rainbow scale.
   - **Never use Plotly geo traces** (`Scattergeo`, `Choropleth`, `Scattermap`). They
     download map shapes from the internet. For maps, use `national_projector()` /
     `state_projector()` / `projected_lines()` with the bundled `geo()` shapes, as
     `fig_map` and `fig_tilemap` do.

4. **`static/app.js` → `CHARTS.<page>`**, in the order it should appear:

   ```js
   { id: 'seatpos', title: 'Where were people sitting?', span: 'span-3',
     insight(d) { /* one sentence from d.rows with the key number in <b>…</b>; return '' if rows are empty */ } },
   ```

   - **`title`** is a question.
   - **`insight`** answers it with real numbers computed from `d.rows`. Guard against
     empty rows and division by zero.
   - **`span`** is `span-2` / `span-3` / `span-4` / `span-6` on a 6-column grid. Each
     row should add up to 6.
   - **Optional keys:**
     - `extra(d)` returns HTML placed under the chart (a short caveat note).
     - `size(w)` sets the height from the card's width. Use it only for charts with a
       fixed aspect ratio (maps, grids).
     - `clickState: true` makes a click filter the dashboard by state; the figure's
       `customdata` (or the trace's `meta`) must hold the state FIPS code.

5. **Run `python dashboard/check.py`.** Then open the page at about 1000 px and about
   1440 px wide and look at it: no overlapping labels, nothing cut off.

**Rubric target:** every member needs at least 2 charts tied to their own SQL.
`check.py` prints the count per member.

---

## 5. Things that already work: don't "fix" them

- **Sizing:** a `ResizeObserver` in `loadChart` sets each chart's height and calls
  `Plotly.Plots.resize`. Keep `responsive: false` in `PLOTLY_CONFIG`, don't set a
  `width` in layouts, and don't remove the `delete d.figure.layout.height` line.
- **Crash map layers:**
  - Trace 0 has `meta: "base"`, the highlight traces have `meta` =
    `drinking` / `dark` / `nonmotorist`, and the border lines have `meta: "outline"`.
  - `setMapLayer()` in app.js shows one highlight and recolors the base trace (amber
    on "All crashes", gray otherwise).
  - If you add a layer, do all four:
    1. Add its yes/no flag column to the end of the `map` SQL.
    2. Add it to the layer list and the `flags` slice (`r[2:5]`) in `fig_map`.
    3. Add it to `LAYER_COLORS` (figures.py).
    4. Add it to `MAP_LAYERS` (app.js) with the same color and the column's `idx`.
- **SQL panel:** the SQL button on every card shows who wrote the query, the saved
  file (`/api/source`), the SQL as run, and the rows. It works for any chart that
  has a `SOURCES` entry.
- **KPI tiles** are not a chart: id `kpis`, with no figure builder.

## 6. Team roster and credit

| Member (`MEMBERS`) | Appears in git / headers as | Their saved queries |
|---|---|---|
| Ryan | Ryan Williams | `q01`–`q04`, `q13`–`q22` |
| Tzu Yang | **Matt** | `q05`–`q08` |
| Jue | Jue Wang, **flore.otato@gmail.com** | `09`–`12` |
| Saida | Saida Mahmood | `saida_*` |

`AUTHOR_ALIASES` in `portfolio.py` maps those names. A new alias goes there; never
invent a member.

**Rubric for the SQL portfolio:** each member needs 7 queries (at least 2 basic and 5
advanced) across at least 4 categories (subquery, CTE, window function, view,
indexing). `check.py` reports who is short. That's a message for the team, not
something to fix by reassigning credit.

## 7. Known issues: report them, don't silently change them

- `09_monthly_stats.sql` (Jue) sums `FATALS` after joining `person`, which counts each
  crash's deaths once per person. The `monthly` chart uses corrected SQL and says so
  in its note.
- `10_deadliest_days_of_weeks.sql` (Jue) has no `USE fars;`. That's fine in the app;
  it only matters from the command line.
- `saida_q11_advanced_index_work_zone.sql` leaves its index in place (its `DROP INDEX`
  is commented out). The app tolerates re-runs.

## 8. Run and check

```bash
# from the repository root, once: python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
cp .env.example .env                       # MySQL login (never commit it)
.venv/bin/python dashboard/check.py        # must end with "All checks passed"
.venv/bin/python dashboard/app.py          # http://127.0.0.1:8050
```

`check.py` confirms that:
- the four chart registries agree
- the SQL follows the rules above
- every chart builds with 4 different filter sets
- every saved query runs, and every query and chart is credited to a real member
- every page loads

It also prints the rubric counts per member. If it fails, fix the cause; don't edit
`check.py` to make it pass.
