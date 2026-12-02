-- ======================================================================
-- Q18 (advanced): When a pedestrian or cyclist is killed, how often does
-- the driver flee, and which state is worst in each region?
-- Author: Ryan Williams
-- Technique: subquery with IN, chained CTEs, per-crash flag with MAX(),
-- HAVING, window function DENSE_RANK() OVER (PARTITION BY region),
-- CASE to group states into regions, JOIN to code_labels.
--
-- Crashes counted: at least one pedestrian (PER_TYP 5), bicyclist (6) or
-- other pedalcyclist (7) died (INJ_SEV = 4). The IN subquery finds those
-- crashes.
-- Hit-and-run: any vehicle in the crash has HIT_RUN = 1. MAX(HIT_RUN = 1)
-- turns several vehicle rows into one yes/no per crash, so a crash is
-- never counted twice.
--
-- Regions are NHTSA's 10 regions. A CASE on the state code groups the
-- states, so the query reads only tables in our 31-relation core schema
-- (docs/schema/core-schema.md cuts the state_region lookup; the CASE holds
-- the same 51 state-to-region pairs). States with
-- fewer than 30 such crashes are dropped (HAVING) because a rate from a
-- handful of crashes swings wildly. DENSE_RANK restarts at 1 in every
-- region (PARTITION BY), and the outer query keeps each region's top 2.
-- For comparison, only about 7% of all fatal crashes are hit-and-runs.
-- ======================================================================

USE fars;

WITH nonmotorist_crashes AS (
  SELECT
    a.ST_CASE,
    a.STATE,
    MAX(v.HIT_RUN = 1)                          AS hit_and_run
  FROM accident a
  JOIN vehicle v
    ON v.ST_CASE = a.ST_CASE
  WHERE a.ST_CASE IN (SELECT ST_CASE
                      FROM person
                      WHERE PER_TYP IN (5, 6, 7)
                        AND INJ_SEV = 4)
  GROUP BY a.ST_CASE, a.STATE
),
by_state AS (
  SELECT
    CASE
      WHEN nc.STATE IN (9, 23, 25, 33, 44, 50)          THEN 1   -- New England
      WHEN nc.STATE IN (34, 36, 42)                     THEN 2   -- Eastern
      WHEN nc.STATE IN (10, 11, 21, 24, 37, 51, 54)     THEN 3   -- Mid-Atlantic
      WHEN nc.STATE IN (1, 12, 13, 45, 47)              THEN 4   -- Southeast
      WHEN nc.STATE IN (17, 18, 26, 27, 39, 55)         THEN 5   -- Great Lakes
      WHEN nc.STATE IN (22, 28, 35, 40, 48)             THEN 6   -- South Central
      WHEN nc.STATE IN (5, 19, 20, 29, 31)              THEN 7   -- Central
      WHEN nc.STATE IN (8, 32, 38, 46, 49, 56)          THEN 8   -- Rocky Mountain
      WHEN nc.STATE IN (4, 6, 15)                       THEN 9   -- Western
      WHEN nc.STATE IN (2, 16, 30, 41, 53)              THEN 10  -- Northwest
    END                                         AS A_REGION,
    nc.STATE,
    COUNT(*)                                    AS crashes,
    SUM(nc.hit_and_run)                         AS hit_and_runs,
    ROUND(100 * AVG(nc.hit_and_run), 1)         AS pct_hit_and_run
  FROM nonmotorist_crashes nc
  GROUP BY A_REGION, nc.STATE
  HAVING COUNT(*) >= 30
),
ranked AS (
  SELECT
    by_state.*,
    DENSE_RANK() OVER (PARTITION BY A_REGION
                       ORDER BY pct_hit_and_run DESC) AS rank_in_region
  FROM by_state
)
SELECT
  CONCAT(r.A_REGION, ' - ',
         ELT(r.A_REGION, 'New England', 'Eastern', 'Mid-Atlantic',
             'Southeast', 'Great Lakes', 'South Central', 'Central',
             'Rocky Mountain', 'Western', 'Northwest')) AS nhtsa_region,
  st.label                                      AS state,
  r.crashes,
  r.hit_and_runs,
  r.pct_hit_and_run,
  r.rank_in_region
FROM ranked r
JOIN code_labels st
  ON st.`column` = 'STATE'
 AND st.code     = CAST(r.STATE AS CHAR)
WHERE r.rank_in_region <= 2
ORDER BY r.A_REGION, r.rank_in_region;
