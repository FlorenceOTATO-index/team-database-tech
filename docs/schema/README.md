# Schema documentation

This folder documents the final normalized design for the FARS 2024 MySQL
database. The canonical DDL is [`../../sql/schema/01_create_tables.sql`](../../sql/schema/01_create_tables.sql);
the load sequence is in [`../../docs/database-setup.md`](../../docs/database-setup.md).

## Read in this order

1. **[`relational-schema.md`](relational-schema.md)** — all 53 relations,
   columns, keys, foreign keys, row counts, and design decisions.
2. **[`normalization.md`](normalization.md)** — functional dependencies,
   1NF/2NF/3NF checks, violations, decompositions, and lossless-join reasoning.
3. **[`core-schema.md`](core-schema.md)** — the 31-relation analysis core used
   by the survival/severity work.
4. **[`child_tables_reference.md`](child_tables_reference.md)** — source
   column lists, table hierarchy, and normalized child relations.
5. **[`00_source_columns.md`](00_source_columns.md)** — source inventories for
   the accident, vehicle, and person relations.
6. **[`../data_dictionary.md`](../data_dictionary.md)** — FARS column meanings
   and join keys.

## Final schema versus source files

The final database is not a one-to-one copy of the CSVs. The source data has
36 processed CSVs, while the normalized database has 53 tables. Normalization
creates relations such as:

- `calendar` from date-to-weekday dependency;
- `death_time` from hour/minute-to-time dependency;
- `vin_detail` and `pvin_detail` from VIN character dependencies;
- `crash_unit` as the supertype of in-transport and parked/working units;
- lookup/reference relations for code labels, state regions, age bands, and
  other repeated code meanings.

Use the final relational-schema document when writing SQL against MySQL. Use
the processed-data documentation when inspecting source CSVs.

## Analysis core

The 31-relation core is a logical analysis scope, not a second physical copy of
the entire database. The optional [`../../sql/tools/final_31_table.sql`](../../sql/tools/final_31_table.sql)
creates `fars_analysis_31` views over the final `fars` tables for Workbench
exploration. The dashboard and canonical load pipeline use `fars`.

The analysis core deliberately keeps relations relevant to crash, vehicle,
person, injury, event, and code-label analysis. Two core relations have no
source CSV in `data/core/` because they are derived during normalization:
`calendar` and `crash_unit`.

## Verification

Run the file-level checks:

~~~bash
python scripts/verify_normalization.py
~~~

Run the database load checks after importing:

~~~bash
mysql -u root -p -t < sql/load/12_load_verify.sql
~~~

The first command checks keys and normalization evidence against the processed
files. The second checks the live MySQL staging and target tables. They answer
different questions and both should pass after a clean build.

## Change protocol

When the schema changes:

1. update the design document and source/functional-dependency explanation;
2. update the canonical DDL in `sql/schema/01_create_tables.sql` or the relevant
   load script;
3. update [`docs/erd/README.md`](../erd/README.md) and diagrams when entities,
   keys, or relationships change;
4. update the expected counts and verification logic;
5. rebuild or reload in a scratch database;
6. run both verification commands and document any intentional count change.

