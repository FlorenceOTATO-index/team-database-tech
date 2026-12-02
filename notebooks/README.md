# Notebooks

This folder is for exploratory analysis, schema design history, and reproducible
investigation before code is promoted into a script or SQL file.

## Conventions

- Name new notebooks `NN_initials_topic.ipynb`, for example
  `03_sm_schema_design.ipynb`.
- Each contributor uses their own notebook; do not edit another person's
  notebook to avoid large merge conflicts.
- Keep the notebook focused on one question or design decision.
- Start with a short markdown cell describing the data source, grain, filters,
  and expected output.
- Use paths relative to the repository root or derive them from the notebook
  location. Do not depend on a personal absolute path.
- Do not store passwords, API keys, or a copied `.env` in a notebook.

## Data access

Use the committed cleaned files for local exploration:

- `../data/processed/` is the cleaned source-level dataset;
- `../data/core/` is the compact analysis subset;
- `../data/raw/` is optional and is never committed.

The final MySQL design is not identical to the CSV layout. When comparing
notebook output with SQL output, use
[`../docs/schema/relational-schema.md`](../docs/schema/relational-schema.md) to
identify normalized tables, derived relations, and moved columns.

## Before committing

1. Restart the kernel and run all cells from a clean state.
2. Clear large transient outputs unless the output is evidence needed by the
   report.
3. Check that the notebook does not create or overwrite files outside the
   intended project folders.
4. Move reusable cleaning logic into `src/etl/` and reusable analysis into
   `sql/queries/` or a documented Python script.
5. Run `git diff --check` and inspect the notebook diff.

The notebooks under `notebooks/saida/` contain schema-design and diagram history;
the exported diagrams used by the project are in `docs/erd/`.

