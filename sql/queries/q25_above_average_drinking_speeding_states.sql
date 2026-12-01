-- ======================================================================
-- Q25 (advanced): Which states have an above-average share of fatal
-- crashes involving both a drinking driver and speeding?
-- Author: Jue Wang
-- Technique: saved VIEW, CTEs, scalar subqueries, conditional
-- aggregation, and a window function (DENSE_RANK).
--
-- Run sql/schema/views.sql before this query so v_crash_facts exists.
-- v_crash_facts has one row per crash and already prevents vehicle-level
-- joins from counting the same crash more than once. States with fewer than
-- 100 crashes are excluded before the comparison so the baseline is based
-- on states with a reasonable number of observations.
-- ======================================================================

USE fars;

WITH state_rates AS (
  SELECT
    state_name,
    COUNT(*) AS fatal_crashes,
    SUM(drinking_driver AND speeding) AS drinking_speeding_crashes
  FROM v_crash_facts
  GROUP BY state_name
  HAVING COUNT(*) >= 100
),
ranked AS (
  SELECT
    state_name,
    fatal_crashes,
    drinking_speeding_crashes,
    100.0 * drinking_speeding_crashes / fatal_crashes AS combo_pct,
    DENSE_RANK() OVER (
      ORDER BY drinking_speeding_crashes / fatal_crashes DESC
    ) AS rate_rank
  FROM state_rates
)
SELECT
  state_name AS state,
  fatal_crashes,
  drinking_speeding_crashes,
  ROUND(combo_pct, 1) AS pct_drinking_and_speeding,
  rate_rank,
  (
    SELECT ROUND(
      100.0 * SUM(drinking_speeding_crashes) / SUM(fatal_crashes),
      1
    )
    FROM state_rates
  ) AS comparison_average_pct
FROM ranked
WHERE combo_pct > (
  SELECT 100.0 * SUM(drinking_speeding_crashes) / SUM(fatal_crashes)
  FROM state_rates
)
ORDER BY combo_pct DESC, state_name;
