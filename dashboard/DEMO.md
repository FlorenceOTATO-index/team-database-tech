# Dashboard demo plan

This is a short presentation plan for the final FARS 2024 dashboard. Run the
database and dashboard setup in [`../docs/database-setup.md`](../docs/database-setup.md)
before the presentation.

## Rubric coverage

| Requirement | Demonstrated by |
|---|---|
| Live database application | Green MySQL status indicator and live-query footer |
| At least eight meaningful visuals | Eight charts, exactly two presented charts per member, plus KPI tiles |
| Interactive controls | State, rural/urban area, month range, map layers, hover, and state click |
| SQL tied to visuals | SQL panel with type, author, exact filtered SQL, source, and result rows |
| Query variety | Basic SQL, subquery, CTE, window function, view, and indexing |
| Database design | Database page with live table, key, row-count, and EER information |

## Ten-minute setup checklist

1. Start MySQL and confirm the `fars` database is loaded.
2. Confirm `.env` contains the correct `MYSQL_*` values.
3. Run `python dashboard/check.py` and confirm it ends with
   **All checks passed**.
4. Run `python dashboard/app.py` and open <http://127.0.0.1:8050>.
5. Use full-screen browser mode and 100% zoom.
6. Start on Overview with filters reset and the All crashes map layer selected.
7. Keep the laptop powered and prevent sleep.

## Three-minute script

| Time | Action | Suggested explanation |
|---|---|---|
| 0:00 | Overview: point to the live status and KPI tiles | “The dashboard is connected to our 53-table MySQL database, and the numbers are live.” |
| 0:15 | Switch map layers | “The same crash-level view can highlight drinking-driver, after-dark, or non-motorist-fatal crashes.” |
| 0:40 | Select a state, area, and month range | “These controls become SQL parameters; the charts rerun instead of filtering a static dataset.” |
| 1:05 | Open the SQL panel on one chart | “Each visual shows its query type, author, exact SQL, result rows, and the note explaining the method.” |
| 1:30 | Show the pedestrian timing/index chart | “The timing panel compares the plan with and without the documented index.” |
| 1:45 | Click a state bar in the vehicle chart | “A chart interaction can update the global state filter.” |
| 2:00 | Read one insight from each member’s charts | “The eight presented charts are two per member and cover all six required SQL types.” |
| 2:30 | Open Query Portfolio | “The portfolio runs the saved SQL files live and presents question, SQL, result, and insight.” |
| 2:50 | Open Database | “The database page reads schema, keys, counts, and the EER information from the live database.” |

## Presented chart ownership

| Member | Overview/Risk charts |
|---|---|
| Ryan | Crash map/KPIs (view) and pedestrian deaths by time (indexing) |
| Tzu Yang | Fatal crash hours (subquery) and vehicle rollover (basic SQL) |
| Jue | Deaths by month (basic SQL) and deaths by weather (CTE) |
| Saida | Vehicles by state (basic SQL) and most dangerous seat (window function) |

Each member should open the SQL panel for both charts before presenting and
read the talking points in `dashboard/charts.py`. Explain the result as a
pattern within fatal crashes, not as a causal estimate.

## Recovery checklist

| Problem | Action |
|---|---|
| Red/offline status | Start MySQL, verify `.env`, and restart the app |
| Port already in use | Run `DASHBOARD_PORT=5050 python dashboard/app.py` |
| One card fails | Open its SQL panel, read the error, and reset filters |
| No internet | The charts and map remain local; only optional fonts may change |
| Demo machine unavailable | Use exported chart images or report slides as backup |

