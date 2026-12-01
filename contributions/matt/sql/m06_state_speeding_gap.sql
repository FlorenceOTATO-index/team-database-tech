-- M06 (advanced): State speeding-share gaps versus a pooled benchmark.
-- Author: Tzu-Yang Huang (Matt), with AI assistance.
-- Methods: CTEs, conditional aggregation pivot, weighted baseline, DENSE_RANK.
-- Grain: in-transport vehicle, summarized by state and crash type.
-- Known SPEEDREL codes are 0,2,3,4,5; positive codes are 2,3,4,5.
-- All observed states remain. Rank needs 100 known vehicles in EACH type.
-- The benchmark pools counts, never state percentages. It is national only
-- when accident_scope is unfiltered; filters recompute every denominator.
-- Higher-precision rates drive ranks; display rates/gaps are rounded to 4.
-- These are status shares within fatal crashes, not per-trip risk or causes.

WITH accident_scope AS (
  SELECT a.* FROM accident a WHERE 1=1 /* MATT_FILTER */
),
classified AS (
  SELECT a.STATE,
    CASE WHEN a.VE_FORMS = 1 THEN 1
         WHEN a.VE_FORMS >= 2 THEN 2 ELSE 3 END AS crash_type_order,
    CASE WHEN v.SPEEDREL IN (0,2,3,4,5) THEN 1 ELSE 0 END AS speeding_known,
    CASE WHEN v.SPEEDREL IN (2,3,4,5) THEN 1 ELSE 0 END AS speeding
  FROM accident_scope a
  JOIN vehicle v ON v.ST_CASE = a.ST_CASE
),
by_state AS (
  SELECT STATE,
    SUM(CASE WHEN crash_type_order = 1 THEN 1 ELSE 0 END) AS one_total_vehicles,
    SUM(CASE WHEN crash_type_order = 1 THEN speeding_known ELSE 0 END)
      AS one_known_status,
    SUM(CASE WHEN crash_type_order = 1 THEN speeding ELSE 0 END) AS one_speeding,
    SUM(CASE WHEN crash_type_order = 2 THEN 1 ELSE 0 END) AS multi_total_vehicles,
    SUM(CASE WHEN crash_type_order = 2 THEN speeding_known ELSE 0 END)
      AS multi_known_status,
    SUM(CASE WHEN crash_type_order = 2 THEN speeding ELSE 0 END) AS multi_speeding
  FROM classified
  WHERE crash_type_order IN (1,2)
  GROUP BY STATE
),
scope_counts AS (
  SELECT
    COALESCE(SUM(CASE WHEN crash_type_order = 1 THEN speeding_known ELSE 0 END), 0)
      AS scope_one_known_status,
    COALESCE(SUM(CASE WHEN crash_type_order = 1 THEN speeding ELSE 0 END), 0)
      AS scope_one_speeding,
    COALESCE(SUM(CASE WHEN crash_type_order = 2 THEN speeding_known ELSE 0 END), 0)
      AS scope_multi_known_status,
    COALESCE(SUM(CASE WHEN crash_type_order = 2 THEN speeding ELSE 0 END), 0)
      AS scope_multi_speeding,
    COALESCE(SUM(CASE WHEN crash_type_order = 3 THEN 1 ELSE 0 END), 0)
      AS vehicles_excluded_unknown_crash_type
  FROM classified
),
scope_rates AS (
  SELECT scope_counts.*,
    100.0 * CAST(scope_one_speeding AS DECIMAL(30,15))
      / NULLIF(scope_one_known_status, 0) AS scope_one_rate,
    100.0 * CAST(scope_multi_speeding AS DECIMAL(30,15))
      / NULLIF(scope_multi_known_status, 0) AS scope_multi_rate
  FROM scope_counts
),
state_rates AS (
  SELECT by_state.*,
    100.0 * CAST(one_speeding AS DECIMAL(30,15))
      / NULLIF(one_known_status, 0) AS one_rate,
    100.0 * CAST(multi_speeding AS DECIMAL(30,15))
      / NULLIF(multi_known_status, 0) AS multi_rate
  FROM by_state
),
compared AS (
  SELECT s.*, p.*,
    s.one_rate - s.multi_rate AS raw_gap_pp,
    p.scope_one_rate - p.scope_multi_rate AS raw_scope_gap_pp,
    CASE WHEN s.STATE IS NULL OR s.STATE <= 0 THEN 'UNKNOWN_STATE'
         WHEN s.one_known_status >= 100 AND s.multi_known_status >= 100 THEN 'OK'
         ELSE 'LOW_SAMPLE' END AS sample_status
  FROM state_rates s
  CROSS JOIN scope_rates p
),
ranked AS (
  SELECT compared.*,
    DENSE_RANK() OVER (
      ORDER BY CASE WHEN sample_status = 'OK' THEN 1 ELSE 0 END DESC,
               raw_gap_pp DESC
    ) AS candidate_rank
  FROM compared
)
SELECT
  r.STATE AS state_code,
  COALESCE(lbl.label, CAST(r.STATE AS CHAR), 'Unknown state') AS state,
  r.one_total_vehicles,
  r.one_known_status,
  r.one_total_vehicles - r.one_known_status AS one_excluded_status,
  r.one_speeding,
  ROUND(r.one_rate, 4) AS one_speeding_pct,
  r.multi_total_vehicles,
  r.multi_known_status,
  r.multi_total_vehicles - r.multi_known_status AS multi_excluded_status,
  r.multi_speeding,
  ROUND(r.multi_rate, 4) AS multi_speeding_pct,
  ROUND(r.raw_gap_pp, 4) AS speeding_gap_pp,
  r.scope_one_known_status,
  r.scope_one_speeding,
  ROUND(r.scope_one_rate, 4) AS scope_one_speeding_pct,
  r.scope_multi_known_status,
  r.scope_multi_speeding,
  ROUND(r.scope_multi_rate, 4) AS scope_multi_speeding_pct,
  ROUND(r.raw_scope_gap_pp, 4) AS scope_gap_pp,
  ROUND(r.raw_gap_pp - r.raw_scope_gap_pp, 4) AS gap_minus_scope_pp,
  CASE WHEN r.sample_status = 'OK' THEN r.candidate_rank ELSE NULL END AS gap_rank,
  r.sample_status,
  100 AS minimum_known_per_group,
  r.vehicles_excluded_unknown_crash_type
FROM ranked r
LEFT JOIN code_labels lbl
  ON lbl.`column` = 'STATE' AND lbl.code = CAST(r.STATE AS CHAR)
ORDER BY CASE WHEN r.sample_status = 'OK' THEN 0 ELSE 1 END,
         r.candidate_rank, r.STATE;
