-- M05 (advanced): Reuse a view of same-vehicle speeding and rollover statuses.
-- Author: Tzu-Yang Huang (Matt), with AI assistance.
-- Run CREATE VIEW once; later run only the result SELECT (also used by Ryan).
-- The view reads only three core tables. STATE/RUR_URB/MONTH support filters.
-- Explicit fars is the source schema, since the 31-object workspace uses views.
-- Both statuses must be known/applicable; absent combinations have zero vehicles.

CREATE OR REPLACE SQL SECURITY INVOKER VIEW fars.v_matt_speeding_rollover AS
SELECT v.ST_CASE, v.VEH_NO, a.STATE, a.RUR_URB, a.MONTH,
  IF(a.VE_FORMS = 1, 'One vehicle', 'Multiple vehicles') AS crash_type,
  (v.SPEEDREL IN (2,3,4,5)) AS speeding_flag,
  (cu.ROLLOVER = 3) AS rollover_flag
FROM fars.accident a
JOIN fars.vehicle v ON v.ST_CASE = a.ST_CASE
JOIN fars.crash_unit cu ON cu.ST_CASE = v.ST_CASE AND cu.VEH_NO = v.VEH_NO
WHERE a.VE_FORMS >= 1 AND v.SPEEDREL IN (0,2,3,4,5)
  AND cu.ROLLOVER IN (0,3);

-- RESULT QUERY
SELECT crash_type, speeding_flag, rollover_flag, COUNT(*) AS vehicles
FROM fars.v_matt_speeding_rollover a
WHERE 1=1 /* MATT_FILTER */
GROUP BY crash_type, speeding_flag, rollover_flag
ORDER BY crash_type, speeding_flag, rollover_flag;
