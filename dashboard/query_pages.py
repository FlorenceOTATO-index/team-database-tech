"""The four query tabs: one presented query per member, two charts each.

Every tab follows the same story: domain question -> SQL -> result -> insight
(why it matters) -> two visualizations. The SQL is read from the saved file in
sql/ and run exactly as saved (the dashboard filters do not apply here), so
the tab always shows what the file returns.

Each entry:
  id          URL id (#index, #subquery, ...)
  tab         tab label
  code        query id from the slides (Q31, M08, ...)
  member      team member (one of MEMBERS)
  coverage    query types this query is the team's example of (charts.QUERY_TYPES keys)
  techniques  short technique line under the coverage tags
  question    the domain question
  show        statements displayed as the SQL: (file under sql/, which statement)
              -- an int is the statement's position in the file; a string is a
              regex the statement must match
  run         the statement whose result is the query result (same form)
  visuals     the two charts: id (query_figures.BUILDERS key), title, caption

insight(result) returns (headline, why it matters) for the result app.py built.
"""

DAYS = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]
MEMBERS = ["Ryan", "Tzu Yang", "Jue", "Saida"]


def hour_name(h):
    return "12 am" if h == 0 else "12 pm" if h == 12 else f"{h % 12} {'am' if h < 12 else 'pm'}"


def _col(res, name):
    return res["columns"].index(name)


# ---------------------------------------------------------------- insights
def insight_index(res):
    rows = res["rows"]
    total = sum(r[2] for r in rows)
    night = sum(r[2] for r in rows if r[1] >= 18 or r[1] < 6)
    top = sorted(rows, key=lambda r: -r[2])[:2]
    bench = res.get("bench") or {}
    head = ""
    if bench.get("runs"):
        off, on = bench["runs"]
        if off.get("rows") and on.get("rows"):
            head = (f"The index cuts the <b>person</b> rows MySQL reads from <b>{off['rows']:,}</b> to "
                    f"<b>{on['rows']:,}</b> ({off['rows'] / on['rows']:.0f}× fewer); the whole query took "
                    f"{on['ms']} ms with it and {off['ms']} ms without.")
    head = head or "The index changes how MySQL finds the pedestrians, not the answer."
    why = (f"Same query and same result, different access path. <b>{100 * night / total:.0f}%</b> of the "
           f"{total:,} pedestrian deaths happen between 6 pm and 6 am, and the worst hours of the week are "
           f"{DAYS[top[0][0] - 1]} {hour_name(top[0][1])} ({top[0][2]}) and {DAYS[top[1][0] - 1]} "
           f"{hour_name(top[1][1])} ({top[1][2]}). The index on (PER_TYP, INJ_SEV) supplies both filters and "
           "ST_CASE, so MySQL never opens the person rows (a covering index lookup); the joins and the GROUP BY "
           "still run. FARS is loaded once and then only read, so the extra disk space and slower inserts are "
           "worth it.")
    return head, why


def insight_subquery(res):
    c = {n: _col(res, n) for n in ("area", "speeding_status", "fatal_crashes", "fatalities_per_crash")}
    g = {(r[c["area"]], r[c["speeding_status"]]): r for r in res["rows"]}
    rate = lambda a, s: float(g[(a, s)][c["fatalities_per_crash"]])
    n = lambda a, s: g[(a, s)][c["fatal_crashes"]]
    us, un = rate("Urban", "Speeding recorded"), rate("Urban", "No speeding recorded")
    rs, rn = rate("Rural", "Speeding recorded"), rate("Rural", "No speeding recorded")
    share = lambda a: 100 * n(a, "Speeding recorded") / (n(a, "Speeding recorded") + n(a, "No speeding recorded"))
    head = (f"In urban areas, crashes with speeding recorded kill <b>{us:.4f}</b> people per crash vs "
            f"{un:.4f} without ({100 * (us / un - 1):+.1f}%); in rural areas the two are almost equal "
            f"({rs:.4f} vs {rn:.4f}).")
    why = (f"Speeding marks the deadlier urban crashes, while rural crashes are about as deadly either way, and "
           f"deadlier than urban ones to begin with. Speeding is recorded in {share('Rural'):.1f}% of rural and "
           f"{share('Urban'):.1f}% of urban fatal crashes, so counts and severity tell different stories. The "
           "subquery SELECT DISTINCT ST_CASE keeps one row per speeding crash, so the LEFT JOIN keeps every crash "
           "exactly once; COUNT(*) counts crashes and AVG(FATALS) gives deaths per crash. "
           "“No speeding recorded” includes unknown status.")
    return head, why


def insight_view(res):
    c = {n: _col(res, n) for n in ("age_group", "people", "deaths", "pct_died")}
    rows = res["rows"]
    people, deaths = sum(r[c["people"]] for r in rows), sum(r[c["deaths"]] for r in rows)
    by = {r[c["age_group"]]: r for r in rows}
    largest = max(rows, key=lambda r: r[c["people"]])
    worst = max(rows, key=lambda r: r[c["pct_died"]])
    young = by.get("00-15")
    head = (f"The death rate climbs with age: <b>{young[c['pct_died']]}%</b> of child occupants died vs "
            f"<b>{worst[c['pct_died']]}%</b> of those {worst[c['age_group']]}." if young else "")
    why = (f"The largest group ({largest[c['age_group']]}, {largest[c['people']]:,} occupants) is not the deadliest. "
           f"Occupants aged {worst[c['age_group']]} are {100 * worst[c['people']] / people:.1f}% of occupants but "
           f"{100 * worst[c['deaths']] / deaths:.1f}% of deaths, so counting tells you who is in the data and the "
           "rate tells you what happened to them. The view v_occupant defines “died” (INJ_SEV = 4) and "
           "“occupant” (VEH_NO > 0) once, so every query that reads it uses the same definition. Everyone here was "
           "already in a fatal crash: this is survival given a crash, not the risk of driving.")
    return head, why


def insight_cte(res):
    c = {n: _col(res, n) for n in ("DAY_WEEK", "HOUR", "deaths", "hour_rank")}
    rows = res["rows"]
    hours = [r[c["HOUR"]] for r in rows]
    common = max(set(hours), key=hours.count)
    others = [r for r in rows if r[c["HOUR"]] != common]
    worst = max(rows, key=lambda r: r[c["deaths"]])
    midweek = [r[c["deaths"]] for r in rows if 2 <= r[c["DAY_WEEK"]] <= 5]
    head = (f"<b>{hour_name(common)}</b> is the deadliest hour for pedestrians on "
            f"{hours.count(common)} of 7 days"
            + (" (" + ", ".join(f"{hour_name(r[c['HOUR']])} on {DAYS[r[c['DAY_WEEK']] - 1]}" for r in others) + ")"
               if others else "")
            + f"; the worst is {DAYS[worst[c['DAY_WEEK']] - 1]} {hour_name(worst[c['HOUR']])} "
              f"with <b>{worst[c['deaths']]}</b> deaths.")
    avg = sum(midweek) / len(midweek)
    fri = next((r for r in rows if r[c["DAY_WEEK"]] == 6), None)
    why = (f"The peak is in the evening on every day, and it is highest at the weekend: "
           f"{DAYS[worst[c['DAY_WEEK']] - 1]}'s peak is {100 * (worst[c['deaths']] / avg - 1):.0f}% above the "
           f"Monday–Thursday average ({avg:.0f})"
           + (f" and Friday's {100 * (fri[c['deaths']] / avg - 1):.0f}% above it" if fri and fri is not worst else "")
           + ". That tells a city when to focus lighting, crossing safety and enforcement. The CTE ped_hour counts deaths once "
           "per day and hour; RANK() OVER (PARTITION BY DAY_WEEK ...) ranks the hours within each day; and because "
           "a window result can't go in the WHERE of the same SELECT, the rank lives in a second CTE before "
           "WHERE hour_rank = 1.")
    return head, why


PAGES = [
    {
        "id": "index", "tab": "Indexing", "code": "Q31", "member": "Ryan",
        "coverage": ["index"],
        "techniques": "Composite index · covering index lookup · EXPLAIN ANALYZE · IGNORE INDEX · 3-table JOIN",
        "question": "When during the week are pedestrians killed, and how much work does an index save?",
        "show": [("schema/indexes.sql", r"idx_person_type_severity"),
                 ("queries/q31_pedestrian_deaths_index.sql", 2)],
        "run": ("queries/q31_pedestrian_deaths_index.sql", 0),
        # app.py times `run` under EXPLAIN ANALYZE with and without this index
        "index": {"hide": "FROM person p", "name": "idx_person_type_severity", "table": "person"},
        "insight": insight_index,
        "visuals": [
            {"id": "q31_index_work", "title": "Work Done by MySQL With and Without the Index",
             "caption": "Live EXPLAIN ANALYZE of the same query, once with IGNORE INDEX."},
            {"id": "q31_hourly", "title": "Pedestrian Deaths by Hour of Day, 2024",
             "caption": "All days of the week added together; 6 pm to 6 am highlighted."},
        ],
    },
    {
        "id": "subquery", "tab": "Subquery", "code": "M08", "member": "Tzu Yang",
        "coverage": ["subquery"],
        "techniques": "Derived-table subquery · LEFT JOIN · conditional IF · GROUP BY",
        "question": "How do fatal-crash counts and deaths per crash differ by speeding status in rural and urban areas?",
        "show": [("queries/m08_speeding_crash_severity.sql", 0)],
        "run": ("queries/m08_speeding_crash_severity.sql", 0),
        "insight": insight_subquery,
        "visuals": [
            {"id": "m08_severity", "title": "Deaths per Fatal Crash by Area and Speeding Status, 2024",
             "caption": "Severity: average deaths per fatal crash (4 decimal places)."},
            {"id": "m08_counts", "title": "Fatal Crashes by Area and Speeding Status, 2024",
             "caption": "Volume: total fatal crashes in each area, split by speeding status."},
        ],
    },
    {
        "id": "cte", "tab": "CTE + Window", "code": "Q13", "member": "Jue",
        "coverage": ["cte", "window"],
        "techniques": "Two CTEs · RANK() OVER (PARTITION BY ...) · 3-table JOIN · GROUP BY",
        "question": "On each day of the week, which hour has the most pedestrian deaths?",
        "show": [("queries/13_pedestrian_deadliest_hour.sql", 0)],
        "run": ("queries/13_pedestrian_deadliest_hour.sql", 0),
        # the heatmap needs every day/hour cell: the ped_hour CTE on its own
        "cte_cells": "ped_hour",
        "insight": insight_cte,
        "visuals": [
            {"id": "q13_heatmap", "title": "Pedestrian Deaths by Day of Week and Hour, 2024",
             "caption": "Every cell of the ped_hour CTE; outlined: each day's rank-1 hour.", "wide": True},
            {"id": "q13_deadliest", "title": "Deadliest Hour for Pedestrians by Day of Week, 2024",
             "caption": "The query result: hour_rank = 1 for each day."},
        ],
    },
    {
        "id": "view", "tab": "View", "code": "Q12", "member": "Saida",
        "coverage": ["view"],
        "techniques": "CREATE OR REPLACE VIEW · CASE age bands · AVG of a true/false test",
        "question": "Does an occupant's age change their chance of surviving a crash?",
        "show": [("queries/saida_q12_advanced_view_age_survival.sql", 0),
                 ("queries/saida_q12_advanced_view_age_survival.sql", 1)],
        "run": ("queries/saida_q12_advanced_view_age_survival.sql", 1),
        "insight": insight_view,
        "visuals": [
            {"id": "q12_people", "title": "Who Is in the Data: Occupants by Age Group",
             "caption": "How many vehicle occupants are in each age band."},
            {"id": "q12_rate", "title": "What Happened to Them: Death Rate by Age Group",
             "caption": "Share of the occupants in each age band who died."},
        ],
    },
]
