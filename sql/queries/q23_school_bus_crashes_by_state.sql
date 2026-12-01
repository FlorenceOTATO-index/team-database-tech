-- ======================================================================
-- Q23 (basic): Which states have the highest share of fatal crashes
-- involving a school bus?
-- Author: Jue Wang
-- Technique: lookup JOIN, GROUP BY, HAVING, conditional aggregation,
-- ORDER BY, and LIMIT.
--
-- SCH_BUS = 1 means the crash was identified as school-bus related.
-- States with fewer than 100 fatal crashes are excluded so a very small
-- denominator does not dominate the percentage comparison.
-- ======================================================================

USE fars;

SELECT
  st.label AS state,
  COUNT(*) AS fatal_crashes,
  SUM(a.SCH_BUS = 1) AS school_bus_crashes,
  ROUND(100.0 * AVG(a.SCH_BUS = 1), 2) AS pct_school_bus_crashes
FROM accident a
JOIN code_labels st
  ON st.`column` = 'STATE'
 AND st.code = CAST(a.STATE AS CHAR)
GROUP BY st.label
HAVING COUNT(*) >= 100
ORDER BY pct_school_bus_crashes DESC, school_bus_crashes DESC
LIMIT 10;
