# Dashboard demo plan

This is a short presentation plan for the final FARS 2024 dashboard. Run the
database and dashboard setup in [`../docs/database-setup.md`](../docs/database-setup.md)
before the presentation.

## Rubric coverage

| Requirement | Demonstrated by |
|---|---|
| Working Flask / Plotly app **hitting the DB** | Green "Live · MySQL · fars" dot in the top bar. Every card's footer says "Live query · ‹file› · N rows · N ms" |
| **≥ 8 meaningful visuals** or interactive views | 8 charts, exactly 2 per member, plus the KPI tiles, on 2 pages (Overview, Risk), plus the Query Portfolio and Database pages |
| **Useful controls** (filters / parameters) | State, Rural/Urban and month-range filters re-run every chart. Click a state to filter. Map layer tabs. Hover tooltips |
| **Smooth, professional demo** | Pages load in about 0.5–1.5 s. Use this script and the setup checklist below |
| Visuals **clearly tied to SQL outputs** | The **SQL** button on every chart: query type, who wrote it, our notes, the query as run with the filters, and the result rows |
| SQL slide: presented queries **cover ≥ 4 categories** | Every chart card is tagged with its query type, and the strip under the page title shows all six (basic, subquery, CTE, window function, view, indexing), each linked to its chart |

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
| 4 | 1:05 | Point at the **query-type strip** under the title, then click **SQL · Jue** on *Deaths by month*. Show our notes, then the **Query** and **Result** tabs | "Every chart is tagged with its query type, and together they cover all six. Each panel has our notes on why we wrote it that way, the exact SQL with today's filters, and the rows it returned." |
| 5 | 1:30 | **Reset.** Scroll to *When are pedestrians killed?* and point at the two timing bars | "MySQL runs this query twice right now, with and without our index: about 5× faster with it." |
| 5b | 1:45 | Click a state's bar on *Most vehicles in fatal crashes* | "Clicking a state filters the whole dashboard." |
| 6 | 1:55 | **Each member's 2 charts** (see the table below): Ryan, Jue and Saida start on **Overview**, then go to **Risk** for Tzu Yang's crash hours and rollover charts, Saida's seats and Jue's weather | One sentence each, reading the insight line under the title. If asked how a query was built, open its SQL panel and use our notes. |
| 7 | 2:30 | **Query Portfolio**: click one query | "All of our saved queries run live here: question → SQL → result → insight." |
| 8 | 2:50 | **Database** | "Schema, keys and row counts, read live from information_schema." |

## Who points at what (exactly 2 charts each, every query type once)

| Member | Their charts (query type) |
|---|---|
| Ryan | Crash map + KPI tiles (**View**: `v_crash_facts`) and when pedestrians are killed (**Indexing**: q31, with the live timing bars), both on Overview |
| Tzu Yang | When fatal crashes happen (**Subquery**: q05) and how often vehicles roll over (**Basic SQL**: q08), both on Risk |
| Jue | Deaths by month (**Basic SQL**: q09) on Overview, deadlier weather (**CTE**: q11) on Risk |
| Saida | Vehicles by state (**Basic SQL**: saida_q2) on Overview, most dangerous seat (**Window function**: saida_q08) on Risk |

Before the presentation, each member should open the SQL panel on their two charts and
read the notes out loud once. They're written from the SQL, but you're the one
answering questions on it. To change the wording, edit `TALKING_POINTS` in
`dashboard/charts.py`.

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

