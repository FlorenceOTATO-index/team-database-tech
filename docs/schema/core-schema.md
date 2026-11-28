# Core schema — the 31 relations used for severity analysis

Author: Saida Mahmood | Date: 2026-11-28 | Branch: `saida/core-schema`
Companion to: [`relational-schema.md`](relational-schema.md) (Jue Wang — all 53 relations)
Diagram: [`../erd/`](../erd/)

## What this document is

A **reading view** of the full schema, not a replacement for it.

`relational-schema.md` documents all 53 relations and is the authority on
columns, keys and the design decisions D1–D9. Nothing here overrides it.

This file selects the **31 relations that carry information about whether a
person survives a fatal crash**, and records why the other 22 were left out.
It exists because a 53-box diagram cannot be read on a slide, and because an
analysis needs a defensible reason for every table it touches.

## What this document is NOT

**No table is dropped from the database.** All 53 stay loaded. The 53-relation
schema is what earns the "Dataset Complexity" marks (≥4 tables, ≥50k rows);
shrinking the real database would move the project *down* that scale, and
teammates' queries read tables listed here as "not used". This is a scoping
decision for one analysis and one diagram.

---

## The target variable

FARS contains **only fatal crashes**. All 36,297 crashes killed someone. So
there is no non-severe comparison group, and "predict whether a crash is
severe" has no negative class.

| Candidate target | Grain | Variation | Usable |
|---|---|---|---|
| Is this crash severe? | crash | none — all are fatal | no negative class |
| How many died? (`FATALS`) | crash | mean 1.08, min 1 | heavily skewed |
| **Did this person die?** (`INJ_SEV = 4`) | **person** | **38.8% died / 61.2% survived** | **yes** |

**The target is person-level survival.** Measured on the loaded data:
30,741 of 79,244 vehicle occupants died (38.8%).

Among the 9,020 non-motorists the rate is roughly 94%, leaving almost nothing
to predict. That asymmetry drives several of the cut decisions below.

---

## A. All 53 relations — kept or cut

Groups and row counts follow `relational-schema.md`.

### Core (6)

| Relation | Rows | |
|---|---|---|
| `accident` | 36,297 | **keep** |
| `calendar` | 366 | **keep** |
| `vehicle` | 56,011 | **keep** |
| `vin_detail` | 49,396 | cut |
| `person` | 88,326 | **keep** |
| `death_time` | 1,457 | cut |

### Crash-level (8)

| Relation | Rows | |
|---|---|---|
| `acc_aux` | 36,297 | **keep** |
| `cevent` | 99,225 | **keep** |
| `crashrf` | 36,587 | **keep** |
| `weather` | 36,692 | **keep** |
| `miacc` | 36,297 | **keep** |
| `midrvacc` | 36,229 | **keep** |
| `parkwork_hazmat` | 1,070 | cut |
| `crash_pbszone` | 8,419 | cut |

### Unit supertype (1)

| Relation | Rows | |
|---|---|---|
| `crash_unit` | 57,537 | **keep** |

### Vehicle-level (16)

| Relation | Rows | |
|---|---|---|
| `damage` | 240,091 | **keep** |
| `distract` | 56,026 | **keep** |
| `drimpair` | 56,181 | **keep** |
| `driverrf` | 62,603 | **keep** |
| `factor` | 56,076 | **keep** |
| `maneuver` | 56,018 | **keep** |
| `vehiclesf` | 56,013 | **keep** |
| `violatn` | 59,670 | **keep** |
| `vision` | 56,049 | **keep** |
| `veh_aux` | 56,011 | **keep** |
| `vevent` | 120,270 | **keep** |
| `parkwork` | 1,526 | **keep** |
| `pvehiclesf` | 1,526 | cut |
| `vsoe` | 120,270 | cut |
| `vpicdecode` | 55,087 | cut |
| `vpictrailerdecode` | 1,639 | cut |

### Person-level (11)

| Relation | Rows | |
|---|---|---|
| `drugs` | 128,399 | **keep** |
| `miper` | 64,616 | **keep** |
| `per_aux` | 88,326 | **keep** |
| `personrf` | 88,343 | **keep** |
| `race` | 88,517 | **keep** (with a caveat — see section E) |
| `pbtype` | 8,940 | **keep** |
| `safetyeq` | 9,020 | **keep** |
| `nmcrash` | 13,054 | cut |
| `nmdistract` | 9,020 | cut |
| `nmimpair` | 9,037 | cut |
| `nmprior` | 9,344 | cut |

### Normalization lookups (8)

| Relation | Rows | |
|---|---|---|
| `vpic_labels` | 3,170 | cut |
| `pvin_detail` | 1,465 | cut |
| `state_region` | 51 | cut |
| `roadfc_inter` | 7 | cut |
| `junc_intsec` | 4 | cut |
| `age_band_map` | 13 | cut |
| `ped_crash_group` | 51 | cut |
| `bike_crash_group` | 66 | cut |

### ETL lookups (3)

| Relation | Rows | |
|---|---|---|
| `code_labels` | 8,892 | **keep** |
| `county` | 2,827 | cut |
| `city` | 5,507 | cut |

**31 kept · 22 cut · 53 total.**

---

## B. The 31-relation core schema

Keys and FKs as documented in `relational-schema.md`.

### Crash level — circumstances shared by everyone in the crash (7)

| Relation | PK | FK | Rows | Carries |
|---|---|---|---|---|
| `accident` | `ST_CASE` | `(YEAR, MONTH, DAY)` → `calendar` | 36,297 | time, light, road, work zone, weather code |
| `acc_aux` | `ST_CASE` | → `accident` | 36,297 | FARS-derived crash flags |
| `miacc` | `ST_CASE` | → `accident` | 36,297 | imputed crash values (`A1`–`A10`) |
| `midrvacc` | `ST_CASE` | → `accident` | 36,229 | imputed driver values (`A1`–`A10`) |
| `crashrf` | `(ST_CASE, CRASHRF)` | → `accident` | 36,587 | crash-related factors (multivalued) |
| `weather` | `(ST_CASE, WEATHER)` | → `accident` | 36,692 | weather conditions (multivalued) |
| `calendar` | `(YEAR, MONTH, DAY)` | — | 366 | day of week |

### Unit and vehicle level — what the person was riding in (10)

| Relation | PK | FK | Rows | Carries |
|---|---|---|---|---|
| `crash_unit` | `(ST_CASE, VEH_NO)` | → `accident` | 57,537 | supertype; `unit_type`, body, make, model year, impact point, rollover |
| `vehicle` | `(ST_CASE, VEH_NO)` | → `crash_unit` (D5), `accident` | 56,011 | subtype `'V'`; travel speed, deformity, pre-crash movement |
| `parkwork` | `(ST_CASE, VEH_NO)` | → `crash_unit` (D5), `accident` (D3) | 1,526 | subtype `'P'`; stationary units |
| `veh_aux` | `(ST_CASE, VEH_NO)` | → `vehicle` | 56,011 | FARS-derived vehicle flags |
| `damage` | `(ST_CASE, VEH_NO, DAMAGE)` | → `vehicle` | 240,091 | damaged areas — best proxy for impact force |
| `vehiclesf` | `(ST_CASE, VEH_NO, VEHICLESF)` | → `vehicle` | 56,013 | vehicle-related factors |
| `factor` | `(ST_CASE, VEH_NO, VEHICLECC)` | → `vehicle` | 56,076 | contributing vehicle conditions |
| `maneuver` | `(ST_CASE, VEH_NO, MANEUVER)` | → `vehicle` | 56,018 | driver manoeuvre |
| `violatn` | `(ST_CASE, VEH_NO, VIOLATION)` | → `vehicle` | 59,670 | violations charged |
| `vision` | `(ST_CASE, VEH_NO, VISION)` | → `vehicle` | 56,049 | vision obscured |

### Driver level — the driver's state affects every occupant (3)

| Relation | PK | FK | Rows |
|---|---|---|---|
| `driverrf` | `(ST_CASE, VEH_NO, DRIVERRF)` | → `vehicle` | 62,603 |
| `drimpair` | `(ST_CASE, VEH_NO, DRIMPAIR)` | → `vehicle` | 56,181 |
| `distract` | `(ST_CASE, VEH_NO, DRDISTRACT)` | → `vehicle` | 56,026 |

### Person level — the row being predicted (6)

| Relation | PK | FK | Rows | Carries |
|---|---|---|---|---|
| `person` | `(ST_CASE, VEH_NO, PER_NO)` | → `accident` | 88,326 | **`INJ_SEV` is the target**; age, seat, restraint, air bag, ejection |
| `per_aux` | `(ST_CASE, VEH_NO, PER_NO)` | → `person` | 88,326 | FARS-derived person flags |
| `miper` | `(ST_CASE, VEH_NO, PER_NO)` | → `person` | 64,616 | imputed person values (`P1`–`P10`) |
| `drugs` | `drug_id` (surrogate, D2) | → `person` | 128,399 | drug test results |
| `personrf` | `(ST_CASE, VEH_NO, PER_NO, PERSONRF)` | → `person` | 88,343 | person-related factors |
| `race` | `(ST_CASE, VEH_NO, PER_NO, RACE_ORDER)` | → `person` | 88,517 | see section E before using |

### Non-motorist level (2)

| Relation | PK | FK | Rows |
|---|---|---|---|
| `pbtype` | `(ST_CASE, VEH_NO, PER_NO)` | → `person` | 8,940 |
| `safetyeq` | `(ST_CASE, VEH_NO, PER_NO)` | → `person` | 9,020 |

### Event sequence (2)

| Relation | PK | FK | Rows |
|---|---|---|---|
| `cevent` | `(ST_CASE, EVENTNUM)` | → `accident` | 99,225 |
| `vevent` | `(ST_CASE, VEH_NO, VEVENTNUM)` | → `crash_unit` (D5), `cevent` (D6) | 120,270 |

### Reference (1)

| Relation | PK | Rows |
|---|---|---|
| `code_labels` | `` (`column`, code) `` | 8,892 |

---

## C. What was cut, and why

**22 relations removed.** Each cut follows one of six rules.

### Rule 1 — VIN decode describes the vehicle model, not the crash (5)

`vpicdecode` (126 columns) · `vpictrailerdecode` · `vin_detail` ·
`pvin_detail` · `vpic_labels`

These decode the VIN into manufacturing specifications — plant city, battery
chemistry, engine displacement. The crash-relevant vehicle facts (`BODY_TYP`,
`MOD_YEAR`, `GVWR_FROM`/`GVWR_TO`, `MAKE`) were moved onto `crash_unit` by
decision **D9**, so they are already in the core.

`vpicdecode` does hold a few plausibly relevant fields (`CURBWEIGHTLB`,
`SEATSCOUNT`, the airbag-location and driver-assist columns). If the analysis
later needs vehicle mass or safety equipment as features, bring back
`vpicdecode` alone — not the other four.

### Rule 2 — lookups that decode a code already present (8)

`state_region` · `county` · `city` · `roadfc_inter` · `junc_intsec` ·
`age_band_map` · `ped_crash_group` · `bike_crash_group`

Per `relational-schema.md`, these hold the right-hand sides of transitive
functional dependencies and are **not FK targets**. They map a code to a
display name or to a coarser re-binning of the same code. A model reads the
code; the name adds nothing. `county` and `city` are name lookups — the
numeric codes are already columns on `accident`.

### Rule 3 — non-motorist detail has almost no outcome variation (4)

`nmcrash` · `nmimpair` · `nmprior` · `nmdistract`

Roughly 94% of the 9,020 non-motorists die. With a near-constant outcome,
detailed non-motorist factors have very little to separate. `pbtype` and
`safetyeq` are kept because they describe the crash configuration and are
useful descriptively.

### Rule 4 — redundant with a kept relation (1)

`vsoe` — 120,270 rows, the same count as `vevent`, and per **D7** its PK
`(ST_CASE, VEH_NO, VEVENTNUM)` is `vevent`'s PK. It adds `SOE` and `AOI`,
which `cevent` already carries for the same event (**D6**).

### Rule 5 — too few rows to support a person-level model (3)

`parkwork_hazmat` (1,070) · `crash_pbszone` (8,419) · `pvehiclesf` (1,526)

Narrow subsets of specific crash types.

### Rule 6 — leakage (1)

`death_time` (1,457) — a row exists here only when the person died. See
section D.

---

## D. Leakage — columns recorded *because of* the outcome

A model using any of these would score near-perfectly and predict nothing.
Exclude them before any modelling. Column names taken from
`relational-schema.md`.

### Direct leakage — exclude without exception

| Relation | Columns | Why |
|---|---|---|
| `person` | `INJ_SEV` | the target itself |
| `person` | `DEATH_YR`, `DEATH_MO`, `DEATH_DA`, `DEATH_HR`, `DEATH_MN` | only populated if the person died |
| `person` | `DOA`, `LAG_HRS`, `LAG_MINS`, `WORK_INJ` | dead on arrival; crash-to-death lag; fatal-injury-at-work flag |
| `accident` | `FATALS` | the count of deaths being predicted |
| `vehicle` | `DEATHS` | deaths in this vehicle |
| `parkwork` | `PDEATHS`, `PVEH_SEV` | same, for stationary units |
| `acc_aux` | `A_CRAINJ`, `A_PED_F`, `A_PEDAL_F` | derived injury/fatality categories |
| `per_aux` | `A_PERINJ`, `A_DOA` | derived person injury category |
| `death_time` | whole relation | cut for this reason |

**The `*_aux` relations need reading, not trusting.** `acc_aux`, `veh_aux`
and `per_aux` are FARS-derived flag sets. Some flags are safe crash
descriptors; the ones above encode the answer. Check each flag against the
FARS manual before using it.

### Borderline — defensible either way, but say which you chose

| Relation | Columns | The issue |
|---|---|---|
| `accident` | `ARR_HOUR`, `ARR_MIN`, `HOSP_HR`, `HOSP_MN`, `NOT_HOUR`, `NOT_MIN` | EMS notification, arrival and hospital times. These happen *after* the crash. For "crash characteristics → survival" they are leakage-adjacent. For "does response time affect survival" they are the whole point. |
| `person` | `HOSPITAL`, `EXTRICAT`, `DSTATUS` | post-crash handling |
| `accident` | `PERMVIT`, `PERNOTMVIT` | counts of people involved — not deaths, but correlated with crash scale |

### Selection bias in the `drugs` relation

128,399 drug-test rows across 88,326 people. In FARS, **fatally injured
people are tested far more often than survivors** — a death usually means an
autopsy. So the *presence* of a drug test row correlates with the outcome,
independently of what the test found.

Using "was a drug test performed" as a feature therefore leaks. Using the
*result* is legitimate, but only on the tested subset, and that subset is not
a random sample. State this if the analysis uses `drugs`.

---

## E. `race` — kept, with a required caveat

`race` is in the core because it is in the data and excluding a variable
silently is its own choice. But it must not go into a model without comment.

Race does not cause a person to survive a crash. If it predicts anything
here, it is standing in for something else — distance to a trauma centre,
vehicle age, road design, access to care. A model that uses it and reports
nothing further has produced a finding about healthcare access and labelled
it a finding about race.

The report's "limitations, risks and biases" section should say which of
these was done and why. Either choice is defensible. Silence is not.

---

## F. Features to pull from the large relations

`accident` has 45 columns, `vehicle` 73, `person` 38. A model wants a subset.

### From `person` — the outcome and the strongest predictors

| Column | Role |
|---|---|
| `INJ_SEV` | **target** (`= 4` is the fatal code) |
| `ST_CASE`, `VEH_NO`, `PER_NO` | key |
| `AGE` | strongest demographic predictor |
| `SEAT_POS` | front row ≈ 1.9× the death rate of the second row |
| `REST_USE`, `REST_MIS` | restraint use and misuse |
| `AIR_BAG` | deployment |
| `EJECTION`, `EJ_PATH` | likely the strongest single predictor in the relation |
| `PER_TYP` | occupant vs non-motorist discriminator |
| `SEX` | demographic |
| `DRINKING`, `ALC_RES` | alcohol — see the selection-bias note above |

### From `accident` — crash circumstances

`HOUR`, `MINUTE`, `MONTH`, `DAY`, `LGT_COND`, `WEATHER`, `WRK_ZONE`,
`SCH_BUS`, `RUR_URB`, `FUNC_SYS`, `REL_ROAD`, `TYP_INT`, `MAN_COLL`,
`HARM_EV`, `RELJCT1`, `RELJCT2`, `NHS`, `ROUTE`, `STATE`, `VE_TOTAL`

Not `FATALS`, `PERMVIT`, `PERNOTMVIT` — see section D.

### From `crash_unit` — unit characteristics (D9)

`unit_type`, `BODY_TYP`, `MOD_YEAR`, `IMPACT1`, `ROLLOVER`, `GVWR_FROM`,
`GVWR_TO`, `MAKE`, `SPEC_USE`, `EMER_USE`, `FIRE_EXP`, `TOW_VEH`

### From `vehicle` — motion and damage

`TRAV_SP`, `VSPD_LIM`, `SPEEDREL`, `DEFORMED`, `M_HARM`, `VALIGN`,
`VPROFILE`, `VSURCOND`, `VTRAFWAY`, `VNUM_LAN`, `HIT_RUN`, `TOWED`,
`P_CRASH1`, `P_CRASH2`, `P_CRASH3`, `PCRASH4`, `PCRASH5`, `ACC_TYPE`,
`NUMOCCS`, `DR_DRINK`

Not `DEATHS`.

### From the multivalued relations

`damage`, `crashrf`, `weather`, `vehiclesf`, `factor`, `maneuver`,
`violatn`, `vision`, `driverrf`, `drimpair`, `distract`, `personrf` each
hold zero or more codes per parent row. For modelling, pivot each to
indicator columns or to a count. `damage` is the most informative — it
records every damaged area, so the number of distinct areas is a usable
proxy for impact severity.

---

## G. Two corrections to existing documentation

Noted here rather than edited into another author's file.

1. **`relational-schema.md` → `drugs`** is labelled "Columns (9)" but lists
   ten names: `drug_id`, `ST_CASE`, `VEH_NO`, `PER_NO`, `DRUGSPEC`,
   `DRUGMETHOD`, `DRUGRES`, `DRUGQTY`, `DRUGACTQTY`, `DRUGUOM`. The EER
   diagram shows 10. The count should read 10.

2. **`parkwork` foreign keys.** Decision **D3** states "no FK to `vehicle`"
   and decision **D5** adds "FK → `crash_unit`". Both hold, but quoting D3
   alone — as a short diagram annotation does — reads as though `parkwork`
   has no parent unit. It has two FKs: `ST_CASE` → `accident` and
   `(ST_CASE, VEH_NO)` → `crash_unit`. It has none to `vehicle`.

---

## H. Where the data is

The 31 relations are gathered in [`../../data/core/`](../../data/core/), copied
unchanged from `data/processed/`. Twenty-nine of them; `calendar` and
`crash_unit` are created by normalization and exist only in MySQL, so they
have no CSV in either folder. [`../../data/core/README.md`](../../data/core/README.md)
covers that and the column differences between the source CSVs and the
loaded tables.

Every row count in section B is taken from `relational-schema.md` and is
reproducible from the loaded database with a `COUNT(*)`.
