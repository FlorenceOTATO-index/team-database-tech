-- M01 (basic): Rural/urban fatal crashes by in-transport vehicle count.
-- Author: Tzu-Yang Huang (Matt), with AI assistance.
-- Methods: SELECT, CASE, GROUP BY, COUNT, SUM and AVG.
-- Unit: one fatal crash. Unknown area/type remains an explicit group.
-- The mean uses only non-NULL FATALS; its valid and missing counts are shown.
-- These are fatalities per fatal crash, not a per-trip death probability.

SELECT
  CASE WHEN a.RUR_URB IN (1,2) THEN a.RUR_URB ELSE 0 END AS area_code,
  CASE a.RUR_URB WHEN 1 THEN 'Rural' WHEN 2 THEN 'Urban'
       ELSE 'Unknown area' END AS area_label,
  CASE WHEN a.VE_FORMS = 1 THEN 1
       WHEN a.VE_FORMS >= 2 THEN 2 ELSE 3 END AS crash_type_order,
  CASE WHEN a.VE_FORMS = 1 THEN 'One vehicle'
       WHEN a.VE_FORMS >= 2 THEN 'Multiple vehicles'
       ELSE 'Unknown vehicle count' END AS crash_type,
  COUNT(*) AS fatal_crashes,
  SUM(a.FATALS) AS fatalities,
  COUNT(a.FATALS) AS crashes_known_fatalities,
  ROUND(AVG(a.FATALS), 4) AS mean_fatalities_per_crash,
  COUNT(*) - COUNT(a.FATALS) AS crashes_missing_fatalities
FROM accident a
WHERE 1=1 /* MATT_FILTER */
GROUP BY area_code, area_label, crash_type_order, crash_type
ORDER BY area_code, crash_type_order;
