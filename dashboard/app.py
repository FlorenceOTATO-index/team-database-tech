"""FARS 2024 dashboard: a Flask app that runs the team's SQL live against MySQL.

Run from the repository root:
    .venv/bin/python dashboard/app.py          # then open http://127.0.0.1:8050

Connection settings come from the repo's .env file (see .env.example).
Every chart calls /api/chart/<id>, which runs that chart's SQL (charts.py)
with the current filters passed as query parameters and returns the rows,
the exact SQL that ran, and how long it took.
"""

import datetime
import decimal
import json
import os
import re
import textwrap
import time
from pathlib import Path

import pymysql
from dotenv import load_dotenv
from flask import Flask, abort, jsonify, render_template, request, send_file

import plotly
from charts import CHART_TYPES, CHARTS, QUERY_TYPES, SOURCES, TALKING_POINTS
from figures import build as build_figure
from portfolio import AUTHOR_ALIASES, MEMBERS, PORTFOLIO

ROOT = Path(__file__).resolve().parent.parent
SQL_DIR = ROOT / "sql"
QUERY_DIR = SQL_DIR / "queries"
# Saved queries a member keeps in their own folder (contributions/<name>/sql/), if any.
# They are listed, run and shown exactly like the files in sql/queries/.
CONTRIB_DIRS = sorted((ROOT / "contributions").glob("*/sql"))
AUTHORS = {q["file"]: q["member"] for q in PORTFOLIO}
AUTHORS.update({"views.sql": "Ryan", "indexes.sql": "Ryan"})
VIEWS_SQL = ROOT / "sql" / "schema" / "views.sql"
INDEXES_SQL = ROOT / "sql" / "schema" / "indexes.sql"
MANIFEST = ROOT / "data" / "processed" / "manifest.json"
EER_IMAGE = ROOT / "notebooks" / "saida" / "Final_EER.png"

load_dotenv(ROOT / ".env")
app = Flask(__name__)


@app.context_processor
def asset_version():
    """?v=<last change> on app.js / app.css so browsers never run a stale copy after an update."""
    static = Path(app.static_folder)
    return {"v": int(max((static / f).stat().st_mtime for f in ("app.js", "app.css")))}


# ---------------------------------------------------------------- database
def connect():
    return pymysql.connect(
        host=os.getenv("MYSQL_HOST", "localhost"),
        port=int(os.getenv("MYSQL_PORT", "3306")),
        user=os.getenv("MYSQL_USER", "root"),
        password=os.getenv("MYSQL_PASSWORD", ""),
        database=os.getenv("MYSQL_DB", "fars"),
        charset="utf8mb4",
        autocommit=True,
    )


def to_json(value):
    if isinstance(value, decimal.Decimal):
        return int(value) if value == value.to_integral_value() else float(value)
    if isinstance(value, (datetime.date, datetime.datetime)):
        return value.isoformat()
    if isinstance(value, bytes):
        return value.decode("utf-8", "replace")
    return value


def run(sql, params=None, cursor=None):
    """Run one statement; return (columns, rows, milliseconds)."""
    def _go(cur):
        start = time.perf_counter()
        cur.execute(sql, params)
        cols = [d[0] for d in cur.description] if cur.description else []
        rows = [[to_json(v) for v in row] for row in cur.fetchall()] if cur.description else []
        return cols, rows, round((time.perf_counter() - start) * 1000, 1)

    if cursor is not None:
        return _go(cursor)
    with connect() as conn, conn.cursor() as cur:
        return _go(cur)


def split_statements(text):
    """Split a .sql file into statements (full-line comments removed, USE skipped)."""
    lines = [ln for ln in text.splitlines() if not ln.strip().startswith(("--", "#"))]
    out = []
    # a statement ends at ";" followed by end of line, optionally with a trailing "-- comment"
    for stmt in re.split(r";[ \t]*(?:(?:--|#)[^\n]*)?(?:\n|$)", "\n".join(lines)):
        stmt = stmt.strip()
        if stmt and not re.match(r"(?i)^use\s+\w+$", stmt):
            out.append(stmt)
    return out


def ensure_view():
    """Create the views the dashboard and saved queries read from.

    v_crash_facts comes from sql/schema/views.sql (only if missing). Any
    CREATE OR REPLACE VIEW inside a saved query (e.g. saida_q07's
    v_occupant_safety, which saida_q08 reads) is run too, so each saved
    query works on its own on the Portfolio page."""
    with connect() as conn, conn.cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM information_schema.views "
                    "WHERE table_schema = DATABASE() AND table_name = 'v_crash_facts'")
        if cur.fetchone()[0] == 0:
            for stmt in split_statements(VIEWS_SQL.read_text()):
                cur.execute(stmt)
        # the indexes from indexes.sql (q21 and the state filter rely on them)
        for stmt in split_statements(INDEXES_SQL.read_text()) if INDEXES_SQL.exists() else []:
            m = re.match(r"(?is)^create\s+index\s+(\w+)\s+on\s+(\w+)", stmt)
            if m:
                cur.execute("SELECT COUNT(*) FROM information_schema.statistics WHERE table_schema = DATABASE() "
                            "AND table_name = %s AND index_name = %s", (m.group(2), m.group(1)))
                if cur.fetchone()[0] == 0:
                    print(f"creating missing index {m.group(1)} (sql/schema/indexes.sql)")
                    cur.execute(stmt)
        for path in sorted(QUERY_DIR.glob("*.sql")):
            for stmt in split_statements(path.read_text()):
                if re.match(r"(?is)^create\s+or\s+replace\s+view\b", stmt):
                    try:
                        cur.execute(stmt)
                    except pymysql.MySQLError as exc:
                        print(f"warning: view in {path.name} not created: {exc}")


def header_info(text, filename):
    """Author / level / question from a query file's header comment (fallback for files
    not listed in portfolio.py)."""
    author = re.search(r"(?im)^\s*(?:--|#)\s*Author:\s*(.+?)\s*$", text)
    member = AUTHOR_ALIASES.get(author.group(1).lower(), author.group(1)) if author else None
    if not member:
        prefix = filename.split("_")[0].lower()
        member = AUTHOR_ALIASES.get(prefix, "Unassigned")
    q = re.search(r"(?is)(?:--|#)\s*Q\d+\s*\(([^)]*)\)\s*:\s*(.+?)(?:\n\s*(?:--|#)\s*(?:Author|Technique)\b|\n\s*(?:--|#)\s*$)", text)
    level = ("advanced" if q and "adv" in q.group(1).lower() else "basic") if q else ""
    question = re.sub(r"\s*\n\s*(?:--|#)\s*", " ", q.group(2)).strip() if q else filename
    return member, level, question


# ---------------------------------------------------------------- index timing
# One table access in an EXPLAIN ANALYZE plan, e.g.
#   -> Covering index lookup on p using idx_person_type_severity (PER_TYP = 5, INJ_SEV = 4)
#      (cost=741 rows=7080) (actual time=0.0856..1.11 rows=7080 loops=1)
PLAN_STEP = re.compile(
    r"-> ((?:Covering index lookup|Index lookup|Covering index range scan|Index range scan|Covering index scan|"
    r"Index scan|Table scan) on (?!<)\w+[^\n]*?)\(actual time=[\d.e+-]+\.\.[\d.e+-]+ rows=([\d.e+]+)")


def index_race(spec, sql, params):
    """Run a chart's query under EXPLAIN ANALYZE twice: once with its index hidden
    (IGNORE INDEX) and once as is. Returns the total time and the first table the
    plan reads (the "driving" table) for each run."""
    idx = spec["index"]
    aliases = dict((a, t) for t, a in re.findall(r"(?i)(?:from|join)\s+(\w+)\s+(?:as\s+)?(\w+)", sql))
    runs = []
    for label, q in (("Without the index", sql.replace(idx["hide"], f"{idx['hide']} IGNORE INDEX ({idx['name']})", 1)),
                     ("With the index", sql)):
        plan = run("EXPLAIN ANALYZE " + q, params)[1][0][0]
        total = float(re.search(r"actual time=[\d.e+-]+\.\.([\d.e+-]+)", plan).group(1))
        step = PLAN_STEP.search(plan)
        text = re.split(r"\s+(?:over )?\(|, with ", step.group(1))[0] if step else ""   # drop the conditions and cost
        text = re.sub(r" on (\w+)", lambda m: " on " + aliases.get(m.group(1), m.group(1)), text)
        runs.append({"label": label, "ms": round(total, 1), "step": text.strip(),
                     "rows": int(float(step.group(2))) if step else None, "uses_index": idx["name"] in plan})
    return {"index": idx["name"], "table": idx["table"], "runs": runs}


# ---------------------------------------------------------------- query types
TYPE_PATTERNS = [
    ("index", r"(?i)\bindex|explain"),
    ("view", r"\bVIEW\b|(?i:\bviews?\b)|\bv_\w+"),
    ("window", r"(?i)\bover\b|window|rank|\blag\b|\blead\b|row_number|ntile"),
    ("cte", r"\bCTEs?\b"),
    ("subquery", r"(?i)subquer|exists|derived table"),
    ("other", r"(?i)rollup|intersect|except|union"),
]


def query_types(technique, level):
    """The query types a saved query shows, from its technique line (Portfolio tags)."""
    found = [k for k, pat in TYPE_PATTERNS if re.search(pat, technique or "")]
    return found or ["basic"]


# ---------------------------------------------------------------- filters
def filter_clause(include_state=True, alias="a"):
    args = request.args
    m1 = min(max(args.get("m1", 1, type=int), 1), 12)
    m2 = min(max(args.get("m2", 12, type=int), 1), 12)
    m1, m2 = min(m1, m2), max(m1, m2)
    parts = [f"{alias}.MONTH BETWEEN %(m1)s AND %(m2)s"]
    params = {"m1": m1, "m2": m2}
    state = args.get("state", type=int)
    if include_state and state:
        parts.append(f"{alias}.STATE = %(state)s")
        params["state"] = state
    area = args.get("area", type=int)
    if area in (1, 2):
        parts.append(f"{alias}.RUR_URB = %(area)s")
        params["area"] = area
    return " AND ".join(parts), params


def readable_sql(sql, params):
    """The SQL as it ran, with parameter values shown inline (for display only)."""
    def sub(m):
        v = params[m.group(1)]
        return str(v) if isinstance(v, (int, float)) else "'" + str(v).replace("'", "''") + "'"
    return re.sub(r"%\((\w+)\)s", sub, textwrap.dedent(sql).strip())


# ---------------------------------------------------------------- pages
@app.route("/")
def index():
    resp = app.make_response(render_template("index.html"))
    resp.headers["Cache-Control"] = "no-cache"      # always check for a newer page (and its ?v= assets)
    return resp


@app.route("/eer.png")
def eer():
    if not EER_IMAGE.exists():
        abort(404)
    return send_file(EER_IMAGE)


# ---------------------------------------------------------------- api
@app.route("/api/meta")
def meta():
    cols, rows, ms = run("""
        SELECT a.STATE, st.label, COUNT(*) AS crashes
        FROM accident a
        JOIN code_labels st ON st.`column` = 'STATE' AND st.code = CAST(a.STATE AS CHAR)
        GROUP BY a.STATE, st.label
        ORDER BY st.label""")
    with connect() as conn:
        version = conn.get_server_info()
    return jsonify(states=[{"code": r[0], "name": r[1], "crashes": r[2]} for r in rows],
                   database=os.getenv("MYSQL_DB", "fars"), version=version,
                   query_types={k: {"label": v[0], "means": v[1]} for k, v in QUERY_TYPES.items()},
                   chart_types={cid: t[0] for cid, t in CHART_TYPES.items()})


@app.route("/api/chart/<cid>")
def chart(cid):
    spec = CHARTS.get(cid)
    if spec is None:
        abort(404)
    clause, params = filter_clause(include_state=spec.get("state_filter", True))
    sql = spec["sql"].format(f=clause)
    try:
        cols, rows, ms = run(sql, params)
    except pymysql.MySQLError as exc:
        return jsonify(error=str(exc), sql=readable_sql(sql, params)), 500
    files, note = SOURCES[cid]
    sources = [{"path": p, "name": Path(p).name, "author": AUTHORS.get(Path(p).name, "")} for p in files]
    ctx = {"state": request.args.get("state", type=int), "area": params.get("area"), "m1": params["m1"], "m2": params["m2"],
           "highlight": request.args.get("hl", "drinking")}
    fig = build_figure(cid, cols, rows, ctx)
    qtype, techniques = CHART_TYPES[cid]
    bench = None
    if spec.get("index"):
        try:
            bench = index_race(spec, sql, params)
        except pymysql.MySQLError as exc:
            bench = {"error": str(exc)}
    return jsonify(id=cid, file=spec["file"], member=spec["member"], sources=sources, note=note,
                   type=qtype, type_label=QUERY_TYPES[qtype][0], techniques=techniques,
                   talk=TALKING_POINTS.get(cid, []), bench=bench,
                   columns=cols, rows=rows, ms=ms, sql=readable_sql(sql, params),
                   figure=json.loads(fig.to_json()) if fig is not None else None)


@app.route("/vendor/plotly.min.js")
def plotly_js():
    """plotly.js from the installed Python package, so charts work without internet."""
    return send_file(Path(plotly.__file__).parent / "package_data" / "plotly.min.js",
                     mimetype="application/javascript", max_age=86400)


def saved_queries():
    """{file name: path} for every saved query: sql/queries/ first, then members' own folders."""
    files = {}
    for folder in [QUERY_DIR, *CONTRIB_DIRS]:
        for p in sorted(folder.glob("*.sql")):
            files.setdefault(p.name, p)
    return files


@app.route("/api/source")
def source():
    """The saved .sql file behind a chart, exactly as it is in the repo."""
    path = (SQL_DIR / request.args.get("path", "")).resolve()
    allowed = (QUERY_DIR, SQL_DIR / "schema", *CONTRIB_DIRS)
    if path.suffix != ".sql" or path.parent not in allowed or not path.exists():
        abort(404)
    return jsonify(path=str(path.relative_to(ROOT)), author=AUTHORS.get(path.name, ""), text=path.read_text())


@app.route("/api/queries")
def queries():
    on_disk = saved_queries()
    items = [dict(q, exists=q["file"] in on_disk) for q in PORTFOLIO]
    known = {q["file"] for q in PORTFOLIO}
    items = [q for q in items if q["exists"]]           # only queries actually in the repo
    for f in sorted(set(on_disk) - known):              # saved queries not described in portfolio.py yet
        member, level, question = header_info(on_disk[f].read_text(), f)
        items.append({"file": f, "member": member, "level": level, "question": question,
                      "technique": "", "insight": "", "exists": True})
    for q in items:
        q["path"] = str(on_disk[q["file"]].relative_to(ROOT))
        if not q["technique"]:
            t = re.search(r"(?ims)^\s*--\s*Technique:\s*(.+?)(?:\n\s*--\s*\n|\n\s*--\s*[A-Z][a-z]+:|\n[^-])",
                          on_disk[q["file"]].read_text())
            q["technique"] = re.sub(r"\s*\n\s*--\s*", " ", t.group(1)).strip() if t else ""
        q["types"] = query_types(q["technique"], q["level"])
    return jsonify(members=MEMBERS, queries=items,
                   query_types={k: v[0] for k, v in QUERY_TYPES.items()})


@app.route("/api/queries/<name>")
def query_run(name):
    path = saved_queries().get(name)
    if path is None:
        abort(404)
    text = path.read_text()
    results = []
    try:
        with connect() as conn, conn.cursor() as cur:
            for stmt in split_statements(text):
                try:
                    cols, rows, ms = run(stmt, cursor=cur)
                except pymysql.MySQLError as exc:
                    # re-running a file that creates an index: the index is already there, keep going
                    if exc.args and exc.args[0] == 1061 and re.match(r"(?i)^create\s+index", stmt):
                        continue
                    raise
                if cols:
                    results.append({"columns": cols, "rows": rows[:200],
                                    "total_rows": len(rows), "ms": ms})
    except pymysql.MySQLError as exc:
        return jsonify(file=name, source=text, results=results, error=str(exc))
    return jsonify(file=name, source=text, results=results)


_schema_cache = {}


@app.route("/api/schema")
def schema():
    if not _schema_cache:
        with connect() as conn, conn.cursor() as cur:
            _, tables, _ = run("""
                SELECT table_name FROM information_schema.tables
                WHERE table_schema = DATABASE() AND table_type = 'BASE TABLE'
                ORDER BY table_name""", cursor=cur)
            _, pks, _ = run("""
                SELECT table_name, GROUP_CONCAT(column_name ORDER BY ordinal_position)
                FROM information_schema.key_column_usage
                WHERE table_schema = DATABASE() AND constraint_name = 'PRIMARY'
                GROUP BY table_name""", cursor=cur)
            _, fks, _ = run("""
                SELECT table_name, constraint_name,
                       GROUP_CONCAT(column_name ORDER BY ordinal_position),
                       MAX(referenced_table_name),
                       GROUP_CONCAT(referenced_column_name ORDER BY ordinal_position)
                FROM information_schema.key_column_usage
                WHERE table_schema = DATABASE() AND referenced_table_name IS NOT NULL
                GROUP BY table_name, constraint_name""", cursor=cur)
            _, cols, _ = run("""
                SELECT table_name, COUNT(*) FROM information_schema.columns
                WHERE table_schema = DATABASE() GROUP BY table_name""", cursor=cur)
            pk_map = {t: c for t, c in pks}
            col_map = {t: n for t, n in cols}
            fk_map = {}
            for t, _name, c, rt, rc in fks:
                fk_map.setdefault(t, []).append(f"({c}) → {rt}({rc})")
            out = []
            for (t,) in tables:
                cur.execute(f"SELECT COUNT(*) FROM `{t}`")
                out.append({"table": t, "rows": cur.fetchone()[0], "columns": col_map.get(t, 0),
                            "pk": pk_map.get(t, ""), "fks": fk_map.get(t, [])})
            _schema_cache["tables"] = out
            _schema_cache["fk_count"] = len(fks)
    tables = _schema_cache["tables"]
    raw = None
    if MANIFEST.exists():   # written by src/etl/clean_raw.py: one entry per raw FARS CSV
        files = json.loads(MANIFEST.read_text()).get("files", [])
        raw = {"files": len(files), "rows": sum(f["rows"] for f in files),
               "columns": sum(f["raw_columns"] for f in files)}
    return jsonify(tables=tables, table_count=len(tables), raw=raw,
                   pk_count=sum(1 for t in tables if t["pk"]),
                   fk_count=_schema_cache["fk_count"],
                   total_rows=sum(t["rows"] for t in tables))


if __name__ == "__main__":
    # 8050, not Flask's usual 5000: on macOS, AirPlay Receiver already listens on port 5000.
    port = int(os.getenv("DASHBOARD_PORT", "8050"))
    ensure_view()
    print(f"\n  FARS dashboard: http://127.0.0.1:{port}   (Ctrl+C to stop)\n")
    app.run(host="127.0.0.1", port=port, debug=False)
