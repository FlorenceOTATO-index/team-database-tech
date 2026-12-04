# ER / EER diagrams — FARS 2024

This folder contains the project's ER/EER diagrams for the final normalized
database. The diagrams are documentation artifacts; the canonical relation and
column definitions remain in
[`../schema/relational-schema.md`](../schema/relational-schema.md) and the
canonical DDL remains in [`../../sql/schema/01_create_tables.sql`](../../sql/schema/01_create_tables.sql).

## Files

| File | Purpose |
|---|---|
| `fars_core31_eer.png` / `fars_core31_eer.svg` | EER diagram of the 31-relation analysis core (the final schema in `core-schema.md`), with the 22 relations outside the core listed by cut rule |
| `fars_full_eer.png` | Full 53-relation Chen/EER diagram for the report appendix |
| `fars_eer_full.png` / `fars_eer_full.svg` | Midterm source of the full 53-relation diagram |
| `fars_core_eer.png` / `fars_core_eer.svg` | Readable six-entity EER view with `CRASH_UNIT` subtypes, `PERSON`, and lookups |
| `fars_core_er.png` / `fars_core_er.svg` | Plain ER view of the same design without the specialization notation |

The SVG files are the editable sources. The PNG files are presentation/export
versions. Working notebook copies remain under `notebooks/saida/`.

`scripts/draw_eer.py` regenerates the two script-drawn diagrams (it needs
`rsvg-convert` for the PNG):

~~~bash
python scripts/draw_eer.py          # 31-relation core -> fars_core31_eer.*
python scripts/draw_eer.py --full   # all 53 relations -> fars_eer_full.*
~~~

## Design scope

The six-entity diagrams are the **design core**, not the entire 31-relation
analysis core. The 31-relation analysis scope is documented in
[`../schema/core-schema.md`](../schema/core-schema.md); it includes the
relations needed for person-survival/severity analysis and is drawn in
`fars_core31_eer.png`.

The two important specializations are:

| Supertype | Discriminator | Subtypes | Expected relationship |
|---|---|---|---|
| `CRASH_UNIT` | `unit_type` | `vehicle` and `parkwork` | disjoint and total |
| `PERSON` | `PER_TYP` | occupants and non-motorists in one relation | discriminator-based |

For the loaded FARS 2024 data:

- `crash_unit` has 57,537 rows: 56,011 `vehicle` rows plus 1,526
  `parkwork` rows;
- `person` has 88,326 rows: 79,306 occupants plus 9,020 non-motorists;
- the crash-unit subtype key sets are disjoint.

`CRASH_UNIT` needs a supertype because event/VIN-related source files include
both in-transport and parked/working units. `PERSON` stays in one table because
both groups share the same person-grain attributes and are separated by
`PER_TYP`.

## How to read the notation

| Symbol | Meaning |
|---|---|
| Rectangle | Entity |
| Double rectangle | Weak entity |
| Diamond | Relationship |
| Double diamond | Identifying relationship |
| Ellipse | Attribute |
| Underlined attribute | Key |
| Dashed-underlined attribute | Partial key |
| Double line | Total participation |
| Single line | Partial participation |
| Dashed line | Logical relationship not enforced as a direct foreign key |
| Circled `d` | Disjoint specialization |

## Verification

The diagrams should be checked against a fresh load rather than edited to match
a guess:

~~~bash
mysql -u root -p -t < sql/load/12_load_verify.sql
~~~

For a schema change, update the relational-schema document and DDL first, then
regenerate or redraw the diagrams, export the PNG/SVG artifacts, and update the
file table above. Do not treat a diagram as the source of truth for column
names or foreign keys.

