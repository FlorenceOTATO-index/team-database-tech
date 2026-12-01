-- M07 (advanced): Area/type/hour-band speeding with weighted subtotals.
-- Author: Tzu-Yang Huang (Matt), with AI assistance.
-- Methods: CTEs, GROUP BY WITH ROLLUP, GROUPING, conditional aggregation.
-- Grain: in-transport vehicle with known crash type, rural/urban area and hour.
-- Every rate divides that row's summed speeding count by summed known count.
-- Subtotals are never averages of detail rates. Plot detail flags 0/0/0 only.
-- Hierarchy: detail -> crash-type subtotal -> area subtotal -> grand total.
-- Unknown type, then area, then hour exclusions are disjoint and reported.
-- Unknown SPEEDREL remains in total counts but is excluded from rate counts.
-- Low sample rows stay visible. Zero denominators yield NULL rates.
-- All scope context uses accident_scope. Descriptive within fatal crashes.

WITH accident_scope AS (
  SELECT a.* FROM accident a WHERE 1=1 /* MATT_FILTER */
),
classified AS (
  SELECT
    CASE WHEN a.RUR_URB IN (1,2) THEN a.RUR_URB ELSE 0 END AS area_code,
    CASE WHEN a.VE_FORMS = 1 THEN 1
         WHEN a.VE_FORMS >= 2 THEN 2 ELSE 3 END AS crash_type_order,
    a.HOUR AS crash_hour,
    CASE WHEN a.HOUR BETWEEN 0 AND 23 THEN FLOOR(a.HOUR / 6) ELSE NULL END
      AS hour_band_order,
    CASE WHEN v.SPEEDREL IN (0,2,3,4,5) THEN 1 ELSE 0 END AS speeding_known,
    CASE WHEN v.SPEEDREL IN (2,3,4,5) THEN 1 ELSE 0 END AS speeding
  FROM accident_scope a
  JOIN vehicle v ON v.ST_CASE = a.ST_CASE
),
coverage AS (
  SELECT COUNT(*) AS scope_total_vehicles,
    COALESCE(SUM(CASE WHEN crash_type_order = 3 THEN 1 ELSE 0 END), 0)
      AS vehicles_excluded_unknown_crash_type,
    COALESCE(SUM(CASE WHEN crash_type_order IN (1,2) AND area_code = 0
                      THEN 1 ELSE 0 END), 0) AS vehicles_excluded_area,
    COALESCE(SUM(CASE WHEN crash_type_order IN (1,2) AND area_code IN (1,2)
                       AND (crash_hour IS NULL OR crash_hour NOT BETWEEN 0 AND 23)
                      THEN 1 ELSE 0 END), 0) AS vehicles_excluded_hour
  FROM classified
),
rolled AS (
  SELECT area_code, crash_type_order, hour_band_order,
    GROUPING(area_code) AS grouping_area,
    GROUPING(crash_type_order) AS grouping_crash_type,
    GROUPING(hour_band_order) AS grouping_hour_band,
    COUNT(*) AS total_vehicles,
    COALESCE(SUM(speeding_known), 0) AS vehicles_known_status,
    COALESCE(SUM(speeding), 0) AS vehicles_speeding
  FROM classified
  WHERE crash_type_order IN (1,2) AND area_code IN (1,2)
    AND crash_hour BETWEEN 0 AND 23
  GROUP BY area_code, crash_type_order, hour_band_order WITH ROLLUP
  HAVING COUNT(*) > 0
)
SELECT
  CASE WHEN r.grouping_area = 1 THEN 'GRAND_TOTAL'
       WHEN r.grouping_crash_type = 1 THEN 'AREA_SUBTOTAL'
       WHEN r.grouping_hour_band = 1 THEN 'CRASH_TYPE_SUBTOTAL'
       ELSE 'DETAIL' END AS row_level,
  r.grouping_area,
  r.grouping_crash_type,
  r.grouping_hour_band,
  r.area_code,
  CASE WHEN r.grouping_area = 1 THEN 'All areas'
       WHEN r.area_code = 1 THEN 'Rural' ELSE 'Urban' END AS area_label,
  r.crash_type_order,
  CASE WHEN r.grouping_crash_type = 1 THEN 'All crash types'
       WHEN r.crash_type_order = 1 THEN 'One vehicle' ELSE 'Multiple vehicles' END
    AS crash_type,
  r.hour_band_order,
  CASE WHEN r.grouping_hour_band = 1 THEN 'All hours'
       WHEN r.hour_band_order = 0 THEN '00-05'
       WHEN r.hour_band_order = 1 THEN '06-11'
       WHEN r.hour_band_order = 2 THEN '12-17'
       ELSE '18-23' END AS hour_band,
  r.total_vehicles,
  r.vehicles_known_status,
  r.total_vehicles - r.vehicles_known_status AS vehicles_excluded_speeding_status,
  r.vehicles_speeding,
  ROUND(100.0 * CAST(r.vehicles_speeding AS DECIMAL(30,15))
          / NULLIF(r.vehicles_known_status, 0), 4) AS pct_vehicles_speeding,
  CASE WHEN r.vehicles_known_status = 0 THEN 'NO_KNOWN_STATUS'
       WHEN r.vehicles_known_status < 30 THEN 'LOW_SAMPLE' ELSE 'OK' END AS sample_status,
  30 AS minimum_known_sample,
  c.scope_total_vehicles,
  c.vehicles_excluded_unknown_crash_type,
  c.vehicles_excluded_area,
  c.vehicles_excluded_hour
FROM rolled r
CROSS JOIN coverage c
ORDER BY r.grouping_area, r.area_code, r.grouping_crash_type,
         r.crash_type_order, r.grouping_hour_band, r.hour_band_order;
