-- ======================================================================
-- Q27 (advanced): Within rural and urban areas, which states have the
-- largest share of fatal crashes involving a killed pedestrian?
-- Author: Jue Wang
-- Technique: correlated EXISTS subquery, CTEs, composite-key-aware
-- filtering, conditional aggregation, and DENSE_RANK() OVER.
--
-- EXISTS counts a crash once even if more than one pedestrian appears in
-- its person rows. States with fewer than 100 fatal crashes are excluded
-- before the within-area ranking.
-- ======================================================================

USE fars;

WITH state_area AS (
  SELECT
    st.label AS state,
    area.label AS area,
    COUNT(*) AS fatal_crashes,
    SUM(EXISTS (
      SELECT 1
      FROM person p
      WHERE p.ST_CASE = a.ST_CASE
        AND p.PER_TYP = 5
        AND p.INJ_SEV = 4
    )) AS killed_pedestrian_crashes
  FROM accident a
  JOIN code_labels st
    ON st.`column` = 'STATE'
   AND st.code = CAST(a.STATE AS CHAR)
  JOIN code_labels area
    ON area.`column` = 'RUR_URB'
   AND area.code = CAST(a.RUR_URB AS CHAR)
  WHERE a.RUR_URB IN (1, 2)
  GROUP BY st.label, area.label
  HAVING COUNT(*) >= 100
),
ranked AS (
  SELECT
    state,
    area,
    fatal_crashes,
    killed_pedestrian_crashes,
    100.0 * killed_pedestrian_crashes / fatal_crashes AS pedestrian_pct,
    DENSE_RANK() OVER (
      PARTITION BY area
      ORDER BY killed_pedestrian_crashes / fatal_crashes DESC
    ) AS area_rank
  FROM state_area
)
SELECT
  area,
  area_rank,
  state,
  fatal_crashes,
  killed_pedestrian_crashes,
  ROUND(pedestrian_pct, 1) AS pct_with_killed_pedestrian
FROM ranked
WHERE area_rank <= 5
ORDER BY area, area_rank, state;
