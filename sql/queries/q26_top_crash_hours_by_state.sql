-- ======================================================================
-- Q26 (advanced): Which three crash hours contribute the largest share of
-- fatal crashes in each state?
-- Author: Jue Wang
-- Technique: saved VIEW, CTEs, lookup JOIN, ROW_NUMBER() OVER, and a
-- partitioned SUM() window for each state's percentage.
--
-- Run sql/schema/views.sql before this query so v_crash_facts exists.
-- v_crash_facts is one row per crash. Unknown hours (99) are removed before
-- ranking, and ROW_NUMBER gives a deterministic top-three result per state.
-- ======================================================================

USE fars;

WITH hourly AS (
  SELECT
    f.state_name,
    f.HOUR AS crash_hour,
    h.label AS time_of_day,
    COUNT(*) AS fatal_crashes
  FROM v_crash_facts f
  JOIN code_labels h
    ON h.`column` = 'HOUR'
   AND h.code = CAST(f.HOUR AS CHAR)
  WHERE f.HOUR BETWEEN 0 AND 23
  GROUP BY f.state_name, f.HOUR, h.label
),
ranked AS (
  SELECT
    state_name,
    crash_hour,
    time_of_day,
    fatal_crashes,
    ROW_NUMBER() OVER (
      PARTITION BY state_name
      ORDER BY fatal_crashes DESC, crash_hour
    ) AS hour_rank,
    ROUND(
      100.0 * fatal_crashes
      / SUM(fatal_crashes) OVER (PARTITION BY state_name),
      1
    ) AS pct_of_state_crashes
  FROM hourly
)
SELECT
  state_name AS state,
  hour_rank,
  crash_hour,
  time_of_day,
  fatal_crashes,
  pct_of_state_crashes
FROM ranked
WHERE hour_rank <= 3
ORDER BY state_name, hour_rank;
