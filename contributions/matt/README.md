# Matt's optional SQL and Plotly handoff

This batch supplies **seven new SQL queries: 2 basic + 5 advanced**, and one
independent figure builder for each. Matt's existing Q05–Q08 remain separate.
Ryan can choose any subset of these charts; supplying seven builders does not
mean that all seven should be added to the final dashboard.

Nothing in these modules imports, changes or registers with the shared
dashboard. Importing them and building a figure never opens a DB connection.
The figures reuse Ryan's blue/orange/aqua colors, amber sequential scale and
dark typography, referenced from pinned main
`d880bddd263f1cb8faacf568700fcee7d4db19a5`; their implementation is independent.

## The seven choices

| ID | Level | Question / suggested visual | Denominator and interpretation |
|---|---|---|---|
| M01 | Basic | Rural/urban × crash type: grouped counts and mean-fatalities panels | Fatal-crash counts; **mean fatalities per fatal crash**, using non-NULL FATALS only. Unknown area/type stays visible. This is not a percentage. |
| M02 | Basic | Vehicle body mix: grouped horizontal share bars | All returned vehicles within each crash type, including unknown body codes. Top 12 reported codes plus Other; NULL/98/99 remain separate. Nothing is removed from the denominator. |
| M03 | Advanced | Hourly speeding: two lines and low-N open markers | Known SPEEDREL vehicles per crash-type/hour. N&lt;30 stays visible without rank/change. Missing hours stay gaps; midnight does not wrap. |
| M04 | Advanced | Rollover above baseline: horizontal gap bars | Rollover-applicable vehicles per body type, compared with the complete same-crash-type baseline. Only above-baseline candidates with N≥30 are returned; pp is not statistical significance. |
| M05 | Advanced | Speeding × rollover: two 2×2 heatmaps | Same vehicle with **both** statuses valid. Cell shares use the stratum total; conditional rollover uses that speeding-status subtotal. Repeated conditional rates are not added. |
| M06 | Advanced | Within-state speeding gap: state dot plot and pooled reference | Separate known-status denominators for one/multiple vehicles. Reference uses pooled counts in the selected scope. All states remain; ranks need N≥100 in each type and a known state. |
| M07 | Advanced | Detail heatmap and separate weighted-rollup bars | Detail flags are 0/0/0. Every subtotal divides its own summed counts; it is never an average of percentages. Do not add subtotal rows to detail rows. |

These are observations within FARS 2024 **fatal crashes**, not per-trip risk
estimates or causal effects. Every figure includes counts, units and coverage
notes; hover supplies numerator/denominator details. Zero denominators are
missing values, never an invented zero percent.

## Files and SQL execution

- `sql/m01_*.sql` through `sql/m07_*.sql`: seven standalone saved SELECTs.
- `catalog.json`: exact columns, grain, techniques, exclusions and chart contract.
- `plotly_charts.py`: `BUILDERS`, `METADATA`, `build_figure(id, columns, rows, ctx)`.
- `query_specs.py`: `SQL_SPECS`, `sql_path(id)`, `load_sql(id)`.

The modules require Python and Plotly; the SQL loader itself uses only the
standard library. The SQL has no `USE`, DDL or persistent-view prerequisite.
Open any `.sql` file unchanged in MySQL Workbench and run it in the selected
schema. Its one `/* MATT_FILTER */` is a normal SQL comment.

The optional [final_31_table.sql](../../sql/tools/final_31_table.sql)
creates `fars_analysis_31` with 31 `SQL SECURITY INVOKER` views over the original
core tables. It does not create a user or change the source data. Ryan may also
retain the existing `fars` connection. These seven queries use only the core
objects `accident`, `vehicle`, `crash_unit`, `code_labels`.

Run that setup once, refresh Schemas, and select `fars_analysis_31` as the default
schema. Its 31 objects appear under **Views**. Keep that schema selected when
writing analysis SQL. This avoids accidental references to out-of-scope bare
table names; explicitly switching to `fars` or using `fars.<table>` still reads
the original database. Existing objects are never overwritten on a repeated run.

`load_sql` reads **only the chosen file** and replaces that unique comment with
`AND {f}`. It performs no other rewriting. For M01/M02 the filter is in the
plain SELECT; for M03–M07 it scopes `accident_scope` before all populations,
benchmarks and ranks. `{f}` always refers to accident alias `a`.

## Minimal integration of one selected chart

The following is an example for **M03 only**, for Ryan to incorporate when he
chooses it. It is not an automatic registry or patch. The repository root must
be on the Python import path, as when running with `PYTHONPATH=.`.

```python
import json
from contributions.matt.query_specs import load_sql
from contributions.matt.plotly_charts import build_figure

chosen_id = "M03"
clause = "a.STATE = %(state)s AND a.RUR_URB = %(area)s AND a.MONTH BETWEEN %(m1)s AND %(m2)s"
params = {"state": 6, "area": 1, "m1": 7, "m2": 9}
sql = load_sql(chosen_id).format(f=clause)

# Use Ryan's existing caller-owned connection/cursor or run() helper.
# The contribution code does not create one.
cursor.execute(sql, params)
columns = [description[0] for description in cursor.description]
rows = cursor.fetchall()                 # complete result, not a preview LIMIT
figure = build_figure(chosen_id, columns, rows,
                      {"scope_label": "California · Rural · Jul–Sep"})
figure_json = None if figure is None else json.loads(figure.to_json())
```

Use a clause generated by the app's validated filters and pass values separately
as DB parameters. Use `load_sql(chosen_id).format(f="1=1")` for an unfiltered
read. Do not feed request text directly into `{f}`. If Ryan uses his existing
`filter_clause()` / `run()` path, those can supply the clause, parameters,
columns and rows instead of the cursor lines above.

For a selected ID, Ryan can manually map its SQL into his chart registry, call
`build_figure` in that chart's figure callback, and add that card/source/credit.
No other IDs need to be registered. Prefer a full-width card for the paired
panels and M07. M02/M04/M06 grow vertically to keep categories readable.

`build_figure` takes named columns, so SELECT-column order is not significant.
It needs the **complete rows**: especially M02 computes composition denominators
from all rows, and M07 checks detail totals against its grand total. It returns
`None` for no observations (including an empty M07 detail population); the caller
should display its normal no-results message. A zero-valid-status population
can still return a figure showing its N and missing rates.

## Selected source files and Ryan's current source API

Ryan's current `/api/source` supports files directly under `sql/queries/` and
`sql/schema/`; it does not serve `contributions/matt/sql/`. This handoff does not
change that API.

If a selected card needs that existing source viewer, Ryan can copy **only its
selected SQL file** into `sql/queries/`, keep Matt's author header, and point the
card's source entry to `queries/<filename>.sql`. For example, after copying only
`m03_hourly_speeding.sql`, load it with:

```python
sql = load_sql("M03", sql_dir=ROOT / "sql" / "queries").format(f=clause)
# Selected card source: "queries/m03_hourly_speeding.sql"
# Credit: Tzu-Yang Huang (Matt); level/techniques from catalog.json.
```

Update the selected card's author/portfolio metadata deliberately if needed;
the source API has its own existing author mapping. If the files stay here,
Ryan can show the repo source link or source text through his chosen integration.
Moving sources, extending an API, or adding chart cards remains his selection.

## Validation

All seven SQL queries were executed against the source database and a temporary
31-view workspace for national, California/rural/Jul–Sep and empty scopes.
Independent count, denominator, rank and rollup checks passed (67 SQL checks).
The builders passed 140 checks, including filtered/empty results and zero
denominators, and were inspected in Chrome. This source handoff contains no
database snapshots; the builders consume the live rows supplied by Ryan's caller.
