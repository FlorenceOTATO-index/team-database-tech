-- ======================================================================
-- Q12 (advanced — VIEW): Does an occupant's age change their chance
--                        of surviving a crash?
-- Author: Saida Mahmood
-- Technique: CREATE OR REPLACE VIEW, then a CASE + GROUP BY on the view.
--
-- Why a view: (INJ_SEV = 4) is the project's target variable — it is what
-- "died" means. Writing it inside a view defines it once. Any query that
-- reads the view inherits the same meaning and cannot quietly disagree.
--
-- A view stores the query, not the data, so it can never go stale.
--
-- This is a SECOND view, separate from v_occupant_safety. That one is
-- still used by Q07 and Q08 and is not changed here.
-- ======================================================================

USE fars;


-- ----------------------------------------------------------------------
-- STEP 1 — the view
--
-- One row per vehicle occupant, plus one computed column.
-- VEH_NO > 0 keeps people who were inside a vehicle, which removes the
-- 9,020 pedestrians and cyclists in the person table.
-- ----------------------------------------------------------------------

CREATE OR REPLACE VIEW v_occupant AS
SELECT
    ST_CASE,
    AGE,
    SEAT_POS,
    (INJ_SEV = 4)  AS died       -- 4 = fatal injury (K)
FROM person
WHERE VEH_NO > 0;                -- people inside a vehicle only


-- ----------------------------------------------------------------------
-- STEP 2 — the question
--
-- Six age bands. Two measures side by side:
--   people    = how many occupants are in that band   -> Figure 1
--   pct_died  = what share of them died                -> Figure 2
--
-- AVG(died) is the death rate directly, because in MySQL a true/false
-- test is 1 or 0, so averaging it gives the proportion.
--
-- AGE 998 = Not Reported and 999 = Unknown in FARS, so BETWEEN 0 AND 120
-- keeps only real ages.
-- ----------------------------------------------------------------------

SELECT
    CASE WHEN AGE < 16 THEN '00-15'
         WHEN AGE < 25 THEN '16-24'
         WHEN AGE < 40 THEN '25-39'
         WHEN AGE < 55 THEN '40-54'
         WHEN AGE < 70 THEN '55-69'
         ELSE                '70+'
    END                        AS age_group,
    COUNT(*)                   AS people,
    SUM(died)                  AS deaths,
    ROUND(100 * AVG(died), 1)  AS pct_died
FROM v_occupant
WHERE AGE BETWEEN 0 AND 120
GROUP BY age_group
ORDER BY age_group;


-- ----------------------------------------------------------------------
-- STEP 3 — cross-check (optional, run it once to prove the view is right)
--
-- The view should hold exactly the vehicle occupants, and nothing else.
-- Q06 found 79,306 occupants in the person table.
-- ----------------------------------------------------------------------

SELECT
    (SELECT COUNT(*) FROM v_occupant)                      AS occupants_in_view,
    (SELECT COUNT(*) FROM person WHERE VEH_NO > 0)         AS occupants_in_person,
    (SELECT COUNT(*) FROM v_occupant WHERE died)           AS deaths_in_view;

-- Expect: occupants_in_view = occupants_in_person = 79,306
--         deaths_in_view = 30,768


-- ======================================================================
-- RESULT (run 2026-12-03)
--
--   age_group   people   deaths   pct_died
--   00-15        5,900      948     16.1
--   16-24       15,135    5,734     37.9
--   25-39       21,216    8,096     38.2
--   40-54       15,176    5,930     39.1
--   55-69       12,201    5,518     45.2
--   70+          7,580    4,481     59.1
--   ----------------------------------------
--   TOTAL       77,208   30,707     39.8
--
--
-- THE TWO FIGURES
--   Figure 1  age_group on x, people   on y   -> who is in the data
--   Figure 2  age_group on x, pct_died on y   -> what happened to them
--   Same six bars, same order, and they do NOT agree:
--     Figure 1 puts 25-39 first (21,216 people); 70+ is fifth of six.
--     Figure 2 puts 70+ first (59.1%);           25-39 is fourth.
--   That disagreement is the finding.
--
--
-- INSIGHT
--   The death rate climbs with age, and it climbs steeply after 55:
--   16.1% for children, about 38-39% flat across ages 16 to 54, then
--   45.2% at 55-69 and 59.1% at 70+. An occupant aged 70 or over is
--   3.7x more likely to die than a child, and 1.55x more likely than
--   someone aged 25-39.
--
--   The two charts rank the groups differently, and that is the point:
--     * 25-39 is the LARGEST group - 27.5% of occupants - but only
--       26.4% of deaths.
--     * 70+ is the second SMALLEST group - 9.8% of occupants - but
--       14.6% of deaths.
--   Counting tells you who is there. A rate tells you what happened to
--   them. Same lesson as Q06 -> Q08, shown a second time.
--
--
-- CROSS-CHECK (passes)
--   77,208 occupants here + 2,098 with AGE recorded as 998 or 999
--     = 79,306, the occupant total from Q06.
--   30,707 deaths here + 61 deaths among those unknown-age rows
--     = 30,768, the occupant death total.
--
--
-- CAVEATS, all worth saying out loud:
--   1. Everyone here was already in a fatal crash. This is survival
--      GIVEN a serious crash, not the risk of driving.
--   2. The six age bands are my choice. Different cut points would move
--      the numbers, though not the direction.
--   3. I cannot say WHY older occupants die more often. Frailty is the
--      usual explanation, but seat position, belt use and the kind of
--      crash are all mixed in here and this query separates none of
--      them. It is an association, not a cause.
--   4. The low child rate (16.1%) is the same caution in reverse:
--      children sit in the back, in child seats, and are never the
--      driver. Any of those could be doing the work.
--
--
-- IF ASKED "why a view and not a CTE?"
--   For a single query a CTE would work just as well. A view earns its
--   place when more than one query needs the same definition, and the
--   definition outlives the statement.
-- ======================================================================
