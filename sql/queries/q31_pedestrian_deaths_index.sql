-- ======================================================================
-- Q31 (advanced, indexing): When in the week are pedestrians killed, and
-- how much less work does MySQL do to find them once person has an index
-- on (PER_TYP, INJ_SEV)?
-- Author: Ryan Williams
-- Technique: composite secondary index, covering index lookup,
-- EXPLAIN ANALYZE, IGNORE INDEX for the before/after comparison, and a
-- 3-table JOIN (person -> accident -> calendar) with GROUP BY.
--
-- Why an index: a killed pedestrian is PER_TYP = 5 (pedestrian) AND
-- INJ_SEV = 4 (fatal injury). Only 7,080 of the 88,326 rows in person
-- match (8%), but with no index on those columns MySQL has to read every
-- person row to find them. A composite index on (PER_TYP, INJ_SEV) keeps
-- the rows sorted by both columns, so MySQL jumps straight to the
-- matching block. InnoDB stores the primary key (ST_CASE, VEH_NO, PER_NO)
-- in every secondary index, so the index also holds ST_CASE, the join
-- column: the query never has to open the person rows at all. That is a
-- "covering index lookup" in the plan. Jue's q27 filters on the same two
-- columns, so the same index helps her query too.
--
-- Setup: sql/schema/indexes.sql creates idx_person_type_severity. This
-- file uses IGNORE INDEX for the "before" run, so nothing is dropped and
-- the file can be rerun.
--
-- Results on our machine (times change slightly run to run, row counts
-- don't):
--   before: table scan on person, 88,326 rows read, about 22 ms for that
--           step and 37 ms for the whole query
--   after:  covering index lookup on idx_person_type_severity, 7,080
--           rows read, about 1.2 ms for that step and 16 ms in total
--   => 12x fewer rows and about 18x faster to find the pedestrians. The
--      rest of the time is the two primary-key joins and the GROUP BY,
--      which the index doesn't change.
--
-- What we found: 74% of pedestrian deaths happen between 6 pm and 6 am,
-- and the worst hour of the week is Saturday 8 pm (122 deaths), then
-- Friday 8 pm (116).
-- ======================================================================

USE fars;

-- 0. The index this file measures. It is created once, after loading, in
--    sql/schema/indexes.sql (not here, so this file can be rerun):
--
--      CREATE INDEX idx_person_type_severity ON person (PER_TYP, INJ_SEV);
--
--    Statements 1 and 3 can use it; statement 2 hides it with IGNORE INDEX.

-- 1. The answer: pedestrian deaths by day of week and hour of the crash.
--    calendar holds DAY_WEEK for each date (1 = Sunday ... 7 = Saturday).
--    HOUR 99 means unknown, so it is left out.
SELECT
  c.DAY_WEEK,
  a.HOUR,
  COUNT(*) AS pedestrian_deaths
FROM person p
JOIN accident a ON a.ST_CASE = p.ST_CASE
JOIN calendar c ON c.YEAR = a.YEAR AND c.MONTH = a.MONTH AND c.DAY = a.DAY
WHERE p.PER_TYP = 5          -- pedestrian
  AND p.INJ_SEV = 4          -- fatal injury
  AND a.HOUR < 24
GROUP BY c.DAY_WEEK, a.HOUR
ORDER BY c.DAY_WEEK, a.HOUR;

-- 2. BEFORE: the same query with the index hidden from the optimizer.
--    Look for "Table scan on p ... rows=88326".
EXPLAIN ANALYZE
SELECT c.DAY_WEEK, a.HOUR, COUNT(*) AS pedestrian_deaths
FROM person p IGNORE INDEX (idx_person_type_severity)
JOIN accident a ON a.ST_CASE = p.ST_CASE
JOIN calendar c ON c.YEAR = a.YEAR AND c.MONTH = a.MONTH AND c.DAY = a.DAY
WHERE p.PER_TYP = 5 AND p.INJ_SEV = 4 AND a.HOUR < 24
GROUP BY c.DAY_WEEK, a.HOUR;

-- 3. AFTER: the index is available.
--    Look for "Covering index lookup on p using idx_person_type_severity
--    ... rows=7080".
EXPLAIN ANALYZE
SELECT c.DAY_WEEK, a.HOUR, COUNT(*) AS pedestrian_deaths
FROM person p
JOIN accident a ON a.ST_CASE = p.ST_CASE
JOIN calendar c ON c.YEAR = a.YEAR AND c.MONTH = a.MONTH AND c.DAY = a.DAY
WHERE p.PER_TYP = 5 AND p.INJ_SEV = 4 AND a.HOUR < 24
GROUP BY c.DAY_WEEK, a.HOUR;
