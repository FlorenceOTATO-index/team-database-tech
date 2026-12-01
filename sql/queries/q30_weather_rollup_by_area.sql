-- ======================================================================
-- Q30 (advanced): How do fatal crashes and deaths break down by rural or
-- urban area and known weather condition, including subtotals and a total?
-- Author: Jue Wang
-- Technique: CTE, lookup JOIN, GROUP BY WITH ROLLUP, GROUPING(), and a
-- window function over grouped results.
--
-- WITH ROLLUP adds an area subtotal for each rural/urban group and one
-- grand-total row. The window expression divides each detail row by its
-- area's subtotal, while GROUPING() labels subtotal rows instead of leaving
-- their grouping columns NULL.
-- ======================================================================

USE fars;

WITH crash_groups AS (
  SELECT
    area.label AS area,
    weather.label AS weather,
    a.FATALS
  FROM accident a
  JOIN code_labels area
    ON area.`column` = 'RUR_URB'
   AND area.code = CAST(a.RUR_URB AS CHAR)
  JOIN code_labels weather
    ON weather.`column` = 'WEATHER'
   AND weather.code = CAST(a.WEATHER AS CHAR)
  WHERE a.RUR_URB IN (1, 2)
    AND a.WEATHER NOT IN (98, 99)
)
SELECT
  IF(GROUPING(area) = 1, 'All areas', area) AS area,
  IF(GROUPING(weather) = 1, 'All known weather', weather) AS weather,
  COUNT(*) AS fatal_crashes,
  SUM(FATALS) AS deaths,
  ROUND(
    100.0 * COUNT(*)
    / MAX(COUNT(*)) OVER (PARTITION BY GROUPING(area), area),
    1
  ) AS pct_of_area_crashes
FROM crash_groups
GROUP BY area, weather WITH ROLLUP
ORDER BY GROUPING(area), area, GROUPING(weather), fatal_crashes DESC;
