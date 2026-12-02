-- ============================================================================
-- File: sql/schema/views.sql   (run AFTER sql/load/*.sql)
-- Author: Ryan Williams
-- Purpose: saved views that queries and the dashboard can reuse.
--
-- v_crash_facts: one row per fatal crash (36,297 rows) with the date,
-- place and conditions already decoded, plus yes/no flags for the risk
-- factors we keep asking about (1 = yes, 0 = no). The flags come from
-- the vehicle and person tables, so without the view every query would
-- repeat the same EXISTS subqueries.
--
-- A view stores the query, not the data: every SELECT on it runs the
-- query again on the current tables, so it can never go stale. Reading
-- the whole view takes well under a second.
--
-- Run (safe to re-run, CREATE OR REPLACE):
--   mysql -u root -p < sql/schema/views.sql
-- ============================================================================

USE fars;

CREATE OR REPLACE VIEW v_crash_facts AS
SELECT
  a.ST_CASE,
  a.STATE,
  st.label                                   AS state_name,
  a.MONTH,
  a.DAY,
  c.DAY_WEEK,                                -- 1 = Sunday ... 7 = Saturday
  a.HOUR,                                    -- 99 = unknown
  a.RUR_URB,                                 -- 1 = rural, 2 = urban
  a.LGT_COND,
  a.WEATHER,
  a.LATITUDE,
  a.LONGITUD,
  a.FATALS,
  CASE WHEN a.LGT_COND IN (2, 3, 6)          -- dark: not lighted, lighted, unknown
       THEN 1 ELSE 0 END                     AS is_dark,
  CASE WHEN EXISTS (SELECT 1 FROM vehicle v
                    WHERE v.ST_CASE = a.ST_CASE
                      AND v.DR_DRINK = 1)
       THEN 1 ELSE 0 END                     AS drinking_driver,
  CASE WHEN EXISTS (SELECT 1 FROM vehicle v
                    WHERE v.ST_CASE = a.ST_CASE
                      AND v.SPEEDREL IN (2, 3, 4, 5))
       THEN 1 ELSE 0 END                     AS speeding,
  CASE WHEN EXISTS (SELECT 1 FROM vehicle v
                    WHERE v.ST_CASE = a.ST_CASE
                      AND v.HIT_RUN = 1)
       THEN 1 ELSE 0 END                     AS hit_and_run,
  CASE WHEN EXISTS (SELECT 1 FROM person p
                    WHERE p.ST_CASE = a.ST_CASE
                      AND p.PER_TYP IN (5, 6, 7)   -- pedestrian, bicyclist, other cyclist
                      AND p.INJ_SEV = 4)
       THEN 1 ELSE 0 END                     AS nonmotorist_killed,
  CASE WHEN EXISTS (SELECT 1 FROM person p
                    JOIN crash_unit cu
                      ON cu.ST_CASE = p.ST_CASE
                     AND cu.VEH_NO  = p.VEH_NO
                    WHERE p.ST_CASE = a.ST_CASE
                      AND p.PER_TYP IN (1, 2)
                      AND cu.BODY_TYP BETWEEN 1 AND 49
                      AND p.REST_USE = 20
                      AND p.INJ_SEV = 4)
       THEN 1 ELSE 0 END                     AS unbelted_death
FROM accident a
JOIN calendar c
  ON c.YEAR  = a.YEAR
 AND c.MONTH = a.MONTH
 AND c.DAY   = a.DAY
JOIN code_labels st
  ON st.`column` = 'STATE'
 AND st.code     = CAST(a.STATE AS CHAR);
