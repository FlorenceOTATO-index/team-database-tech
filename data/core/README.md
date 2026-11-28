# `data/core/` — the 31-relation analysis core

Saida Mahmood · 2026-11-28

The subset of `data/processed/` used for severity analysis, gathered into one
folder so it is obvious which tables the analysis touches.

Which 31 relations, and why those and not the other 22, is in
[`../../docs/schema/core-schema.md`](../../docs/schema/core-schema.md).

## What's here

| Group | Count | Relations |
|---|---|---|
| Crash level | 6 | accident, acc_aux, miacc, midrvacc, crashrf, weather |
| Unit / vehicle | 8 | vehicle, parkwork, veh_aux, damage, vehiclesf, factor, maneuver, violatn, vision |
| Driver | 3 | driverrf, drimpair, distract |
| Person | 6 | person, per_aux, miper, drugs, personrf, race |
| Non-motorist | 2 | pbtype, safetyeq |
| Event sequence | 2 | cevent, vevent |
| Reference | 1 | code_labels |

**29 CSVs.** Copied unchanged from `data/processed/` (and
`data/processed/lookups/` for `code_labels.csv`), so they are byte-identical
to the files the whole team already uses. Git stores one copy of each.

## Two relations are missing, on purpose

`calendar` (366 rows) and `crash_unit` (57,537 rows) are part of the core
design but have no CSV here. They don't exist in `data/processed/` either —
normalization creates them, so they live only in the MySQL database:

- `calendar` was split out of `accident` for 3NF: `(YEAR, MONTH, DAY) → DAY_WEEK`
- `crash_unit` is the supertype of `vehicle` ∪ `parkwork`, created by
  decision **D5** in
  [`../../docs/schema/relational-schema.md`](../../docs/schema/relational-schema.md)

Both are reproducible from `sql/schema/` + `sql/load/`. See
[`../../docs/database-setup.md`](../../docs/database-setup.md).

## These are the pre-normalization files

Worth knowing before you join them. `data/processed/` holds the *cleaned
source*, which is what `src/etl/clean_raw.py` produced — before the
normalization splits were applied. The MySQL tables are narrower:

| | here (`data/core/`) | in MySQL |
|---|---|---|
| `accident` | 46 columns, still carries `DAY_WEEK` | 45 — `DAY_WEEK` moved to `calendar` |
| `vehicle` | 89 columns, carries `VIN_1..12` and 16 unit-grain columns | 73 — those moved to `vin_detail` and `crash_unit` |
| `person` | includes `MULTRACE` as found in source | `MULTRACE` moved here from `race` (D8) |

So a column you find here may sit in a different table in the database. The
row counts match; the column layouts don't always. When in doubt,
`relational-schema.md` describes the database, and this folder is the source
it was built from.

## The target

FARS holds only fatal crashes, so there is no non-severe crash to compare
against. The usable target is **person-level survival**: `person.INJ_SEV = 4`
is the fatal code, and among vehicle occupants it runs 38.8% died — balanced
enough to model. Among non-motorists it is roughly 94%, which is why the
detailed non-motorist relations (`nmcrash`, `nmimpair`, `nmprior`,
`nmdistract`) were left out.

## Read this before modelling

Some columns are recorded *because of* the outcome. A model that reads them
will score almost perfectly and predict nothing.

| Relation | Do not use as a feature |
|---|---|
| `person` | `INJ_SEV` (the target), `DEATH_YR`, `DEATH_MO`, `DEATH_DA`, `DEATH_HR`, `DEATH_MN`, `DOA`, `LAG_HRS`, `LAG_MINS`, `WORK_INJ` |
| `accident` | `FATALS` |
| `vehicle` | `DEATHS` |
| `parkwork` | `PDEATHS`, `PVEH_SEV` |
| `acc_aux` | `A_CRAINJ`, `A_PED_F`, `A_PEDAL_F` |
| `per_aux` | `A_PERINJ`, `A_DOA` |

These are the source files, so they carry **more** columns than the MySQL
tables, not fewer. Check what you select.

Two further cautions, both explained in `core-schema.md`:

- **`drugs` carries selection bias.** Fatally injured people are tested far
  more often than survivors, so the *presence* of a test row correlates with
  the outcome on its own. "Was a test done" leaks even though the result
  does not.
- **`race` needs a sentence, not silence.** It does not cause survival. If it
  predicts here it is standing in for something else — distance to trauma
  care, vehicle age, road design.

## Rebuilding this folder

```bash
cd team-database-tech
mkdir -p data/core
cp data/processed/{accident,acc_aux,miacc,midrvacc,crashrf,weather,\
vehicle,parkwork,veh_aux,damage,vehiclesf,factor,maneuver,violatn,vision,\
driverrf,drimpair,distract,person,per_aux,miper,drugs,personrf,race,\
pbtype,safetyeq,cevent,vevent}.csv data/core/
cp data/processed/lookups/code_labels.csv data/core/
ls data/core/*.csv | wc -l        # expect 29
```

Nothing here is edited, so `data/processed/` stays the single source of
truth. If the cleaning changes, re-run the copy.
