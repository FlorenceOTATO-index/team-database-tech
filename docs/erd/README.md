# ER / EER diagrams — FARS 2024

Saida Mahmood · 2026-11-28

This folder holds the project's diagrams. It closes the TODO at the bottom of
[`../schema/relational-schema.md`](../schema/relational-schema.md)
("ER diagram — TODO: draw and export from this schema").

The diagrams were previously only in `notebooks/saida/`. The root README
says schema work belongs in `sql/schema/` + `docs/erd/`, so they live here
now; the notebook copies stay where they are as working history.

## Files

| File | What it shows |
|---|---|
| `fars_full_eer.png` | **All 53 relations.** Chen notation, with row counts, participation measured on the loaded database, and a legend grouping every table by its role. For the report appendix — too dense for a slide. |
| `fars_core_eer.png` / `.svg` | The six-entity core: `ACCIDENT`, `CRASH_UNIT` → `VEHICLE` / `PARKED_WORK_VEH`, `PERSON`, and the lookups. Both specializations, readable on a slide. |
| `fars_core_er.png` / `.svg` | Plain ER version of the same core — no specialization, attributes on one level. Useful for showing why EER notation was needed. |

Sources (`.svg`) are the editable originals.

## Not yet drawn

[`../schema/core-schema.md`](../schema/core-schema.md) defines a **31-relation
analysis core** — the relations that carry information about whether a person
survives a fatal crash. No diagram of that view exists yet. `fars_core_eer`
above is the six-entity design core, which is a different and smaller thing.

- [ ] Draw `fars_analysis_core.png` from the 31 relations in `core-schema.md`

## How to read them

Chen notation, as taught in DATA 201:

| Symbol | Meaning |
|---|---|
| Rectangle | Entity |
| Double rectangle | Weak entity — identified through its owner |
| Diamond | Relationship |
| Double diamond | Identifying relationship |
| Ellipse | Attribute |
| Underlined attribute | Key |
| Dashed-underlined attribute | Partial key |
| Double line | Total participation — every instance takes part |
| Single line | Partial participation |
| Dashed line | Logical link, not enforced by a foreign key |
| Circled `d` | Disjoint specialization (IS-A); subtypes do not overlap |

## The two specializations

Both are **disjoint** and **total**, verified against the loaded data:

| Supertype | Discriminator | Subtypes | Check |
|---|---|---|---|
| `CRASH_UNIT` | `unit_type` | `vehicle` 56,011 + `parkwork` 1,526 | = 57,537, overlap 0 |
| `PERSON` | `PER_TYP` | occupant 79,306 + non-motorist 9,020 | = 88,326 |

They map to tables differently, and this is the part worth explaining out
loud:

- **`CRASH_UNIT` maps to three tables** — the supertype plus one per subtype —
  because `vehicle` (73 columns) and `parkwork` (39 columns) hold genuinely
  different attributes.
- **`PERSON` maps to one table** with `PER_TYP` as a discriminator, because
  occupants and non-motorists share the same columns. A second table would
  force a `UNION` into every person-level query for no gain.

Design decisions D1–D9 behind these are in
[`../schema/relational-schema.md`](../schema/relational-schema.md).

## Verifying a diagram against the database

`sql/schema/05_core_schema_check.sql` re-measures the row counts and the
disjoint/total checks shown on the diagrams:

```bash
mysql -u root -p < sql/schema/05_core_schema_check.sql
```

Run it after any reload so the diagrams cannot drift from the data.
