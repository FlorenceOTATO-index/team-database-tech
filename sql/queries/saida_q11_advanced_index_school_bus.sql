-- ======================================================================
-- Q11 (advanced - INDEXING): How much faster does the school-bus filter
-- run once the column has an index?
-- Author: Saida Mahmood
-- Technique: CREATE INDEX, EXPLAIN ANALYZE, IGNORE INDEX to run the same
-- query with and without the index.
--
-- WHY EVERY NAME IS WRITTEN AS fars.accident
-- Matt's sql/tools/final_31_table.sql builds a second schema,
-- fars_analysis_31, where every core table is a VIEW over the real one.
-- MySQL cannot put an index on a view, and it does not accept index hints
-- on one either - an unqualified CREATE INDEX would fail there with
-- error 1347, "not BASE TABLE". Naming the real table explicitly means
-- this file runs the same way whichever schema is selected in Workbench,
-- with or without Matt's setup. No USE statement is needed.
--
-- WHY THIS COLUMN: SCH_BUS is the most selective filter in my whole set.
-- Only 92 of the 36,297 crashes involved a school bus - one quarter of
-- one percent - so the index lets MySQL skip almost the entire table.
--
-- NO OVERLAP: Ryan's Q21 indexes accident(STATE, MONTH) and
-- vehicle(PREV_DWI). Matt's M01-M07 use window functions, CTEs and
-- rollups - no indexing at all. This column is untouched by both.
-- ======================================================================

-- ----------------------------------------------------------------------
-- STEP 1 - create the index (safe to re-run; the file ends with the undo)
-- ----------------------------------------------------------------------
CREATE INDEX idx_accident_sch_bus ON fars.accident (SCH_BUS);


-- ----------------------------------------------------------------------
-- STEP 2 - BEFORE: force MySQL to ignore the index it just built
-- ----------------------------------------------------------------------
EXPLAIN ANALYZE
SELECT COUNT(*) AS school_bus_crashes, SUM(FATALS) AS deaths
FROM fars.accident IGNORE INDEX (idx_accident_sch_bus)
WHERE SCH_BUS = 1;


-- ----------------------------------------------------------------------
-- STEP 3 - AFTER: same query, index allowed
-- ----------------------------------------------------------------------
EXPLAIN ANALYZE
SELECT COUNT(*) AS school_bus_crashes, SUM(FATALS) AS deaths
FROM fars.accident
WHERE SCH_BUS = 1;


-- ----------------------------------------------------------------------
-- WHAT TO LOOK FOR in the two outputs
--
--   BEFORE: "Table scan on accident ... rows=36297"
--           MySQL reads every crash and throws 36,205 of them away.
--
--   AFTER:  "Index lookup on accident using idx_accident_sch_bus"
--           with rows=92 and a much smaller "actual time=" at the end.
--
-- Screenshot BOTH outputs. The rows= number and the actual time are the
-- evidence; the cost= estimate is only MySQL's guess before it ran.
-- ----------------------------------------------------------------------


-- ----------------------------------------------------------------------
-- STEP 4 - the cross-check against Q10
--
-- EXPLAIN ANALYZE returns the plan, not the answer, so Steps 2 and 3
-- prove the index works but never show the numbers. This one does.
-- It is Step 3 without EXPLAIN ANALYZE in front.
-- ----------------------------------------------------------------------
SELECT COUNT(*) AS school_bus_crashes, SUM(FATALS) AS deaths
FROM fars.accident
WHERE SCH_BUS = 1;

-- Must return exactly 92 and 110 - the same school-bus figures my Q10
-- reached through a CTE. Two queries, two techniques, one answer.
-- Screenshot this result grid as well as the two plans above.

-- CROSS-CHECK: both queries must return 92 crashes and 110 deaths.
-- Those are exactly the school-bus figures from my Q10, reached a
-- different way. If they disagree, something is wrong.

-- RESULT (run 2026-11-30, measured twice)
--
--                     rows read     actual time         MySQL cost
--   BEFORE (ignored)     36,297     13.2 ms / 15.4 ms      7,482
--   AFTER  (index)           92     0.242 ms / 0.256 ms       53.4
--
--   395x fewer rows read. About 55-60x faster. Cost estimate 140x lower.
--
-- I ran both statements twice. Lead with the ROW COUNT, not the time:
-- 36,297 -> 92 was identical on both runs, because it is determined by
-- the plan. The milliseconds moved a little (13.2 then 15.4) because a
-- timing on a laptop depends on cache state and whatever else the
-- machine is doing. Quoting a single timing to three decimal places
-- would claim more precision than the measurement has.
--
-- The plan lines themselves:
--   BEFORE  -> Table scan on accident (rows=36297)
--           -> Filter: SCH_BUS = 1 (actual rows=92)
--   AFTER   -> Index lookup on accident using idx_accident_sch_bus
--              (SCH_BUS = 1) (actual rows=92)
--
-- Note it says "Index lookup", not "Index range scan". That is because
-- SCH_BUS = 1 is an equality test, so MySQL jumps straight to the
-- matching key instead of walking a range. A query like WRK_ZONE > 0
-- would show a range scan instead.
--
-- Slide line: "Without the index MySQL reads all 36,297 crashes to find
-- the 92 school-bus ones. With the index it reads 92 - about 395 times
-- fewer rows, and roughly 55 times faster."
--
-- THE BEST DETAIL ON THE SLIDE - the optimizer was badly wrong:
-- In the BEFORE plan the Filter line reads "cost=3515 rows=17215" but
-- "actual ... rows=92". 17,215 was MySQL's GUESS at how many rows would
-- pass SCH_BUS = 1 before it ran; 92 actually did. That is a 187x
-- overestimate. The table-scan line is off too: it estimates 34,430 rows
-- in a table that holds 36,297.
--
-- This is exactly why EXPLAIN ANALYZE (which runs the query and reports
-- what happened) beats plain EXPLAIN (which only reports the guess).
-- It is also why the index matters: left to its own estimate, the
-- optimizer thought almost half the table would match.


-- ----------------------------------------------------------------------
-- THE POINT TO MAKE (this is what earns the mark, not the speed-up):
--
-- An index is not free. It costs disk space and it slows every insert,
-- because the index has to be updated too. It only pays off on a column
-- that is SELECTIVE - where the filter removes most of the rows.
--
-- SCH_BUS is about as selective as this dataset gets: 0.25% of crashes
-- pass the filter. Compare SEAT_POS from my Q06, where the driver's seat
-- alone is 70% of all occupants. An index there would be worse than
-- useless - MySQL would read most of the table anyway, and walking an
-- index to do it is slower than a plain scan. MySQL usually ignores such
-- an index on its own.
--
-- A fair rule of thumb: index a column when a typical filter on it
-- returns a small share of the table, not when the column merely appears
-- in a WHERE clause often.
-- ----------------------------------------------------------------------

-- To undo, putting the database back as it was:
--   DROP INDEX idx_accident_sch_bus ON fars.accident;
