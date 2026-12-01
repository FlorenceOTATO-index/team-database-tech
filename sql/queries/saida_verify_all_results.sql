-- ======================================================================
-- Verify every recorded result from my 11 queries, in one run.
-- Author: Saida Mahmood
--
-- Every number below was recorded when I first ran the queries. This
-- re-measures all of them and flags anything that disagrees, so I do not
-- have to open eleven files and compare by eye.
--
-- Fully qualified as fars.<table> on purpose: this runs the same whether
-- `fars` or Matt's `fars_analysis_31` is the selected schema in Workbench.
-- No USE statement needed.
--
-- Expect every row to say "ok". Anything saying MISMATCH sorts to the top.
-- ======================================================================

SELECT
    check_name,
    expected,
    actual,
    CASE WHEN expected = actual THEN 'ok' ELSE 'MISMATCH' END AS status
FROM (

    -- ---------- whole-database totals ----------
    SELECT 'TOTAL crashes'            AS check_name,  36297 AS expected,
           (SELECT COUNT(*)    FROM fars.accident)              AS actual
    UNION ALL SELECT 'TOTAL deaths',                39254,
           (SELECT SUM(FATALS) FROM fars.accident)
    UNION ALL SELECT 'TOTAL people',                88326,
           (SELECT COUNT(*)    FROM fars.person)
    UNION ALL SELECT 'TOTAL crash units',           57537,
           (SELECT COUNT(*)    FROM fars.crash_unit)
    UNION ALL SELECT 'TOTAL vehicles',              56011,
           (SELECT COUNT(*)    FROM fars.vehicle)
    UNION ALL SELECT 'TOTAL parked/working units',   1526,
           (SELECT COUNT(*)    FROM fars.parkwork)

    -- ---------- Q1: crashes that killed 3 to 5 people ----------
    UNION ALL SELECT 'Q1  crashes killing 3-5',       400,
           (SELECT COUNT(*) FROM fars.accident WHERE FATALS BETWEEN 3 AND 5)

    -- ---------- Q2: vehicles by state (Texas = code 48) ----------
    UNION ALL SELECT 'Q2  vehicles in Texas',        6018,
           (SELECT COUNT(*) FROM fars.vehicle v
              JOIN fars.accident a ON a.ST_CASE = v.ST_CASE
             WHERE a.STATE = 48)

    -- ---------- Q05: work zones ----------
    UNION ALL SELECT 'Q05 work-zone crashes',         763,
           (SELECT COUNT(*)    FROM fars.accident WHERE WRK_ZONE > 0)
    UNION ALL SELECT 'Q05 work-zone deaths',          850,
           (SELECT SUM(FATALS) FROM fars.accident WHERE WRK_ZONE > 0)

    -- ---------- Q06: seat position ----------
    UNION ALL SELECT 'Q06 vehicle occupants',       79306,
           (SELECT COUNT(*) FROM fars.person WHERE VEH_NO > 0)
    UNION ALL SELECT 'Q06 non-motorists',            9020,
           (SELECT COUNT(*) FROM fars.person WHERE VEH_NO = 0)
    UNION ALL SELECT 'Q06 front-left (driver) seat', 55857,
           (SELECT COUNT(*) FROM fars.person WHERE VEH_NO > 0 AND SEAT_POS = 11)

    -- ---------- Q07 / Q08: survival ----------
    UNION ALL SELECT 'Q07 occupant deaths',          30741,
           (SELECT COUNT(*) FROM fars.person WHERE VEH_NO > 0 AND INJ_SEV = 4)
    UNION ALL SELECT 'Q07 air bag NOT deployed',     39051,
           (SELECT COUNT(*) FROM fars.person WHERE VEH_NO > 0 AND AIR_BAG = 20)
    UNION ALL SELECT 'Q08 driver-seat deaths',       24680,
           (SELECT COUNT(*) FROM fars.person
             WHERE VEH_NO > 0 AND SEAT_POS = 11 AND INJ_SEV = 4)

    -- ---------- Q09: parked / working vehicles ----------
    UNION ALL SELECT 'Q09 crashes with parked unit',  1070,
           (SELECT COUNT(*) FROM fars.accident a
             WHERE a.ST_CASE IN (SELECT ST_CASE FROM fars.parkwork))
    UNION ALL SELECT 'Q09 moving-vehicles-only',     35227,
           (SELECT COUNT(*) FROM fars.accident a
             WHERE a.ST_CASE NOT IN (SELECT ST_CASE FROM fars.parkwork))

    -- ---------- Q10 / Q11: school buses ----------
    UNION ALL SELECT 'Q10 school-bus crashes',          92,
           (SELECT COUNT(*)    FROM fars.accident WHERE SCH_BUS = 1)
    UNION ALL SELECT 'Q10 school-bus deaths',          110,
           (SELECT SUM(FATALS) FROM fars.accident WHERE SCH_BUS = 1)
    UNION ALL SELECT 'Q10 no-school-bus crashes',    36205,
           (SELECT COUNT(*)    FROM fars.accident WHERE SCH_BUS <> 1)
    UNION ALL SELECT 'Q10 no-school-bus deaths',     39144,
           (SELECT SUM(FATALS) FROM fars.accident WHERE SCH_BUS <> 1)

) checks
ORDER BY status DESC, check_name;

-- Expect 22 rows, every status 'ok'.


-- ======================================================================
-- SEPARATE CHECK - only run this after Q07 has created the view.
-- It is kept apart because it errors if v_occupant_safety does not exist,
-- and that error would stop the block above from finishing.
-- ======================================================================

-- SELECT
--     COUNT(*)                          AS people_in_view,
--     SUM(died)                         AS deaths,
--     ROUND(100 * AVG(died), 1)         AS pct_died
-- FROM fars.v_occupant_safety;
--
-- Expect 79,306 people (the view keeps every occupant; the 79,244 figure
-- in Q07 is after HAVING dropped the air-bag groups under 500).
-- Deaths 30,741. Death rate 38.8%.
