# SQL

The SQL folder contains the final schema, the normalized load pipeline, saved
analysis questions, and an optional Workbench view workspace.

## Folders

| Folder | Contents | Use |
|---|---|---|
| `schema/` | 53-table DDL, indexes, and reusable views | Build the final `fars` database |
| `load/` | Staging, CSV import, normalization transforms, verification, cleanup | Load and verify the database in numeric order |
| `queries/` | One analytical question per file | Portfolio, dashboard sources, and report analysis |
| `tools/` | Optional `fars_analysis_31` view workspace | Workbench exploration of the 31-relation core |

## Canonical schema files

- `01_create_tables.sql` creates the final 53-table schema.
- `indexes.sql` adds measured secondary indexes after the bulk load.
- `views.sql` creates reusable views such as `v_crash_facts`.

The earlier `01_create_core_tables.sql`, `02_create_child_tables.sql`,
`03_create_lookups.sql`, and `04_constraints_indexes.sql` files are retained
for schema history and are not the final build path.

## Load order

From the repository root, run:

~~~bash
mysql -u root -p < sql/schema/01_create_tables.sql
mysql -u root -p < sql/load/01_load_staging_tables.sql
mysql --local-infile=1 -u root -p < sql/load/02_load_staging_data.sql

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

mysql -u root -p -t < sql/load/12_load_verify.sql
# Optional, only after verification:
mysql -u root -p < sql/load/13_load_drop_staging.sql

mysql -u root -p < sql/schema/indexes.sql
mysql -u root -p < sql/schema/views.sql
~~~

See [`../docs/database-setup.md`](../docs/database-setup.md) for prerequisites,
reload cautions, and interpretation of the verification output.

## Saved-query conventions

Every new analysis file should:

- answer one clearly stated question;
- begin with an author, level, technique, and caveat header;
- use `USE fars;` or fully qualified table names;
- state what FARS codes mean and how unknown/excluded values are handled;
- make denominators explicit when reporting percentages or rates;
- preserve the correct data grain and avoid accidental row multiplication;
- use read-only SQL unless the file explicitly demonstrates a view or index;
- include the result-based insight in `dashboard/portfolio.py` when it is part
  of the project portfolio.

Example naming:

~~~text
q32_short_question.sql
m08_short_question.sql
saida_q12_advanced_short_question.sql
~~~

The file [`queries/README_saida_queries.md`](queries/README_saida_queries.md)
documents Saida's presentation portfolio and its cross-query consistency checks.

## Running a query

For a normal saved query:

~~~bash
mysql -u root -p < sql/queries/q23_school_bus_crashes_by_state.sql
~~~

For queries that read `v_crash_facts` or another saved view, run the relevant
view definition first:

~~~bash
mysql -u root -p < sql/schema/views.sql
mysql -u root -p < sql/queries/q22_drinking_speeding_after_dark.sql
~~~

For index demonstrations, use a database with the physical table and index
definitions already loaded. The `fars_analysis_31` view workspace is not a
replacement for physical-index experiments.

