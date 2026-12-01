-- M04 (advanced): Body types above their crash-type rollover baseline.
-- Author: Tzu-Yang Huang (Matt), with AI assistance.
-- Methods: CTEs, correlated scalar benchmark subquery, HAVING and JOIN.
-- Grain: in-transport vehicle. Rollover known/applicable means code 0 or 3.
-- Candidate BODY_TYP excludes NULL/98/99 and needs 30 applicable vehicles.
-- Baseline includes ALL applicable vehicles in the same crash type,
-- including unknown body types and the candidate itself. No speeding filter.
-- Exact integer count cross-products select above-baseline groups.
-- Display rates are rounded after higher-precision decimal division.
-- Body and rollover exclusions overlap and must not be added.
-- Other coded body categories can still include other/unknown subtypes.
-- All inputs use accident_scope. Descriptive association, not safety ratings.

WITH accident_scope AS (
  SELECT a.* FROM accident a WHERE 1=1 /* MATT_FILTER */
),
vehicle_facts AS (
  SELECT CASE WHEN a.VE_FORMS = 1 THEN 1
         WHEN a.VE_FORMS >= 2 THEN 2 ELSE 3 END AS crash_type_order,
    cu.ROLLOVER, cu.BODY_TYP,
    CASE WHEN cu.ROLLOVER IN (0,3) THEN 1 ELSE 0 END AS rollover_applicable,
    CASE WHEN cu.ROLLOVER = 3 THEN 1 ELSE 0 END AS rolled_over
  FROM accident_scope a
  JOIN vehicle v ON v.ST_CASE = a.ST_CASE
  LEFT JOIN crash_unit cu ON cu.ST_CASE = v.ST_CASE AND cu.VEH_NO = v.VEH_NO
),
by_body AS (
  SELECT crash_type_order, BODY_TYP,
    COUNT(*) AS total_vehicles,
    SUM(rollover_applicable) AS vehicles_rollover_applicable,
    SUM(rolled_over) AS vehicles_rolled_over,
    SUM(CASE WHEN ROLLOVER = 8 THEN 1 ELSE 0 END)
      AS vehicles_rollover_not_applicable
  FROM vehicle_facts
  WHERE crash_type_order IN (1,2)
    AND BODY_TYP IS NOT NULL AND BODY_TYP NOT IN (98,99)
  GROUP BY crash_type_order, BODY_TYP
  HAVING SUM(rollover_applicable) >= 30
),
compared AS (
  SELECT b.*,
    CAST(b.vehicles_rolled_over AS DECIMAL(30,15)) / NULLIF(b.vehicles_rollover_applicable, 0)
      AS rollover_rate,
    (SELECT CAST(SUM(base.rolled_over) AS DECIMAL(30,15))
                    / NULLIF(SUM(base.rollover_applicable), 0)
       FROM vehicle_facts base
       WHERE base.crash_type_order = b.crash_type_order) AS stratum_rollover_rate
  FROM by_body b
),
coverage AS (
  SELECT crash_type_order,
    COUNT(*) AS stratum_total_vehicles,
    SUM(rollover_applicable) AS stratum_vehicles_rollover_applicable,
    SUM(rolled_over) AS stratum_vehicles_rolled_over,
    SUM(CASE WHEN BODY_TYP IS NULL OR BODY_TYP IN (98,99) THEN 1 ELSE 0 END)
      AS stratum_vehicles_excluded_body_type
  FROM vehicle_facts
  WHERE crash_type_order IN (1,2)
  GROUP BY crash_type_order
)
SELECT
  CASE b.crash_type_order WHEN 1 THEN 'One vehicle' ELSE 'Multiple vehicles' END
    AS crash_type,
  b.BODY_TYP AS body_type_code,
  COALESCE(lbl.label, CAST(b.BODY_TYP AS CHAR)) AS body_type,
  b.total_vehicles,
  b.vehicles_rollover_applicable,
  b.total_vehicles - b.vehicles_rollover_applicable AS vehicles_excluded_rollover_status,
  b.vehicles_rollover_not_applicable,
  b.total_vehicles - b.vehicles_rollover_applicable - b.vehicles_rollover_not_applicable
    AS vehicles_rollover_missing_or_other,
  b.vehicles_rolled_over,
  ROUND(100.0 * b.rollover_rate, 4) AS pct_vehicles_rolled_over,
  ROUND(100.0 * b.stratum_rollover_rate, 4) AS stratum_rollover_pct,
  ROUND(100.0 * (b.rollover_rate - b.stratum_rollover_rate), 4)
    AS difference_from_stratum_pp,
  30 AS minimum_applicable_sample,
  c.stratum_total_vehicles,
  c.stratum_vehicles_rollover_applicable,
  c.stratum_vehicles_excluded_body_type,
  c.stratum_total_vehicles - c.stratum_vehicles_rollover_applicable
    AS stratum_vehicles_excluded_rollover_status,
  (SELECT COUNT(*) FROM vehicle_facts WHERE crash_type_order = 3)
    AS vehicles_excluded_unknown_crash_type,
  c.stratum_vehicles_rolled_over
FROM compared b
JOIN coverage c ON c.crash_type_order = b.crash_type_order
LEFT JOIN code_labels lbl
  ON lbl.`column` = 'BODY_TYP' AND lbl.code = CAST(b.BODY_TYP AS CHAR)
WHERE b.vehicles_rolled_over * c.stratum_vehicles_rollover_applicable
    > c.stratum_vehicles_rolled_over * b.vehicles_rollover_applicable
ORDER BY b.crash_type_order, difference_from_stratum_pp DESC, b.BODY_TYP;
