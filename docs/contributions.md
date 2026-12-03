# Contributions

This file summarizes the work visible in the repository. Git history and pull
requests remain the authoritative evidence for exact authorship and dates.

| Member | Role / focus | Representative evidence |
|---|---|---|
| Jue Wang | Normalization, final relational schema, data verification, and SQL/dashboard analysis | [`docs/schema/relational-schema.md`](schema/relational-schema.md), [`docs/schema/normalization.md`](schema/normalization.md), [`docs/schema/import_verification.md`](schema/import_verification.md), [`sql/queries/09_monthly_stats.sql`](../sql/queries/09_monthly_stats.sql), [`sql/queries/11_weather_when_avg_death.sql`](../sql/queries/11_weather_when_avg_death.sql) |
| Ryan Williams | Query portfolio, measured indexes/views, and dashboard map/index work | [`sql/schema/indexes.sql`](../sql/schema/indexes.sql), [`sql/schema/views.sql`](../sql/schema/views.sql), [`sql/queries/q31_pedestrian_deaths_index.sql`](../sql/queries/q31_pedestrian_deaths_index.sql), [`dashboard/charts.py`](../dashboard/charts.py) |
| Tzu Yang (Matt) | Query portfolio and advanced SQL analysis | [`sql/queries/m01_crash_type_by_area.sql`](../sql/queries/m01_crash_type_by_area.sql), [`sql/queries/m03_hourly_speeding.sql`](../sql/queries/m03_hourly_speeding.sql), [`sql/queries/m06_state_speeding_gap.sql`](../sql/queries/m06_state_speeding_gap.sql), [`docs/matt_queries.md`](matt_queries.md) |
| Saida Mahmood | SQL portfolio, ER/EER diagrams, and dashboard vehicle/seat analysis | [`sql/queries/README_saida_queries.md`](../sql/queries/README_saida_queries.md), [`docs/erd/fars_full_eer.png`](erd/fars_full_eer.png), [`docs/erd/fars_core_eer.svg`](erd/fars_core_eer.svg), [`sql/queries/saida_q08_advanced_window_seat_rank.sql`](../sql/queries/saida_q08_advanced_window_seat_rank.sql) |

## Keeping this file current

When a contribution is merged:

1. add or update the member's row;
2. link to the actual files that demonstrate the work;
3. use the exact member name used in `dashboard/query_pages.py` (`MEMBERS`);
4. record the branch or pull request in the commit history rather than
   replacing evidence links with placeholders;
5. keep the team table in the root `README.md` synchronized.

Do not use this file to assign credit retroactively without checking the SQL
headers, `dashboard/query_pages.py`, and Git history.

