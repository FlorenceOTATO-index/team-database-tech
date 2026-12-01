# Matt's SQL and optional Plotly figures

Seven queries in the shared `sql/queries/` directory: **2 basic + 5 advanced**, separate from Matt's older
Q05–Q08. Ryan can select any subset of the seven figure builders. Their entries appear under Tzu Yang in the existing Query Portfolio. Existing
dashboard charts and teammates' SQL are unchanged.

## Five shorter advanced queries

Each query now has one main technique to explain. Compared with the current
team portfolio, M03 uses `PERCENT_RANK` rather than another top-N rank or LAG;
M04 uses `NOT EXISTS` rather than IN/EXISTS. Views, indexes and ROLLUP necessarily
overlap with the rubric/team, but answer Matt's speeding/rollover questions.

| ID | Main technique | Explain it in three steps | Suggested figure |
|---|---|---|---|
| M03 | One CTE + `PERCENT_RANK` | Count vehicles by hour/type → compute speeding shares → rank those hourly shares within each type. | Hourly lines; percentile and counts in hover. |
| M04 | Correlated `NOT EXISTS` | Reject a crash if any vehicle is speeding or unknown → group remaining vehicles by body type → compare rollover shares, n≥30. | Grouped horizontal rate bars. |
| M05 | `CREATE VIEW` | Save the same-vehicle join/status definitions → apply filters to the view → count joint speeding/rollover combinations. | Joint-status heatmaps. |
| M06 | Covering index + `EXPLAIN ANALYZE` | Compare PRIMARY and `(ST_CASE,SPEEDREL)` lookups for the same count → remove the demo index → compute one-minus-multiple speeding shares by state. | State gap dot plot. |
| M07 | One CTE + `WITH ROLLUP` / `GROUPING` | Build vehicle facts → add hierarchical subtotals → identify totals with grouping flags and divide their own counts. | Detail heatmap; SQL totals retained for reconciliation. |

M01 (area/type crash counts and mean fatalities) and M02 (body-type composition)
retain their existing SQL and figure behavior. All figures are descriptive
observations within **FARS 2024 fatal crashes**; they do not estimate per-trip
risk or causation. Counts, units, exclusions and selected scope accompany plots. `DECIMAL` casts
preserve precision before the final display rounding.

## Workbench setup and the 31-table scope

Only four physical core tables are read: `accident`, `vehicle`, `crash_unit`,
`code_labels`. M05 adds **Matt's own derived view** over the first three.
The existing [final_31_table.sql](../sql/tools/final_31_table.sql) still
provides the 31-object analysis workspace, `fars_analysis_31`; its objects are
views, so indexes must be demonstrated on the physical source table.

- M01–M04 and M07: run the saved file in the selected analysis schema.
- M05: run its `CREATE OR REPLACE ... fars.v_matt_speeding_rollover` once with
  CREATE VIEW permission. It replaces only Matt's named view. Later, run only
  the SELECT below `-- RESULT QUERY`. The view exposes STATE/RUR_URB/MONTH for
  Ryan's existing filters, and uses `SQL SECURITY INVOKER`.
- M06: its optional first section creates `idx_matt_case_speed`, executes two
  `EXPLAIN ANALYZE` count queries, then drops **that index**. Run this whole
  section together; if interrupted after CREATE, remove that named index before
  rerunning. It requires index privileges and MySQL 8.0.18+. The result SELECT
  below `-- RESULT QUERY` needs no new index or setup.

M05/M06 explicitly use `fars` for their source objects. If your source schema is
named differently, replace that qualifier in those two files. No source rows,
other members' views/indexes, accounts or grants are changed.

## Minimal integration of one selected chart

`dashboard/matt_figures.py` transforms supplied columns/rows into a figure; it never
connects to the DB, reads files, imports the shared dashboard or registers cards.
Its palette follows Ryan's existing figures. The repository root must be on the
Python import path. `dashboard.matt_query_specs.load_sql` reads only the chosen file, keeps only
the result SELECT after `-- RESULT QUERY` when present, then replaces the unique
filter marker with `AND {f}`. **It never runs view/index setup.**

```python
from dashboard.matt_query_specs import load_sql
from dashboard.matt_figures import build_figure

chosen_id = "M03"  # select only the charts the team wants
clause = "a.STATE = %(state)s AND a.RUR_URB = %(area)s AND a.MONTH BETWEEN %(m1)s AND %(m2)s"
params = {"state": 6, "area": 1, "m1": 7, "m2": 9}
cursor.execute(load_sql(chosen_id).format(f=clause), params)
columns = [d[0] for d in cursor.description]
figure = build_figure(chosen_id, columns, cursor.fetchall(),
                      {"scope_label": "California · Rural · Jul–Sep"})
```

Use caller-owned connection/cursor and app-generated filter clauses; bind values
separately. For all data, use `.format(f="1=1")`. Pass the **complete result**:
M02/M05 need all counts for composition denominators; M07 reconciles detail with
its grand total. Column order is flexible because builders use names. Empty
results return `None`; display the dashboard's normal no-results message.

`docs/matt_query_catalog.json` lists exact columns, grain, exclusions and techniques. Unknown
SPEEDREL is excluded from advanced rates. M03 retains all observed hours (open
markers if n<30); its percentile compares hours, not vehicles. M04 rejects the
whole crash if any vehicle's SPEEDREL is not 0, including NULL. M05 fills absent
joint cells with zero only within an observed crash type. M06 retains low-sample
states (open markers if either n<100); a missing type makes its gap NULL. M07
plots only detail flags 0/0/0; never sum subtotal rows with detail rows.

The seven saved files already live in `sql/queries/`; do not copy or duplicate
them. The existing `/api/source?path=queries/<filename>.sql` can serve them, and
the existing Query Portfolio lists them as Matt's 2 basic + 5 advanced queries.
The figure modules remain optional: Ryan still chooses which cards to integrate.

| Files | Location |
|---|---|
| M01–M07 saved SQL | `sql/queries/m01_*.sql` through `m07_*.sql` |
| Figure builders | `dashboard/matt_figures.py` |
| Result-only SQL loader | `dashboard/matt_query_specs.py` |
| Column/technique catalog | `docs/matt_query_catalog.json` |

Validation: 326 checks passed across national, California/rural/Jul–Sep,
California/urban/January, empty and synthetic edge cases. Checks include
independent raw counts/rates, all rollup levels, same results through a 31-view
workspace, index-plan/result equivalence and figure contracts. Setup/index DDL
was exercised only on isolated test schemas; the source data was read only.

MySQL references: [PERCENT_RANK](https://dev.mysql.com/doc/refman/8.0/en/window-function-descriptions.html#function_percent-rank),
[ROLLUP/GROUPING](https://dev.mysql.com/doc/refman/8.0/en/group-by-modifiers.html),
[EXPLAIN ANALYZE](https://dev.mysql.com/doc/refman/8.0/en/explain.html#explain-analyze).
