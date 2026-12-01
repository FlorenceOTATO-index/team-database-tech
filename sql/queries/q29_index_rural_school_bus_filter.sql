-- ======================================================================
-- Q29 (advanced, indexing): Does a composite index make a selective rural
-- school-bus filter faster?
-- Author: Jue Wang
-- Technique: CREATE INDEX, ANALYZE TABLE, EXPLAIN ANALYZE, and IGNORE INDEX
-- to compare the same filtered aggregation before and after indexing.
--
-- The experiment creates its own temporary index, reports both plans, and
-- drops the index at the end. Save the two EXPLAIN ANALYZE outputs for the
-- report; actual timings depend on the MySQL server and its cache state.
-- ======================================================================

USE fars;

CREATE INDEX idx_accident_rural_school_bus
  ON accident (RUR_URB, SCH_BUS);

ANALYZE TABLE accident;

-- BEFORE: force MySQL to ignore the experiment index.
EXPLAIN ANALYZE
SELECT
  COUNT(*) AS fatal_crashes,
  SUM(FATALS) AS deaths
FROM accident IGNORE INDEX (idx_accident_rural_school_bus)
WHERE RUR_URB = 1
  AND SCH_BUS = 1;

-- AFTER: the same query with the composite index available.
EXPLAIN ANALYZE
SELECT
  COUNT(*) AS fatal_crashes,
  SUM(FATALS) AS deaths
FROM accident
WHERE RUR_URB = 1
  AND SCH_BUS = 1;

DROP INDEX idx_accident_rural_school_bus ON accident;
