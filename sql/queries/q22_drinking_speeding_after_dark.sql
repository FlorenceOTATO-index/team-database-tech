-- ======================================================================
-- Q22 (advanced, view): How often do drinking and speeding show up
-- together in fatal crashes, and is that combination more common after
-- dark?
-- Author: Ryan Williams
-- Technique: querying a saved VIEW (v_crash_facts), CASE, GROUP BY,
-- conditional aggregation (AVG of a yes/no test = a percentage).
--
-- Run sql/schema/views.sql first. v_crash_facts has one row per crash
-- and already turns the vehicle rows into yes/no flags (1 = yes, 0 = no):
--  * drinking_driver: any driver police-reported as drinking (DR_DRINK)
--  * speeding: any vehicle speed-related (SPEEDREL 2-5)
--  * is_dark: LGT_COND 2/3/6 (dark, lit or unlit)
-- Without the view, this query would need two EXISTS subqueries on
-- vehicle for every crash. With it, the query reads like a one-table
-- GROUP BY, and every query that uses the view defines the flags the
-- same way.
--
-- LGT_COND 1 = daylight. Dawn/dusk (4, 5) and unknown light (7-9) are
-- left out so the two groups are clean.
--
-- Both flags are per crash, so "drinking and speeding" means the crash
-- had a drinking driver and a speeding vehicle. They are usually the
-- same vehicle, but in a multi-vehicle crash they don't have to be.
-- ======================================================================

USE fars;

SELECT
  CASE WHEN is_dark = 1 THEN 'Dark' ELSE 'Daylight' END       AS light,
  COUNT(*)                                                    AS crashes,
  ROUND(100 * AVG(drinking_driver = 1), 1)                    AS pct_drinking,
  ROUND(100 * AVG(speeding = 1), 1)                           AS pct_speeding,
  SUM(drinking_driver = 1 AND speeding = 1)                   AS drinking_and_speeding,
  ROUND(100 * AVG(drinking_driver = 1 AND speeding = 1), 1)   AS pct_both
FROM v_crash_facts
WHERE LGT_COND IN (1, 2, 3, 6)
GROUP BY is_dark
ORDER BY is_dark;
