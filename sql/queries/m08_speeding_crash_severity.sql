-- M08 (advanced, subquery)
-- Business problem: In rural and urban areas, how do fatal-crash counts and
-- deaths per crash differ between crashes with and without recorded speeding?
-- Author: Tzu-Yang Huang (Matt), with AI assistance.
-- Visualizations: grouped bars of deaths per crash; stacked bars of crash counts.
-- No speeding recorded includes unknown speeding status; results are descriptive.

SELECT IF(a.RUR_URB = 1, 'Rural', 'Urban') AS area,
       IF(s.ST_CASE IS NULL, 'No speeding recorded',
          'Speeding recorded') AS speeding_status,
       COUNT(*) AS fatal_crashes,
       ROUND(AVG(a.FATALS), 4) AS fatalities_per_crash
FROM accident a
LEFT JOIN (
    SELECT DISTINCT ST_CASE FROM vehicle WHERE SPEEDREL BETWEEN 2 AND 5
) s ON s.ST_CASE = a.ST_CASE
WHERE a.RUR_URB IN (1,2)
GROUP BY area, speeding_status
ORDER BY area, speeding_status;
