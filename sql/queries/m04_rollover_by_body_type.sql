-- M04 (advanced): Rollover by body type in crashes with no recorded speeding.
-- Author: Tzu-Yang Huang (Matt), with AI assistance.
-- Method: correlated NOT EXISTS rejects a crash if ANY vehicle has speeding
-- or an unknown/NULL SPEEDREL. Thus every in-transport vehicle must have code 0.
-- Rollover denominator: code 0 (none) or 3 (rollover); at least 30 per group.
-- BODY_TYP NULL/98/99 is excluded. Other codes can include unspecified subtypes.

SELECT IF(a.VE_FORMS = 1, 'One vehicle', 'Multiple vehicles') AS crash_type,
  cu.BODY_TYP AS body_type_code,
  COALESCE(lbl.label, CAST(cu.BODY_TYP AS CHAR)) AS body_type,
  COUNT(*) AS vehicles, SUM(cu.ROLLOVER = 3) AS rolled_over,
  ROUND(CAST(100 * SUM(cu.ROLLOVER = 3) AS DECIMAL(30,10)) / COUNT(*), 4) AS pct_rollover
FROM accident a
JOIN vehicle v ON v.ST_CASE = a.ST_CASE
JOIN crash_unit cu ON cu.ST_CASE = v.ST_CASE AND cu.VEH_NO = v.VEH_NO
LEFT JOIN code_labels lbl
  ON lbl.`column` = 'BODY_TYP' AND lbl.code = CAST(cu.BODY_TYP AS CHAR)
WHERE a.VE_FORMS >= 1 AND cu.ROLLOVER IN (0,3)
  AND cu.BODY_TYP NOT IN (98,99) /* MATT_FILTER */
  AND NOT EXISTS (
    SELECT 1 FROM vehicle other
    WHERE other.ST_CASE = a.ST_CASE
      AND (other.SPEEDREL IS NULL OR other.SPEEDREL <> 0)
  )
GROUP BY crash_type, cu.BODY_TYP, lbl.label
HAVING COUNT(*) >= 30
ORDER BY crash_type, pct_rollover DESC, body_type_code;
