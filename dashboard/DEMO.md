# Dashboard demo plan

This is a short presentation plan for the final FARS 2024 dashboard. Run the
database and dashboard setup in [`../docs/database-setup.md`](../docs/database-setup.md)
before the presentation.

## Rubric coverage

| Requirement | Demonstrated by |
|---|---|
| Working Flask / Plotly app **hitting the DB** | Green "Live · MySQL · fars" dot in the top bar. Every card's footer says "Live query · ‹file› · N rows · N ms" |
| **≥ 8 meaningful visuals** or interactive views | 8 charts on the 4 query tabs, exactly 2 per member, plus the Overview map, KPI tiles and charts, and the Database page |
| **Useful controls** (filters / parameters) | State, Rural/Urban and month-range filters re-run every chart. Click a state to filter. Map layer tabs. Hover tooltips |
| **Smooth, professional demo** | Pages load in about 0.5–1.5 s. Use this script and the setup checklist below |
| Visuals **clearly tied to SQL outputs** | The **SQL** button on every chart: query type, who wrote it, our notes, the query as run with the filters, and the result rows |
| SQL slide: presented queries **cover ≥ 4 categories** | Each query tab is labeled with its SQL coverage (Indexing, Subquery, CTE + Window function, View); the strip under every page title shows all six types, each linked to where it is shown |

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
| 6 | 1:55 | **The four query tabs**, in order (see the table below). On each: read the domain question, point at the SQL and the coverage tag, then the live result | "Question, SQL, result: this is the query exactly as saved, run live." |
| 7 | 2:30 | On each tab, read the **Insight · why it matters** headline, then the two charts | One sentence per chart. |
| 8 | 2:50 | **Database** | "Schema, keys and row counts, read live from information_schema." |

## Who points at what (exactly 2 charts each, every query type once)

| Member | Their charts (query type) |
|---|---|
| Ryan | **Q31 · Indexing** tab: work done with and without the index, pedestrian deaths by hour |
| Tzu Yang | **M08 · Subquery** tab: deaths per crash and fatal-crash counts by area and speeding status |
| Jue | **Q13 · CTE + Window** tab: weekday × hour heatmap and deadliest hour per day |
| Saida | **Q12 · View** tab: occupants by age group and death rate by age group |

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

