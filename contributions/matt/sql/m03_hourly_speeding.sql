-- M03 (advanced): Hourly speeding shares, ranks and adjacent-hour changes.
-- Author: Tzu-Yang Huang (Matt), with AI assistance.
-- Methods: CTEs, DENSE_RANK, LAG, conditional aggregation and scalar subquery.
-- Grain: in-transport vehicle. Known crash type and hour 0..23 are required.
-- Speeding uses SPEEDREL 2..5 over known codes 0,2,3,4,5 only.
-- Ranking/change needs 30 known vehicles; low samples stay visible.
-- Hourly changes require adjacent hours and never wrap across midnight.
-- All populations, exclusions and baselines derive from accident_scope.
-- This is descriptive within fatal crashes, not per-mile or causal risk.

WITH accident_scope AS (
  SELECT a.* FROM accident a WHERE 1=1 /* MATT_FILTER */
),
classified AS (
  SELECT CASE WHEN a.VE_FORMS = 1 THEN 1
              WHEN a.VE_FORMS >= 2 THEN 2 ELSE 3 END AS crash_type_order,
    a.HOUR, v.SPEEDREL
  FROM accident_scope a
  JOIN vehicle v ON v.ST_CASE = a.ST_CASE
),
coverage AS (
  SELECT crash_type_order,
    COUNT(*) AS stratum_total_vehicles,
    SUM(CASE WHEN HOUR BETWEEN 0 AND 23 THEN 0 ELSE 1 END)
      AS stratum_vehicles_excluded_hour
  FROM classified
  WHERE crash_type_order IN (1,2)
  GROUP BY crash_type_order
),
hourly AS (
  SELECT crash_type_order, HOUR AS crash_hour,
    COUNT(*) AS total_vehicles,
    SUM(CASE WHEN SPEEDREL IN (0,2,3,4,5) THEN 1 ELSE 0 END)
      AS vehicles_known_status,
    SUM(CASE WHEN SPEEDREL IN (2,3,4,5) THEN 1 ELSE 0 END)
      AS vehicles_speeding
  FROM classified
  WHERE crash_type_order IN (1,2) AND HOUR BETWEEN 0 AND 23
  GROUP BY crash_type_order, HOUR
),
rates AS (
  SELECT hourly.*,
    100.0 * CAST(vehicles_speeding AS DECIMAL(30,15)) / NULLIF(vehicles_known_status, 0) AS speeding_pct
  FROM hourly
),
ranked AS (
  SELECT rates.*,
    DENSE_RANK() OVER (
      PARTITION BY crash_type_order
      ORDER BY CASE WHEN vehicles_known_status >= 30 THEN 1 ELSE 0 END DESC,
               speeding_pct DESC
    ) AS candidate_rank,
    LAG(crash_hour) OVER (PARTITION BY crash_type_order ORDER BY crash_hour)
      AS previous_observed_hour,
    LAG(vehicles_known_status) OVER (PARTITION BY crash_type_order ORDER BY crash_hour)
      AS previous_known_status,
    LAG(speeding_pct) OVER (PARTITION BY crash_type_order ORDER BY crash_hour)
      AS previous_speeding_pct
  FROM rates
)
SELECT
  CASE r.crash_type_order WHEN 1 THEN 'One vehicle' ELSE 'Multiple vehicles' END
    AS crash_type,
  r.crash_hour,
  r.total_vehicles,
  r.vehicles_known_status,
  r.total_vehicles - r.vehicles_known_status AS vehicles_excluded_speeding_status,
  r.vehicles_speeding,
  ROUND(r.speeding_pct, 4) AS pct_vehicles_speeding,
  CASE WHEN r.vehicles_known_status >= 30 THEN r.candidate_rank ELSE NULL END
    AS speeding_rank_within_crash_type,
  r.previous_observed_hour,
  CASE WHEN r.crash_hour = r.previous_observed_hour + 1
             AND r.vehicles_known_status >= 30 AND r.previous_known_status >= 30
       THEN ROUND(r.speeding_pct - r.previous_speeding_pct, 4)
       ELSE NULL END AS change_from_previous_hour_pp,
  CASE WHEN r.vehicles_known_status >= 30 THEN 'OK' ELSE 'LOW_SAMPLE' END
    AS sample_status,
  30 AS minimum_rank_sample,
  c.stratum_total_vehicles,
  c.stratum_vehicles_excluded_hour,
  (SELECT COUNT(*) FROM classified WHERE crash_type_order = 3)
    AS vehicles_excluded_unknown_crash_type
FROM ranked r
JOIN coverage c ON c.crash_type_order = r.crash_type_order
ORDER BY r.crash_type_order, r.crash_hour;
