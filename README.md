# team-database-tech

SJSU DATA 201 Database Technology team project using the **NHTSA Fatality
Analysis Reporting System (FARS) 2024 national dataset**. FARS is a census of
fatal motor-vehicle crashes on U.S. public roads. The project cleans the source
CSV files, normalizes them into a MySQL database, answers analytical questions
with SQL, and presents selected results in a live Flask/Plotly dashboard.

## Current project facts

- Source: FARS 2024 national data.
- Source data: 36 processed FARS CSVs plus three lookup CSVs loaded into the
  staging database (`code_labels`, `county`, and `city`).
- Final MySQL database: 53 tables, loaded by the scripts in `sql/load/`.
- Analysis core: 31 relations described in `docs/schema/core-schema.md`; two
  of those (`calendar` and `crash_unit`) are derived in MySQL rather than
  copied as CSVs.
- Dashboard: live Overview charts, one tab per presented query (question → SQL → result → insight → two charts), and a database/schema page.

## Team

| Member | Main contribution |
|---|---|
| Ryan Williams | Query portfolio, indexes/views, and dashboard map/index charts |
| Tzu Yang (Matt) | Query portfolio and dashboard crash-time/rollover charts |
| Jue Wang | Normalization, relational schema, SQL portfolio, and dashboard month/weather charts |
| Saida Mahmood | SQL portfolio, ER/EER diagrams, and dashboard vehicle/seat charts |

Contribution evidence is tracked in [`docs/contributions.md`](docs/contributions.md).

## Repository map

~~~text
team-database-tech/
├── data/
│   ├── raw/          original FARS CSVs; downloaded locally and never committed
│   ├── processed/    reproducible cleaned CSVs and lookup files
│   └── core/         29 CSVs used by the 31-relation analysis core
├── src/etl/          reproducible cleaning/path/database helpers
├── scripts/          download and normalization-verification utilities
├── sql/
│   ├── schema/       canonical 53-table DDL, indexes, and saved views
│   ├── load/         staging, transformation, verification, and cleanup SQL
│   ├── queries/      one analytical question per SQL file
│   └── tools/        optional 31-relation Workbench view workspace
├── dashboard/        Flask + PyMySQL + Plotly live dashboard
├── notebooks/        exploratory notebooks and working schema history
├── docs/             setup, schema, data dictionary, ERD, and contribution docs
└── reports/          report/slides workspace
~~~

## Where to put new work

| Work | Location |
|---|---|
| Raw-data cleaning | `src/etl/`; output goes to `data/processed/` |
| Schema or normalization | `sql/schema/` and the relevant `docs/` file |
| Database load change | `sql/load/` |
| Analytical question | `sql/queries/<name>.sql` |
| Dashboard chart | Overview: `dashboard/charts.py`, `figures.py`, `static/app.js`; query tabs: `query_pages.py`, `query_figures.py` (see [`dashboard/AGENTS.md`](dashboard/AGENTS.md)) |
| Exploration | `notebooks/<number>_<initials>_<topic>.ipynb` |
| Report or presentation | `reports/` |

## Quick start

Requirements: Git, Python 3.10+, and MySQL 8. MySQL Workbench is optional.

~~~bash
git clone https://github.com/FlorenceOTATO-index/team-database-tech.git
cd team-database-tech

python3 -m venv .venv
source .venv/bin/activate                 # Windows: .venv\Scripts\activate
python -m pip install -r requirements.txt

cp .env.example .env                      # fill in your local MySQL password
~~~

The cleaned data is committed, so the raw download is optional. Download the
raw files only when you need to inspect or rebuild the cleaning step:

~~~bash
python scripts/download_data.py             # downloads FARS 2024 into data/raw/
python -m src.etl.clean_raw                 # rebuilds data/processed/ from raw data
~~~

To create and load MySQL, follow [`docs/database-setup.md`](docs/database-setup.md).
The canonical pipeline is:

~~~text
sql/schema/01_create_tables.sql
sql/load/01_load_staging_tables.sql
sql/load/02_load_staging_data.sql
sql/load/03_load_reference.sql through 11_load_person_children.sql
sql/load/12_load_verify.sql
sql/load/13_load_drop_staging.sql (optional, after verification)
sql/schema/indexes.sql and sql/schema/views.sql
~~~

The older `01_create_core_tables.sql`, `02_create_child_tables.sql`,
`03_create_lookups.sql`, and `04_constraints_indexes.sql` files are retained as
schema-history/prototype material. Do not use them for the final 53-table load.

## Dashboard

~~~bash
python dashboard/check.py                  # requires the loaded fars database
python dashboard/app.py
~~~

Open <http://127.0.0.1:8050>. Set another port with, for example,
`DASHBOARD_PORT=5050 python dashboard/app.py`.

The dashboard runs chart SQL live against `fars`, applies filter values as
parameters, shows the exact SQL and result rows, gives each presented query its
own tab (question → SQL → result → insight → two charts), and shows live database
metadata. Read [`dashboard/README.md`](dashboard/README.md)
for the architecture and [`dashboard/DEMO.md`](dashboard/DEMO.md) for the
presentation script. Before changing dashboard code, read
[`dashboard/AGENTS.md`](dashboard/AGENTS.md).

## Data and security rules

- Never commit `data/raw/`; it is large and reproducible from NHTSA.
- Never edit a processed CSV by hand. Rebuild it with `src/etl/clean_raw.py`.
- Keep generated processed files and their manifest together.
- Never commit `.env`, database passwords, or private credentials.
- Treat FARS unknown codes as codes until the schema/query explicitly defines
  how they should be interpreted.
- Do not use outcome-derived columns as predictive features. The modelling
  cautions are documented in [`data/core/README.md`](data/core/README.md).

## Git workflow

Work on a branch and open a pull request; do not push directly to `main`.

~~~bash
git checkout main
git pull origin main
git checkout -b yourname/short-description

git status
git add path/to/specific/files
git commit -m "Describe the change"
git push -u origin yourname/short-description
~~~

Before opening a PR, run the relevant verification script, inspect
`git diff --check`, and confirm that no `.env`, raw data, or virtual-environment
files are staged.

## Naming conventions

| Item | Convention | Example |
|---|---|---|
| Branch | `name/short-description` | `jue/query-weather` |
| Schema/load SQL | numbered execution order | `sql/load/08_load_crash_children.sql` |
| Query SQL | one question per file | `sql/queries/q23_school_bus_crashes_by_state.sql` |
| Notebook | number, initials, topic | `notebooks/03_sm_schema_design.ipynb` |
| Python cleaning script | verb/object | `src/etl/clean_raw.py` |
| SQL identifiers | `snake_case`; keywords uppercase | `SELECT st_case FROM accident` |

## References

- [NHTSA FARS overview and manuals](https://www.nhtsa.gov/research-data/fatality-analysis-reporting-system-fars)
- [FARS 2024 national downloads](https://www.nhtsa.gov/file-downloads?p=nhtsa/downloads/FARS/2024/National/)
- [`docs/database-setup.md`](docs/database-setup.md)
- [`docs/schema/relational-schema.md`](docs/schema/relational-schema.md)
- [`docs/data_dictionary.md`](docs/data_dictionary.md)

