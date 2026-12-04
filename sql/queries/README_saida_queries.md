# Saida — SQL portfolio

This folder contains Saida's final-presentation SQL set. The eight final files are
two basic queries and six advanced queries, with one primary technique
demonstrated by each advanced query.

## Final presentation set

| File | Level | Main technique | Question |
|---|---|---|---|
| `saida_q05_basic_work_zone.sql` | Basic | lookup join, filter, grouping | How many fatal crashes happened in a road work zone? |
| `saida_q06_basic_seat_position.sql` | Basic | two-table join, grouping, ordering | Where were people sitting? |
| `saida_q07_advanced_view_occupant_safety.sql` | Advanced | saved view | How does air-bag deployment line up with occupant deaths? |
| `saida_q08_advanced_window_seat_rank.sql` | Advanced | `RANK() OVER` | Which seat is the most dangerous? |
| `saida_q09_advanced_subquery_parked_units.sql` | Advanced | `IN` subquery | Are parked/working-vehicle crashes deadlier? |
| `saida_q10_advanced_cte_school_bus.sql` | Advanced | CTE | How do school-bus crashes compare with other fatal crashes? |
| `saida_q11_advanced_index_school_bus.sql` | Advanced | index and `EXPLAIN ANALYZE` | How much work does an index remove from a selective filter? |
| `saida_q12_advanced_view_age_survival.sql` | Advanced | saved view, `CASE` bands | Does an occupant's age change their chance of surviving a crash? |

The earlier files `saida_q1_basic.sql` through `saida_q4_advanced.sql` remain
part of the mid-presentation work and are still valid saved queries.

## Prerequisites and run order

Run the final database load first. Then:

1. Run `saida_q07_advanced_view_occupant_safety.sql` first if the seat query
   needs the `v_occupant_safety` view.
2. `saida_q12_advanced_view_age_survival.sql` creates its own view,
   `v_occupant`, in the same file, so it can be run on its own. The two views
   are independent: `v_occupant_safety` decodes seat, restraint and air-bag
   labels for Q07 and Q08, while `v_occupant` is four columns with no joins.
   Both define a death the same way, as `INJ_SEV = 4`.
3. Run the remaining queries in any order.
4. Run `saida_q11_advanced_index_school_bus.sql` only in the physical `fars`
   database, because its result depends on a real index and `EXPLAIN ANALYZE`.

The dashboard's Query Portfolio page runs saved files live. Its own startup code
also prepares the reusable dashboard view and measured indexes.

The optional `fars_analysis_31` schema in [`../../sql/tools/final_31_table.sql`](../../sql/tools/final_31_table.sql)
contains views over `fars`. It is useful in Workbench, but physical index
experiments must run against the real `fars` tables.

## Interpretation cautions

- FARS contains fatal crashes only. These queries compare severity within that
  fatal-crash population; they do not estimate the risk of being in a crash.
- Air-bag deployment is associated with crash severity and should not be
  described as a causal protective/harmful effect from these counts alone.
- Unknown and not-applicable FARS codes must remain visible or be explicitly
  excluded with a documented reason.
- A join from crash to person or vehicle can multiply crash rows. Use
  crash-level aggregation or `COUNT(DISTINCT ST_CASE)` when the question is
  about crashes.
- Index results are machine- and optimizer-dependent. Report the actual
  `EXPLAIN ANALYZE` output from the run used in the presentation.

## Consistency checks

The saved files intentionally share totals that can be used as cross-checks:

- the crash partitions in the parked/working-vehicle and school-bus queries
  should add back to 36,297 crashes;
- the corresponding death totals should add back to 39,254;
- seat-position counts should agree with the occupant population used by the
  view;
- the age bands in the age-survival query should add back to the occupant
  population: 77,208 occupants with a recorded age plus 2,098 with `AGE` coded
  998 or 999 give the 79,306 occupants counted by the seat-position query, and
  30,707 deaths plus 61 give 30,768;
- the indexed school-bus query should return the same rows before and after
  the index, while changing the access plan.

