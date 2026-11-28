# Dashboard demo plan (about 3 minutes)

This plan maps each step of the demo to the rubric's "Excellent (9–10)" line for
Interactive App / Dashboard.

| Rubric asks for | Where we show it |
|---|---|
| Working Flask / Plotly app **hitting the DB** | Green "Live · MySQL · fars" dot in the top bar. Every card's footer says "Live query · ‹file› · N rows · N ms" |
| **≥ 8 meaningful visuals** or interactive views | 20 charts on 3 pages, plus the Query Portfolio and Database pages |
| **Useful controls** (filters / parameters) | State, Rural/Urban and month-range filters re-run every chart. Click a state to filter. Map layer tabs. Hover tooltips |
| **Smooth, professional demo** | Pages load in about 0.5–1.5 s. Use this script and the setup checklist below |
| Visuals **clearly tied to SQL outputs** | The **SQL** button on every chart: who wrote it → the saved `.sql` file → the SQL as run with the filters → the result rows |

## Setup checklist (10 minutes before presenting)

1. **Database:** MySQL is running and `.env` has your password. Then run
   `python dashboard/check.py` and confirm it ends with **All checks passed**.
2. **Start the app:** `python dashboard/app.py`, then open **http://127.0.0.1:8050**.
   It's not port 5000, because AirPlay already uses that on Macs.
3. **Browser:**
   - Full screen (⌃⌘F on Mac).
   - Zoom at 100%, or 110% if the projector is small.
   - Close other tabs and turn on Do Not Disturb.
4. **Starting view:** click **Reset**, go to **Overview**, and pick the **All crashes**
   map tab.
5. **Laptop:** keep it plugged in, with sleep turned off.

## The script

| # | Time | Do | Say (short) |
|---|---|---|---|
| 1 | 0:00 | **Overview.** Point at the green dot, then the KPI tiles. | "Everything on screen is a live query against our 53-table MySQL database." |
| 2 | 0:15 | **Map tabs:** All crashes → Drinking driver (blue) → Pedestrian or cyclist (pink) | "One dot per crash. Drinking crashes spread into rural areas; pedestrian deaths pack into cities." |
| 3 | 0:40 | **Filters:** State = Texas (the map zooms in), then Area = Rural, then Jun–Aug | "Every chart re-runs its SQL with these as parameters, in about half a second." |
| 4 | 1:05 | Click **SQL** on any chart (e.g. *Repeat offenders*). Show the tabs: saved file → As run → Result rows | "Each chart shows who wrote the query, the saved file, the exact SQL with today's filters, and the rows it returned." |
| 5 | 1:35 | **Reset.** Go to **Behavior** and click a state on the drinking-driver map | "Clicking the map filters the whole dashboard." |
| 6 | 1:55 | **Survival**: each member points to their chart (see the table below) | One sentence each, reading the insight line under the title. |
| 7 | 2:30 | **Query Portfolio**: click one query | "All of our saved queries run live here: question → SQL → result → insight." |
| 8 | 2:50 | **Database** | "Schema, keys and row counts, read live from information_schema." |

## Who points at what (at least 2 charts each)

| Member | Their charts |
|---|---|
| Ryan | Crash map + KPIs, holiday calendar (q17), drinking-driver map (q01), wrong-way clock (q19), repeat DWI (q14), alcohol/drugs (q20), drinking + speeding after dark (q22), seat belts (q13), car age (q15), rural/urban time of death (q16), EMS (q03) |
| Tzu Yang | Weekday × hour heatmap (q05), speeding (q07), rollover (q08) |
| Jue | Weekday × hour heatmap (q10), deaths by month (q09), weather (q11) |
| Saida | Vehicles by state (saida_q2), what hits pedestrians (saida_q3), walking at night (saida_q4) |

## If something goes wrong

| What you see | Do this |
|---|---|
| Red dot: "Database not reachable" | MySQL isn't running or `.env` is wrong. Start MySQL and restart the app |
| "Address already in use" when starting | Something else is on 8050: `DASHBOARD_PORT=5050 python dashboard/app.py` |
| A card says "Query failed" | Click its **SQL** button to see the error, then **Reset** the filters |
| No internet in the room | Nothing to do. Everything runs locally; only the fonts change |
| Anything else | Use the backup screenshots in the slides (hover a chart and click its camera icon to download a PNG) |
