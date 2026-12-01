-- M06 (advanced): Covering-index demo, then state speeding-share differences.
-- Author: Tzu-Yang Huang (Matt), with AI assistance.
-- Run the entire demo to remove its temporary index; no source rows change.
-- EXPLAIN ANALYZE executes the same California count via two different indexes.
-- Compare covering lookup vs PRIMARY lookup; timing depends on data/cache.
-- Indexes need physical fars.vehicle, not the 31-workspace vehicle view.

CREATE INDEX idx_matt_case_speed ON fars.vehicle (ST_CASE, SPEEDREL);
EXPLAIN ANALYZE
SELECT COUNT(*), SUM(v.SPEEDREL IN (2,3,4,5))
FROM fars.accident a JOIN fars.vehicle v FORCE INDEX (PRIMARY) ON v.ST_CASE = a.ST_CASE
WHERE a.STATE = 6 AND a.VE_FORMS >= 1 AND v.SPEEDREL IN (0,2,3,4,5);
EXPLAIN ANALYZE
SELECT COUNT(*), SUM(v.SPEEDREL IN (2,3,4,5))
FROM fars.accident a JOIN fars.vehicle v FORCE INDEX (idx_matt_case_speed) ON v.ST_CASE = a.ST_CASE
WHERE a.STATE = 6 AND a.VE_FORMS >= 1 AND v.SPEEDREL IN (0,2,3,4,5);
DROP INDEX idx_matt_case_speed ON fars.vehicle;

-- RESULT QUERY
WITH counts AS (
  SELECT a.STATE AS state_code,
    SUM(a.VE_FORMS = 1) AS one_known_status,
    SUM(a.VE_FORMS = 1 AND v.SPEEDREL IN (2,3,4,5)) AS one_speeding,
    SUM(a.VE_FORMS > 1) AS multi_known_status,
    SUM(a.VE_FORMS > 1 AND v.SPEEDREL IN (2,3,4,5)) AS multi_speeding
  FROM accident a
  JOIN vehicle v ON v.ST_CASE = a.ST_CASE
  WHERE a.VE_FORMS >= 1 AND v.SPEEDREL IN (0,2,3,4,5) /* MATT_FILTER */
  GROUP BY a.STATE
)
SELECT c.state_code, COALESCE(lbl.label, CAST(c.state_code AS CHAR), 'Unknown state') AS state,
  c.one_known_status, c.one_speeding, c.multi_known_status, c.multi_speeding,
  ROUND(CAST(100 * c.one_speeding AS DECIMAL(30,10)) / NULLIF(c.one_known_status, 0)
      - CAST(100 * c.multi_speeding AS DECIMAL(30,10)) / NULLIF(c.multi_known_status, 0), 4) AS speeding_gap_pp
FROM counts c
LEFT JOIN code_labels lbl ON lbl.`column` = 'STATE' AND lbl.code = CAST(c.state_code AS CHAR)
ORDER BY speeding_gap_pp DESC, c.state_code;
