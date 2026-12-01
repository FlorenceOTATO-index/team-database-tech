-- M02 (basic): Vehicle body-type composition within each crash type.
-- Author: Tzu-Yang Huang (Matt), with AI assistance.
-- Methods: JOIN, LEFT JOIN, CASE, GROUP BY and raw vehicle counts.
-- Unit: one in-transport vehicle, joined on the full ST_CASE/VEH_NO key.
-- Keep all body codes: NULL becomes -1; 98 and 99 remain distinct codes.
-- A missing unit record is retained by LEFT JOIN and reported explicitly.
-- The figure can divide each row by all rows of the same crash type.
-- These are vehicle counts within fatal crashes, not exposure-adjusted risk.

SELECT
  CASE WHEN a.VE_FORMS = 1 THEN 1
       WHEN a.VE_FORMS >= 2 THEN 2 ELSE 3 END AS crash_type_order,
  CASE WHEN a.VE_FORMS = 1 THEN 'One vehicle'
       WHEN a.VE_FORMS >= 2 THEN 'Multiple vehicles'
       ELSE 'Unknown vehicle count' END AS crash_type,
  COALESCE(cu.BODY_TYP, -1) AS body_type_code,
  CASE WHEN cu.BODY_TYP IS NULL THEN 'Missing body type'
       ELSE COALESCE(lbl.label, CAST(cu.BODY_TYP AS CHAR)) END AS body_type,
  CASE WHEN cu.BODY_TYP IS NULL OR cu.BODY_TYP IN (98,99)
       THEN 'UNKNOWN_OR_NOT_REPORTED' ELSE 'CODED' END AS body_type_status,
  COUNT(*) AS vehicles,
  SUM(CASE WHEN cu.ST_CASE IS NOT NULL THEN 1 ELSE 0 END) AS vehicles_with_unit_record,
  SUM(CASE WHEN cu.ST_CASE IS NULL THEN 1 ELSE 0 END) AS vehicles_missing_unit_record
FROM accident a
JOIN vehicle v ON v.ST_CASE = a.ST_CASE
LEFT JOIN crash_unit cu ON cu.ST_CASE = v.ST_CASE AND cu.VEH_NO = v.VEH_NO
LEFT JOIN code_labels lbl
  ON lbl.`column` = 'BODY_TYP' AND lbl.code = CAST(cu.BODY_TYP AS CHAR)
WHERE 1=1 /* MATT_FILTER */
GROUP BY crash_type_order, crash_type, body_type_code, body_type, body_type_status
ORDER BY crash_type_order, vehicles DESC, body_type_code;
