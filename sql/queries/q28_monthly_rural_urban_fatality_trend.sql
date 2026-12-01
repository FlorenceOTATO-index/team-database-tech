-- ======================================================================
-- Q28 (advanced): How does the fatality burden per crash change from month
-- to month in rural versus urban areas?
-- Author: Jue Wang
-- Technique: CTEs, CASE classification, aggregate calculations, LAG()
-- OVER, and a partitioned SUM() window.
--
-- FATALS is summed at the crash level, then divided by crash count. LAG
-- compares each month's deaths-per-crash value with the previous month in
-- the same rural/urban area; January has no previous month and is NULL.
-- ======================================================================

USE fars;

WITH monthly AS (
  SELECT
    CASE WHEN RUR_URB = 1 THEN 'Rural' ELSE 'Urban' END AS area,
    MONTH AS crash_month,
    COUNT(*) AS fatal_crashes,
    SUM(FATALS) AS deaths
  FROM accident
  WHERE RUR_URB IN (1, 2)
  GROUP BY RUR_URB, MONTH
),
trend AS (
  SELECT
    area,
    crash_month,
    fatal_crashes,
    deaths,
    deaths * 1.0 / fatal_crashes AS deaths_per_crash,
    LAG(deaths * 1.0 / fatal_crashes) OVER (
      PARTITION BY area
      ORDER BY crash_month
    ) AS previous_deaths_per_crash,
    SUM(deaths) OVER (PARTITION BY area) AS annual_deaths
  FROM monthly
)
SELECT
  area,
  crash_month,
  fatal_crashes,
  deaths,
  ROUND(deaths_per_crash, 3) AS deaths_per_crash,
  ROUND(deaths_per_crash - previous_deaths_per_crash, 3)
    AS change_vs_previous_month,
  annual_deaths
FROM trend
ORDER BY area, crash_month;
