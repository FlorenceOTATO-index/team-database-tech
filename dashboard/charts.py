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
}


# ---------------------------------------------------------------- query types
# The rubric grades the *coverage* of the queries we present: subqueries,
# CTEs, window functions, views, indexing... Every Overview chart and every
# query tab (query_pages.py) is tagged with the techniques it is the team's
# example of, and check.py fails if any of these six is missing.
QUERY_TYPES = {
    "basic": ("Basic SQL", "SELECT, WHERE, JOIN, GROUP BY"),
    "subquery": ("Subquery", "a query inside another query"),
    "cte": ("CTE", "WITH: the query built as named steps"),
    "window": ("Window function", "OVER (...): rank or compare rows without collapsing them"),
    "view": ("View", "a saved query used like a table"),
    "index": ("Indexing", "a sorted lookup structure that makes a filter fast"),
}
REQUIRED_TYPES = ["basic", "subquery", "cte", "window", "view", "index"]

# chart id -> (query type, the techniques it uses, shown next to the type tag)
CHART_TYPES = {
    "kpis": ("view", "v_crash_facts · scalar subquery"),
    "map": ("view", "v_crash_facts · EXISTS flags"),
    "pedindex": ("index", "Covering index · EXPLAIN ANALYZE · 3-table JOIN"),
    "monthly": ("basic", "WHERE · GROUP BY · COUNT · SUM"),
    "vehstates": ("basic", "3-table JOIN · GROUP BY · LIMIT"),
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
    "vehstates": [
        ("Why basic SQL", "Counting vehicles per state is just a join and a GROUP BY: vehicle has one row per "
         "vehicle, the state is on accident, and the state's name is in code_labels."),
        ("How we built it", "vehicle joins accident on ST_CASE, then code_labels for the state name. GROUP BY "
         "state, ORDER BY the count descending, LIMIT 10."),
        ("Watch out", "Raw counts mostly follow population and miles driven, so big states lead. That's why the "
         "other charts use rates. Clicking a bar filters the whole dashboard to that state."),
    ],
}
