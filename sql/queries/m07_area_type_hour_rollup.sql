-- M07 (advanced): Speeding shares with detail, subtotals and grand total.
-- Author: Tzu-Yang Huang (Matt), with AI assistance.
-- Methods: one CTE + WITH ROLLUP / GROUPING; 1 in a grouping flag means subtotal.
-- Every row divides its own counts; never average the detail percentages.
-- Only rural/urban, valid-hour, known-type and known-speeding vehicles enter.

WITH facts AS (
  SELECT a.RUR_URB AS area_code,
    IF(a.VE_FORMS = 1, 'One vehicle', 'Multiple vehicles') AS crash_type,
    FLOOR(a.HOUR / 6) AS hour_band,
    (v.SPEEDREL IN (2,3,4,5)) AS speeding
  FROM accident a
  JOIN vehicle v ON v.ST_CASE = a.ST_CASE
  WHERE a.RUR_URB IN (1,2) AND a.HOUR BETWEEN 0 AND 23
    AND a.VE_FORMS >= 1 AND v.SPEEDREL IN (0,2,3,4,5) /* MATT_FILTER */
)
SELECT area_code, crash_type, hour_band,
  GROUPING(area_code) AS grouping_area,
  GROUPING(crash_type) AS grouping_crash_type,
  GROUPING(hour_band) AS grouping_hour_band,
  COUNT(*) AS known_vehicles, SUM(speeding) AS speeding_vehicles,
  ROUND(CAST(100 * SUM(speeding) AS DECIMAL(30,10)) / NULLIF(COUNT(*), 0), 4) AS pct_speeding
FROM facts
GROUP BY area_code, crash_type, hour_band WITH ROLLUP
HAVING COUNT(*) > 0;
