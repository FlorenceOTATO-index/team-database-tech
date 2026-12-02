# Import verification — FARS 2024 in MySQL

This is the reproducible verification runbook for the final normalized database.
It supersedes the earlier placeholder verification instructions that referenced
the prototype schema files.

## Canonical load sequence

Follow [`../../docs/database-setup.md`](../../docs/database-setup.md), then run:

~~~bash
mysql -u root -p -t < sql/load/12_load_verify.sql
~~~

The verification SQL compares the staged source counts and final target counts
against the expected values defined in `sql/load/01_load_staging_tables.sql`.
It also checks the derived normalization outputs and selected source-value
conversions.

Expected high-level checks:

| Check | Expected |
|---|---:|
| Staging CSV inputs | 39 |
| Final `fars` tables | 53 |
| Expected rows across final tables | 2,173,931 |
| Foreign-key checks during load | enabled |
| `LOAD DATA` warnings | 0 |

The exact per-table results printed by `12_load_verify.sql` are the evidence to
attach to the report or presentation. Do not replace them with guessed values.

## Capture the evidence

From the repository root:

~~~bash
mkdir -p reports
mysql -u root -p -t < sql/load/12_load_verify.sql \
  | tee reports/import_verification.txt
~~~

Record the MySQL version used for the load:

~~~bash
mysql -u root -p -Nse "SELECT VERSION();" \
  | tee reports/mysql_version.txt
~~~

Do not commit passwords or a copied `.env` file.

## Independent spot checks

Run these after `12_load_verify.sql` passes:

~~~sql
USE fars;

-- 1. Final table counts for the central relations.
SELECT 'accident' AS table_name, COUNT(*) AS rows FROM accident
UNION ALL SELECT 'crash_unit', COUNT(*) FROM crash_unit
UNION ALL SELECT 'vehicle', COUNT(*) FROM vehicle
UNION ALL SELECT 'parkwork', COUNT(*) FROM parkwork
UNION ALL SELECT 'person', COUNT(*) FROM person;

-- 2. The crash-unit specialization is disjoint and total.
SELECT
  (SELECT COUNT(*) FROM crash_unit) AS all_units,
  (SELECT COUNT(*) FROM vehicle) + (SELECT COUNT(*) FROM parkwork) AS subtype_units,
  (SELECT COUNT(*) FROM vehicle v JOIN parkwork p
     ON p.ST_CASE = v.ST_CASE AND p.VEH_NO = v.VEH_NO) AS overlap_units;

-- 3. Person rows include non-motorists.
SELECT
  COUNT(*) AS all_people,
  SUM(VEH_NO = 0) AS non_motorists,
  SUM(VEH_NO <> 0) AS vehicle_occupants
FROM person;

-- 4. Code-label lookup joins to a crash-level code.
SELECT a.ST_CASE, a.HARM_EV, l.label AS harm_ev_name
FROM accident AS a
JOIN code_labels AS l
  ON l.`column` = 'HARM_EV'
 AND l.code = CAST(a.HARM_EV AS CHAR)
LIMIT 5;

-- 5. A vehicle and a person point to an existing crash.
SELECT
  (SELECT COUNT(*)
   FROM vehicle AS v
   LEFT JOIN accident AS a ON a.ST_CASE = v.ST_CASE
   WHERE a.ST_CASE IS NULL) AS orphan_vehicles,
  (SELECT COUNT(*)
   FROM person AS p
   LEFT JOIN accident AS a ON a.ST_CASE = p.ST_CASE
   WHERE a.ST_CASE IS NULL) AS orphan_people;
~~~

Interpretation:

- the specialization counts should be `57,537`, `57,537`, and `0`;
- the person counts should be `88,326`, with `9,020` non-motorists;
- both orphan counts should be `0`;
- the lookup query should return readable labels.

The exact results are data evidence and should be copied from the current
database run, not typed into this document.

## File-level normalization check

The SQL import check and the file-level normalization check are separate:

~~~bash
python scripts/verify_normalization.py
~~~

This Python check validates source keys, functional dependencies, and
lossless-join reconstruction against the processed files. Run it whenever the
cleaning or schema design changes.

