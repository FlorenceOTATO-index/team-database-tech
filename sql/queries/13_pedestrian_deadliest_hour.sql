-- ======================================================================
-- Q13 (advanced, CTE + window function): On each day of the week, which
-- hour has the most pedestrian deaths?
-- Author: Jue Wang
-- Technique: two CTEs, RANK() OVER (PARTITION BY ...), 3-table JOIN
--
-- Why a CTE: ped_hour counts pedestrian deaths once for every day and hour.
-- ranked then adds RANK() to those rows. A window function's result can't
-- be used in the WHERE of the same SELECT, so the rank is computed in its
-- own CTE and filtered in the final SELECT.
--
-- Why a window function: RANK() OVER (PARTITION BY DAY_WEEK ORDER BY deaths
-- DESC) restarts the ranking for each day, so every day gets its own rank 1
-- without collapsing the hourly rows. Ties would share rank 1.
--
-- Same filter as Ryan's q31 (PER_TYP = 5 pedestrian, INJ_SEV = 4 fatal),
-- so idx_person_type_severity speeds this query up too. HOUR 99 (unknown)
-- is left out.
--
-- Result: 8 pm is the deadliest hour on six days and 9 pm on Tuesday.
-- The worst is Saturday 8 pm (122 deaths), then Friday 8 pm (116).
-- ======================================================================

USE fars;

WITH ped_hour AS (
  SELECT c.DAY_WEEK, a.HOUR, COUNT(*) AS deaths
  FROM person p
  JOIN accident a ON a.ST_CASE = p.ST_CASE
  JOIN calendar c ON c.YEAR = a.YEAR
   AND c.MONTH = a.MONTH AND c.DAY = a.DAY
  WHERE p.PER_TYP = 5 AND p.INJ_SEV = 4
    AND a.HOUR < 24
  GROUP BY c.DAY_WEEK, a.HOUR
),
ranked AS (
  SELECT DAY_WEEK, HOUR, deaths,
         RANK() OVER (PARTITION BY DAY_WEEK
                      ORDER BY deaths DESC) AS hour_rank
  FROM ped_hour
)
SELECT DAY_WEEK, HOUR, deaths, hour_rank
FROM ranked
WHERE hour_rank = 1
ORDER BY DAY_WEEK;
