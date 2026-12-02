-- M03 (advanced): Compare hourly speeding shares within each crash type.
-- Author: Tzu-Yang Huang (Matt), with AI assistance.
-- Method: one CTE + PERCENT_RANK; percentile ranks hourly groups, not vehicles.
-- Known SPEEDREL: 0 = no speeding; 2/3/4/5 = speeding involvement.
-- Only valid hours and known vehicle counts/statuses enter the denominator.

WITH hourly AS (
  SELECT IF(a.VE_FORMS = 1, 'One vehicle', 'Multiple vehicles') AS crash_type,
    a.HOUR AS crash_hour, COUNT(*) AS known_vehicles,
    SUM(v.SPEEDREL IN (2,3,4,5)) AS speeding_vehicles
  FROM accident a
  JOIN vehicle v ON v.ST_CASE = a.ST_CASE
  WHERE a.VE_FORMS >= 1 AND a.HOUR BETWEEN 0 AND 23
    AND v.SPEEDREL IN (0,2,3,4,5) /* MATT_FILTER */
  GROUP BY crash_type, a.HOUR
)
SELECT crash_type, crash_hour, known_vehicles, speeding_vehicles,
  ROUND(CAST(100 * speeding_vehicles AS DECIMAL(30,10)) / known_vehicles, 4) AS pct_speeding,
  ROUND(100 * PERCENT_RANK() OVER (
    PARTITION BY crash_type
    ORDER BY CAST(speeding_vehicles AS DECIMAL(30,15)) / known_vehicles
  ), 1) AS speeding_percentile
FROM hourly
ORDER BY crash_type, crash_hour;
