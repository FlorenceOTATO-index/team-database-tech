"""SQL behind every dashboard chart.

Each chart runs one of the team's saved queries (sql/queries/), rewritten so
the dashboard's filters can be applied. `{f}` is replaced with the filter
clause for the accident table aliased `a`:

    a.MONTH BETWEEN %(m1)s AND %(m2)s [AND a.STATE = %(state)s] [AND a.RUR_URB = %(area)s]

Values are always passed as query parameters, never pasted into the SQL.
`state_filter: False` means the chart compares states, so the state filter
is not applied (the selected state is highlighted instead).

CHART_TYPES tags each chart with the query type it demonstrates and
TALKING_POINTS holds what its author says about it (both shown in the app).

Every chart query is written at the level of the course (JOINs, GROUP BY,
CASE, subqueries, CTEs, window functions, views, indexes).
"""

CHARTS = {
    # ---------------------------------------------------------------- overview
    "kpis": {
        "file": "views.sql (v_crash_facts)", "member": "Ryan",
        "sql": """
SELECT
  COUNT(*)                                   AS crashes,
  COALESCE(SUM(a.FATALS), 0)                 AS deaths,
  (SELECT COUNT(*)
   FROM person p
   JOIN accident a ON a.ST_CASE = p.ST_CASE
   WHERE {f})                                AS people,
  COALESCE(SUM(a.drinking_driver), 0)        AS drinking_crashes,
  COALESCE(SUM(a.nonmotorist_killed), 0)     AS nonmotorist_crashes
FROM v_crash_facts a
WHERE {f}""",
    },
    "map": {
        "file": "views.sql (v_crash_facts)", "member": "Ryan",
        "sql": """
SELECT
  ROUND(a.LATITUDE, 3)   AS lat,
  ROUND(a.LONGITUD, 3)   AS lon,
  a.drinking_driver      AS drinking,
  a.is_dark              AS dark,
  a.nonmotorist_killed   AS nonmotorist
FROM v_crash_facts a
WHERE {f}
  AND a.LATITUDE BETWEEN 15 AND 72
  AND a.LONGITUD BETWEEN -180 AND -60""",
    },
    "pedindex": {
        "file": "q31_pedestrian_deaths_index.sql", "member": "Ryan",
        # app.py runs this query under EXPLAIN ANALYZE twice: as is, and with the
        # index hidden (`hide` IGNORE INDEX (name)), and shows both timings.
        "index": {"hide": "FROM person p", "name": "idx_person_type_severity", "table": "person"},
        "sql": """
SELECT
  c.DAY_WEEK,
  a.HOUR,
  COUNT(*) AS pedestrian_deaths
FROM person p
JOIN accident a ON a.ST_CASE = p.ST_CASE
JOIN calendar c ON c.YEAR = a.YEAR AND c.MONTH = a.MONTH AND c.DAY = a.DAY
WHERE p.PER_TYP = 5
  AND p.INJ_SEV = 4
  AND a.HOUR < 24
  AND {f}
GROUP BY c.DAY_WEEK, a.HOUR
ORDER BY c.DAY_WEEK, a.HOUR""",
    },
    "monthly": {
        "file": "09_monthly_stats.sql", "member": "Jue",
        "sql": """
SELECT
  a.MONTH,
  COUNT(*)       AS crashes,
  SUM(a.FATALS)  AS deaths
FROM accident a
WHERE {f}
GROUP BY a.MONTH
ORDER BY a.MONTH""",
    },
    "vehstates": {
        "file": "saida_q2_basic.sql", "member": "Saida", "state_filter": False,
        "sql": """
SELECT
  a.STATE        AS state_code,
  st.label       AS state,
  COUNT(*)       AS vehicles
FROM vehicle v
JOIN accident a
  ON a.ST_CASE = v.ST_CASE
JOIN code_labels st
  ON st.`column` = 'STATE'
 AND st.code     = CAST(a.STATE AS CHAR)
WHERE {f}
GROUP BY a.STATE, st.label
ORDER BY vehicles DESC
LIMIT 10""",
    },
    # ---------------------------------------------------------------- risk
    "crashhours": {
        "file": "q05_fatal_crashes_by_time.sql", "member": "Tzu Yang",
        "sql": """
SELECT
  a.HOUR                                          AS crash_hour,
  hr.label                                        AS time_of_day,
  COUNT(*)                                        AS fatal_crashes,
  ROUND(100 * COUNT(*)
            / (SELECT COUNT(*) FROM accident a
                WHERE a.HOUR <> 99 AND {f}), 1)   AS pct_of_known_hour_crashes
FROM accident a
JOIN code_labels hr
  ON hr.`column` = 'HOUR'
 AND hr.code     = CAST(a.HOUR AS CHAR)
WHERE a.HOUR <> 99
  AND {f}
GROUP BY a.HOUR, hr.label
ORDER BY a.HOUR""",
    },
    "rollover": {
        "file": "q08_rollover_by_vehicle_count.sql", "member": "Tzu Yang",
        "sql": """
SELECT
  CASE
    WHEN a.VE_FORMS = 1 THEN 'One vehicle'
    ELSE 'Multiple vehicles'
  END AS crash_type,
  COUNT(*) AS vehicles_rollover_applicable,
  SUM(cu.ROLLOVER = 3) AS vehicles_rolled_over,
  ROUND(
    100.0 * SUM(cu.ROLLOVER = 3)
    / COUNT(*),
    1
  ) AS pct_vehicles_rolled_over
FROM accident a
JOIN vehicle v
  ON a.ST_CASE = v.ST_CASE
JOIN crash_unit cu
  ON v.ST_CASE = cu.ST_CASE
 AND v.VEH_NO = cu.VEH_NO
WHERE cu.ROLLOVER IN (0, 3)
  AND {f}
GROUP BY crash_type
ORDER BY MIN(a.VE_FORMS)""",
    },
    "seats": {
        "file": "saida_q08_advanced_window_seat_rank.sql", "member": "Saida",
        "sql": """
WITH seat_stats AS (
  SELECT
    o.seat_label,
    COUNT(*)      AS people,
    SUM(o.died)   AS deaths,
    AVG(o.died)   AS death_rate
  FROM v_occupant_safety o
  JOIN accident a
    ON a.ST_CASE = o.ST_CASE
  WHERE {f}
    AND o.seat_label IS NOT NULL
  GROUP BY o.seat_label
)
SELECT
  seat_label,
  people,
  deaths,
  ROUND(100 * death_rate, 1)               AS pct_died,
  RANK() OVER (ORDER BY death_rate DESC)   AS risk_rank
FROM seat_stats
WHERE people >= 30                                          -- skip seats with too few people
  AND people >= 0.005 * (SELECT SUM(people) FROM seat_stats) -- and rare spots like the truck bed
ORDER BY risk_rank""",
    },
    "weather": {
        "file": "11_weather_when_avg_death.sql", "member": "Jue",
        "sql": """
WITH w AS (
  SELECT a.WEATHER, COUNT(*) AS crashes, SUM(a.FATALS) AS deaths
  FROM accident a
  WHERE {f}
  GROUP BY a.WEATHER
)
SELECT
  l.label                                              AS weather,
  w.crashes,
  w.deaths,
  ROUND(w.deaths / w.crashes, 3)                       AS deaths_per_crash,
  ROUND((SELECT SUM(deaths) / SUM(crashes) FROM w), 3) AS overall_deaths_per_crash
FROM w
LEFT JOIN code_labels l
  ON l.`column` = 'WEATHER'
 AND l.code     = CAST(w.WEATHER AS CHAR)
WHERE w.WEATHER NOT IN (98, 99)
  AND w.crashes >= 20
ORDER BY deaths_per_crash DESC""",
    },
}


# Where each chart's SQL comes from (paths are relative to sql/), and how the
# dashboard version differs from the saved file. Shown in each chart's SQL panel.
SOURCES = {
    "kpis": (["schema/views.sql"],
             "Counts from the saved view v_crash_facts. Its 8,990 drinking-driver crashes match q01's national total."),
    "map": (["schema/views.sql"],
            "Coordinates and risk flags straight from the saved view v_crash_facts, with the dashboard filters applied."),
    "pedindex": (["queries/q31_pedestrian_deaths_index.sql", "schema/indexes.sql"],
                 "q31's first query with the dashboard filters added. The index comes from indexes.sql. "
                 "The timing bars run this exact query under EXPLAIN ANALYZE twice, once with IGNORE INDEX."),
    "monthly": (["queries/09_monthly_stats.sql"],
                "Same monthly crash counts as q09. Deaths are summed from accident directly, so each crash's deaths count once."),
    "vehstates": (["queries/saida_q2_basic.sql"],
                  "saida_q2 showing the top 10 states instead of the top 5."),
    "crashhours": (["queries/q05_fatal_crashes_by_time.sql"],
                   "q05 with the dashboard filters added, in both the main query and the subquery, "
                   "and sorted by hour for the chart instead of by count."),
    "rollover": (["queries/q08_rollover_by_vehicle_count.sql"],
                 "q08 exactly as saved, with the dashboard filters added."),
    "seats": (["queries/saida_q08_advanced_window_seat_rank.sql",
               "queries/saida_q07_advanced_view_occupant_safety.sql"],
              "saida_q08's RANK() over her view v_occupant_safety (built by saida_q07), joined to accident for "
              "the filters. Her file keeps seats with 500+ people; here a seat needs at least 30 people and "
              "0.5% of the occupants under the current filters, which keeps the same seats with no filters."),
    "weather": (["queries/11_weather_when_avg_death.sql"],
                "q11 showing every weather type with at least 20 crashes, with the average marked; "
                "the saved file lists only the ones above average."),
}


# ---------------------------------------------------------------- query types
# The rubric grades the *coverage* of the queries we present: subqueries,
# CTEs, window functions, views, indexing... Every chart is tagged with the
# one technique it is the team's example of, and check.py fails if any of
# these six is missing from the charts.
QUERY_TYPES = {
    "basic": ("Basic SQL", "SELECT, WHERE, JOIN, GROUP BY"),
    "subquery": ("Subquery", "a query inside another query"),
    "cte": ("CTE", "WITH: the query built as named steps"),
    "window": ("Window function", "OVER (...): rank or compare rows without collapsing them"),
    "view": ("View", "a saved query used like a table"),
    "index": ("Indexing", "a sorted lookup structure that makes a filter fast"),
    # not one of the six the charts must cover; used to tag Portfolio queries
    "other": ("Other advanced", "ROLLUP, set operations, UNION"),
}
REQUIRED_TYPES = ["basic", "subquery", "cte", "window", "view", "index"]

# chart id -> (query type, the techniques it uses, shown next to the type tag)
CHART_TYPES = {
    "kpis": ("view", "v_crash_facts · scalar subquery"),
    "map": ("view", "v_crash_facts · EXISTS flags"),
    "pedindex": ("index", "Covering index · EXPLAIN ANALYZE · 3-table JOIN"),
    "monthly": ("basic", "WHERE · GROUP BY · COUNT · SUM"),
    "vehstates": ("basic", "3-table JOIN · GROUP BY · LIMIT"),
    "crashhours": ("subquery", "Scalar subquery for a share · JOIN to code_labels"),
    "rollover": ("basic", "3-table JOIN · CASE · conditional SUM"),
    "seats": ("window", "RANK() OVER · CTE · reads a view"),
    "weather": ("cte", "CTE used twice · scalar subquery"),
}

# Our notes, shown at the top of each chart's SQL panel: why we picked this
# query type, how we built it, and anything to watch out for. Each member
# should read and edit the notes on their own charts.
TALKING_POINTS = {
    "map": [
        ("Why a view", "We kept needing the same yes/no facts about each crash: was a driver drinking, was it "
         "dark, was a pedestrian killed? Those live in vehicle and person, which have several rows per crash, so "
         "joining them straight to accident would repeat each crash once per vehicle or person."),
        ("How we built it", "v_crash_facts (sql/schema/views.sql) joins accident to calendar and code_labels, and "
         "each yes/no fact is a CASE WHEN EXISTS (...) THEN 1 ELSE 0 END column. That keeps one row per crash "
         "(36,297), so the map only has to select latitude, longitude and three flags."),
        ("Good to know", "A view saves the query, not the data, so it is always up to date. Jue's q25 and q26 "
         "use the same view."),
    ],
    "kpis": [
        ("Why a view", "The tiles read the same one-row-per-crash view as the map, so COUNT(*) is the number of "
         "crashes and SUM(drinking_driver) counts a crash once even if two of its drivers were drinking."),
        ("Why a subquery for people", "People come from person, which has several rows per crash. We count them "
         "in their own subquery so they don't multiply the crash rows in the main query."),
        ("Check", "The view's 8,990 drinking-driver crashes match q01's national total."),
    ],
    "pedindex": [
        ("Why an index", "A killed pedestrian is PER_TYP = 5 and INJ_SEV = 4, which is only 7,080 of the 88,326 "
         "rows in person. Without an index on those two columns, MySQL has to read through a whole table to find "
         "them."),
        ("How we built it", "We added idx_person_type_severity on person (PER_TYP, INJ_SEV) in "
         "sql/schema/indexes.sql. Both columns are = filters, so one index on the pair covers both. InnoDB also "
         "keeps the primary key (ST_CASE, VEH_NO, PER_NO) in every index, so MySQL gets ST_CASE for the join "
         "without opening the person rows; EXPLAIN calls that a covering index lookup. After that it's two joins "
         "(accident for the hour, calendar for the weekday) and a GROUP BY."),
        ("How we checked it", "The bars on the card run EXPLAIN ANALYZE on this query twice, once normally and once "
         "with IGNORE INDEX. With a state filter, both plans start from the state index (q21) instead, so the gap "
         "mostly goes away."),
        ("Trade-off", "Indexes take disk space and slow down inserts. FARS is loaded once and then only read, so "
         "it's worth it here."),
    ],
    "monthly": [
        ("Why basic SQL", "One table is enough: accident has one row per crash, and FATALS is the number of deaths "
         "in that crash. GROUP BY month with COUNT(*) and SUM(FATALS) answers the question."),
        ("How we built it", "WHERE applies the dashboard filters, GROUP BY a.MONTH gives one row per month, "
         "COUNT(*) counts crashes and SUM(a.FATALS) adds up the deaths."),
        ("Watch out", "If we joined to person first, SUM(FATALS) would add each crash's deaths once per person in "
         "it. Staying at one row per crash avoids that double count."),
    ],
    "weather": [
        ("Why a CTE", "We needed the per-weather totals twice: once as the rows we list, and once inside a "
         "subquery to get the overall deaths per crash. Naming them once as the CTE w means the GROUP BY is "
         "only written once, and both places read the same numbers."),
        ("How we built it", "w groups crashes by weather with COUNT(*) and SUM(FATALS). The main query adds "
         "the weather names from code_labels and divides deaths by crashes. (SELECT SUM(deaths) / SUM(crashes) "
         "FROM w) is the overall rate across all crashes, not an average of the weather rates, and it shows on "
         "every row so each weather type can be compared with it."),
        ("Data cleaning", "We drop codes 98 and 99 (not reported, unknown) and any weather with under 20 crashes, "
         "so a type with 3 crashes can't end up on top by luck."),
    ],
    "vehstates": [
        ("Why basic SQL", "Counting vehicles per state is just a join and a GROUP BY: vehicle has one row per "
         "vehicle, the state is on accident, and the state's name is in code_labels."),
        ("How we built it", "vehicle joins accident on ST_CASE, then code_labels for the state name. GROUP BY "
         "state, ORDER BY the count descending, LIMIT 10."),
        ("Watch out", "Raw counts mostly follow population and miles driven, so big states lead. That's why the "
         "other charts use rates. Clicking a bar filters the whole dashboard to that state."),
    ],
    "seats": [
        ("Why a window function", "We wanted each seat's death rate and its rank in the same result. GROUP BY "
         "turns the people into one row per seat, then RANK() OVER (ORDER BY death_rate DESC) numbers those rows "
         "without collapsing them."),
        ("How we built it", "The CTE seat_stats reads Saida's view v_occupant_safety (one row per occupant, with a "
         "seat label and a died flag), joined to accident for the filters, and gets people, deaths and AVG(died) "
         "for each seat. We only rank seats with at least 30 people and at least 0.5% of everyone in the result, "
         "so a rare spot like riding on the outside of the vehicle (66 people) can't top the list."),
        ("Why RANK", "RANK leaves a gap after a tie (1, 1, 3), DENSE_RANK doesn't (1, 1, 2), and ROW_NUMBER never "
         "ties. RANK is how you'd number a league table, so it fits here."),
    ],
    "crashhours": [
        ("Why a subquery", "We wanted each hour's share of all the crashes, not just its count. The total has to "
         "come from the whole table, while the main query is grouped by hour, so a scalar subquery works out "
         "that one total and every hour is divided by it."),
        ("How we built it", "accident joins code_labels to get a readable name for each hour, GROUP BY hour "
         "counts the crashes, and the subquery (SELECT COUNT(*) FROM accident ...) gives the total. Both use the "
         "same WHERE, so the shares add up to 100% under any filter."),
        ("Watch out", "HOUR 99 means unknown, so we leave it out of both the counts and the total. These are "
         "counts, not risk: more people drive at 5 pm than at 4 am, and FARS doesn't tell us how many."),
    ],
    "rollover": [
        ("Why basic SQL", "It's a straight join and group: each vehicle row joins its crash (for the number of "
         "vehicles) and its crash_unit row (for ROLLOVER), then we count per crash type."),
        ("How we built it", "Three tables: accident to vehicle on ST_CASE, then crash_unit on ST_CASE and VEH_NO. "
         "Joining on both keys matters, or every vehicle would match every unit in the crash. CASE sorts the "
         "crash into one or multiple vehicles, and SUM(cu.ROLLOVER = 3) counts rollovers because the test is 1 "
         "when true and 0 when false."),
        ("Data cleaning", "ROLLOVER 8 means not applicable (motorcycles, mopeds), so we keep only 0 and 3. FARS "
         "only has fatal crashes, so this compares vehicles that were already in a deadly crash."),
    ],
}
