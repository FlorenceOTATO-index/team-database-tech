# MySQL database setup

This is the canonical setup for the final FARS 2024 database. Run commands from
the repository root with MySQL 8.

A successful load contains:

- 53 final tables in the `fars` database;
- 39 staged CSV inputs: 36 processed source files plus `code_labels`, `county`,
  and `city`;
- 53 expected target row counts;
- 2,173,931 expected rows across the final tables;
- foreign keys enabled throughout the normalized load.

The scripts in `sql/schema/01_create_core_tables.sql`,
`02_create_child_tables.sql`, `03_create_lookups.sql`, and
`04_constraints_indexes.sql` are historical/prototype schema work. Do not use
them for the final load.

## 1. Prepare the repository

~~~bash
git checkout main
git pull origin main

python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
~~~

Fill in the local MySQL values in `.env`. The file is gitignored.

Confirm that the processed files exist:

~~~bash
find data/processed -maxdepth 1 -name '*.csv' | wc -l       # 36
find data/processed/lookups -maxdepth 1 -name '*.csv' | wc -l # 4, including label_conflicts
~~~

If the processed files are missing, download raw data and rebuild them:

~~~bash
python scripts/download_data.py
python -m src.etl.clean_raw
~~~

## 2. Create the final schema

Run this on a fresh or intentionally empty `fars` database:

~~~bash
mysql -u root -p < sql/schema/01_create_tables.sql
~~~

The script creates the `fars` database and all 53 tables in dependency order.
It does not erase an existing populated `fars` database. To reload from
scratch, back up anything important and reset the database intentionally before
running this step.

## 3. Create staging tables

~~~bash
mysql -u root -p < sql/load/01_load_staging_tables.sql
~~~

This recreates only the throwaway `fars_stage` database. The staging tables use
text columns so that the source CSV values are preserved before transformation.

## 4. Enable local CSV loading

Check the server setting:

~~~sql
SHOW VARIABLES LIKE 'local_infile';
~~~

If it is disabled and you have permission, enable it for the load:

~~~sql
SET GLOBAL local_infile = ON;
~~~

The client must also be started with `--local-infile=1` in the next step.

## 5. Load all 39 staging inputs

~~~bash
mysql --local-infile=1 -u root -p < sql/load/02_load_staging_data.sql
~~~

This loads the 36 processed source CSVs and the three staged lookup CSVs. The
`label_conflicts.csv` report is intentionally not loaded.

## 6. Load the normalized tables

Run scripts 03 through 11 in numeric order:

~~~bash
for f in \
  sql/load/03_load_reference.sql \
  sql/load/04_load_accident.sql \
  sql/load/05_load_crash_unit.sql \
  sql/load/06_load_vehicle_parkwork.sql \
  sql/load/07_load_person.sql \
  sql/load/08_load_crash_children.sql \
  sql/load/09_load_vehicle_children.sql \
  sql/load/10_load_unit_children.sql \
  sql/load/11_load_person_children.sql
do
  mysql -u root -p < "$f" || exit 1
done
~~~

Each script checks its prerequisites and refuses to continue when an earlier
phase is incomplete. Keep foreign-key checks enabled.

## 7. Verify the import

~~~bash
mysql -u root -p -t < sql/load/12_load_verify.sql
~~~

The verification script checks:

- all 39 staging inputs and their row counts;
- zero `LOAD DATA` warnings;
- all 53 final tables;
- all 53 expected target row counts;
- transformed relations such as `calendar`, `crash_unit`, `vin_detail`,
  `death_time`, and the lookup tables;
- selected source-value and NULL/blank conversions.

Do not remove staging until this script passes.

## 8. Remove staging after verification

This step is optional. It drops only `fars_stage` and never drops `fars`:

~~~bash
mysql -u root -p < sql/load/13_load_drop_staging.sql
~~~

The script refuses to run if the verification step recorded a failure.

## 9. Add analytical indexes and views

These are safe to rerun when the definitions are unchanged:

~~~bash
mysql -u root -p < sql/schema/indexes.sql
mysql -u root -p < sql/schema/views.sql
~~~

`indexes.sql` creates the measured filter indexes used by the portfolio and
dashboard. `views.sql` creates `v_crash_facts`, the one-row-per-crash view used
by several queries and dashboard cards.

The dashboard's startup routine can create missing views/indexes, but applying
these files explicitly makes the database state reproducible and allows the
index timing examples to use the intended physical indexes.

## 10. Run normalization verification

This is a file-level check of the normalization evidence:

~~~bash
python scripts/verify_normalization.py
~~~

It checks keys, functional dependencies, and lossless join-back properties using
the processed data. It does not replace the MySQL import verification.

## 11. Start the dashboard

~~~bash
python dashboard/check.py
python dashboard/app.py
~~~

Open <http://127.0.0.1:8050>. See [`../dashboard/README.md`](../dashboard/README.md)
and [`../dashboard/DEMO.md`](../dashboard/DEMO.md).

