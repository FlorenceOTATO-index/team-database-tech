"""SQL loaders for Matt's seven optional new contribution queries.

Importing this module performs no file/database I/O. load_sql reads only the
chosen file's result SELECT and replaces its filter marker with Ryan's {f}.
Nothing is registered with the shared dashboard.
"""
from __future__ import annotations

from pathlib import Path

AUTHOR = 'Tzu-Yang Huang (Matt)'
FILTER_MARKER = '/* MATT_FILTER */'
SQL_SPECS = {
    'M01': {'file': 'sql/queries/m01_crash_type_by_area.sql', 'level': 'basic',
            'question': 'How do fatal-crash counts and mean fatalities differ by area and crash type?'},
    'M02': {'file': 'sql/queries/m02_body_type_mix.sql', 'level': 'basic',
            'question': 'What body types make up the vehicles in each crash type?'},
    'M03': {'file': 'sql/queries/m03_hourly_speeding.sql', 'level': 'advanced',
            'question': 'How do hourly speeding shares and percentiles differ by crash type?'},
    'M04': {'file': 'sql/queries/m04_rollover_by_body_type.sql', 'level': 'advanced',
            'question': 'How does rollover vary by body type when every vehicle is recorded non-speeding?'},
    'M05': {'file': 'sql/queries/m05_speeding_rollover_joint.sql', 'level': 'advanced',
            'question': 'How do speeding and rollover co-occur on the same vehicle?'},
    'M06': {'file': 'sql/queries/m06_state_speeding_gap.sql', 'level': 'advanced',
            'question': 'How do state speeding shares differ between one- and multiple-vehicle crashes?'},
    'M07': {'file': 'sql/queries/m07_area_type_hour_rollup.sql', 'level': 'advanced',
            'question': 'How do detail and weighted subtotal speeding shares differ by area, crash type and hour band?'},
}
for _spec in SQL_SPECS.values():
    _spec.update(author=AUTHOR, member='Tzu Yang', optional=True, filter_alias='a')


def sql_path(query_id: str, sql_dir: str | Path | None = None) -> Path:
    """Resolve a chosen file in the shared sql/queries directory."""
    key = query_id.strip().upper()
    if key not in SQL_SPECS:
        raise KeyError('Unknown Matt query id: ' + query_id)
    relative = Path(SQL_SPECS[key]['file'])
    return Path(sql_dir) / relative.name if sql_dir is not None else Path(__file__).resolve().parents[1] / relative


def load_sql(query_id: str, sql_dir: str | Path | None = None) -> str:
    """Return one result SELECT with /* MATT_FILTER */ replaced by AND {f}.

    Format {f} with a caller-generated clause for accident alias a, and pass its
    values separately to the caller's DB cursor. Use f='1=1' for an unfiltered
    read. M05 needs its saved CREATE VIEW run once. M05/M06 setup/demo statements
    precede -- RESULT QUERY and are excluded; this loader never executes DDL.
    """
    sql = sql_path(query_id, sql_dir).read_text(encoding='utf-8')
    _, divider, result = sql.partition('\n-- RESULT QUERY\n')
    if divider:
        sql = result
    if sql.count(FILTER_MARKER) != 1:
        raise ValueError('Expected exactly one Matt filter marker in ' + query_id)
    return sql.replace(FILTER_MARKER, 'AND {f}')
