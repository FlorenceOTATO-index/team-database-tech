-- M05 (advanced): Speeding and rollover on the SAME in-transport vehicle.
-- Author: Tzu-Yang Huang (Matt), with AI assistance.
-- Methods: CTEs, complete 2x2 grid, CROSS/LEFT JOIN and window SUM.
-- Both SPEEDREL 0,2,3,4,5 and ROLLOVER 0,3 are required for the joint grid.
-- Speeding-only, rollover-only and both-invalid exclusions are disjoint.
-- Cell shares use the both-valid crash-type population; conditional rollover
-- uses the both-valid vehicles with the same speeding flag.
-- Conditional values repeat in two cells: do not add repeated percentages.
-- Zero denominators return NULL and empty cells remain zero counts.
-- All inputs use accident_scope. Association within fatal crashes, not cause.

WITH accident_scope AS (
  SELECT a.* FROM accident a WHERE 1=1 /* MATT_FILTER */
),
vehicle_facts AS (
  SELECT CASE WHEN a.VE_FORMS = 1 THEN 1
         WHEN a.VE_FORMS >= 2 THEN 2 ELSE 3 END AS crash_type_order,
    CASE WHEN v.SPEEDREL IN (0,2,3,4,5) THEN 1 ELSE 0 END AS speeding_known,
    CASE WHEN v.SPEEDREL IN (2,3,4,5) THEN 1 ELSE 0 END AS speeding,
    CASE WHEN cu.ROLLOVER IN (0,3) THEN 1 ELSE 0 END AS rollover_applicable,
    CASE WHEN cu.ROLLOVER = 3 THEN 1 ELSE 0 END AS rolled_over
  FROM accident_scope a
  JOIN vehicle v ON v.ST_CASE = a.ST_CASE
  LEFT JOIN crash_unit cu ON cu.ST_CASE = v.ST_CASE AND cu.VEH_NO = v.VEH_NO
),
population AS (
  SELECT crash_type_order,
    COUNT(*) AS total_vehicles,
    SUM(CASE WHEN speeding_known = 1 AND rollover_applicable = 1 THEN 1 ELSE 0 END)
      AS vehicles_both_valid,
    SUM(CASE WHEN speeding_known = 0 AND rollover_applicable = 1 THEN 1 ELSE 0 END)
      AS excluded_speeding_only,
    SUM(CASE WHEN speeding_known = 1 AND rollover_applicable = 0 THEN 1 ELSE 0 END)
      AS excluded_rollover_only,
    SUM(CASE WHEN speeding_known = 0 AND rollover_applicable = 0 THEN 1 ELSE 0 END)
      AS excluded_both_statuses
  FROM vehicle_facts
  WHERE crash_type_order IN (1,2)
  GROUP BY crash_type_order
),
combinations AS (
  SELECT 0 AS speeding_flag, 0 AS rollover_flag
  UNION ALL SELECT 0, 1
  UNION ALL SELECT 1, 0
  UNION ALL SELECT 1, 1
),
observed AS (
  SELECT crash_type_order, speeding, rolled_over, COUNT(*) AS vehicles
  FROM vehicle_facts
  WHERE crash_type_order IN (1,2)
    AND speeding_known = 1 AND rollover_applicable = 1
  GROUP BY crash_type_order, speeding, rolled_over
),
cells AS (
  SELECT p.*, c.speeding_flag, c.rollover_flag,
    COALESCE(o.vehicles, 0) AS vehicles
  FROM population p
  CROSS JOIN combinations c
  LEFT JOIN observed o ON o.crash_type_order = p.crash_type_order
    AND o.speeding = c.speeding_flag AND o.rolled_over = c.rollover_flag
),
conditional AS (
  SELECT cells.*,
    SUM(vehicles) OVER (PARTITION BY crash_type_order, speeding_flag)
      AS vehicles_with_same_speeding_status,
    SUM(CASE WHEN rollover_flag = 1 THEN vehicles ELSE 0 END)
      OVER (PARTITION BY crash_type_order, speeding_flag)
      AS rollover_vehicles_with_same_speeding_status
  FROM cells
)
SELECT
  CASE crash_type_order WHEN 1 THEN 'One vehicle' ELSE 'Multiple vehicles' END
    AS crash_type,
  speeding_flag,
  rollover_flag,
  CASE WHEN speeding_flag = 1 AND rollover_flag = 1 THEN 'Speeding and rollover'
       WHEN speeding_flag = 1 THEN 'Speeding without rollover'
       WHEN rollover_flag = 1 THEN 'Rollover without speeding'
       ELSE 'Neither speeding nor rollover' END AS combination,
  vehicles,
  total_vehicles,
  vehicles_both_valid,
  total_vehicles - vehicles_both_valid AS vehicles_excluded_either_status,
  excluded_speeding_only,
  excluded_rollover_only,
  excluded_both_statuses,
  ROUND(100.0 * CAST(vehicles AS DECIMAL(30,15)) / NULLIF(vehicles_both_valid, 0), 4)
    AS pct_of_both_valid_vehicles,
  vehicles_with_same_speeding_status,
  rollover_vehicles_with_same_speeding_status,
  ROUND(100.0 * CAST(rollover_vehicles_with_same_speeding_status AS DECIMAL(30,15))
         / NULLIF(vehicles_with_same_speeding_status, 0), 4)
    AS pct_rollover_given_speeding_status,
  (SELECT COUNT(*) FROM vehicle_facts WHERE crash_type_order = 3)
    AS vehicles_excluded_unknown_crash_type
FROM conditional
ORDER BY crash_type_order, speeding_flag DESC, rollover_flag DESC;
