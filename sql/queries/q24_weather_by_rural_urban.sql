-- ======================================================================
-- Q24 (basic): How do known weather conditions differ between rural and
-- urban fatal crashes?
-- Author: Jue Wang
-- Technique: two lookup JOINs, WHERE filtering, GROUP BY, COUNT, SUM,
-- and ORDER BY.
--
-- Only rural (1) and urban (2) crashes are compared. Weather codes 98 and
-- 99 mean not reported or unknown, so they are excluded from the comparison.
-- Each row in accident is one fatal crash; FATALS is the number of people
-- killed in that crash.
-- ======================================================================

USE fars;

SELECT
  area.label AS area,
  weather.label AS weather,
  COUNT(*) AS fatal_crashes,
  SUM(a.FATALS) AS deaths
FROM accident a
JOIN code_labels area
  ON area.`column` = 'RUR_URB'
 AND area.code = CAST(a.RUR_URB AS CHAR)
JOIN code_labels weather
  ON weather.`column` = 'WEATHER'
 AND weather.code = CAST(a.WEATHER AS CHAR)
WHERE a.RUR_URB IN (1, 2)
  AND a.WEATHER NOT IN (98, 99)
GROUP BY area.label, weather.label
ORDER BY area.label, fatal_crashes DESC;
