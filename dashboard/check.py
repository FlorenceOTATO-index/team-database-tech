"""Self-check for the dashboard. Run it after ANY change, from the repo root:

    python dashboard/check.py

It uses the same .env as the app and needs the `fars` database. It exits with
status 1 and prints FAIL lines if anything is wrong. It changes nothing except
creating the views saved queries define (the app does the same on start).
"""

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import app as A  # noqa: E402
from charts import CHART_TYPES, CHARTS, QUERY_TYPES, REQUIRED_TYPES, SOURCES, TALKING_POINTS  # noqa: E402
from figures import BUILDERS  # noqa: E402
from portfolio import MEMBERS, PORTFOLIO  # noqa: E402

problems = []


def fail(msg):
    problems.append(msg)
    print("FAIL", msg)


# ---------------------------------------------------------------- 1. the four registries agree
js = (HERE / "static" / "app.js").read_text()
js_ids = set(re.findall(r"\{ id: '([a-z0-9_]+)'", js)) | {"kpis"}
for name, ids in (("charts.SOURCES", set(SOURCES)), ("figures.BUILDERS", set(BUILDERS) | {"kpis"}),
                  ("app.js CHARTS", js_ids), ("charts.CHART_TYPES", set(CHART_TYPES)),
                  ("charts.TALKING_POINTS", set(TALKING_POINTS))):
    if ids != set(CHARTS):
        fail(f"{name} and charts.CHARTS list different chart ids: "
             f"only in CHARTS {sorted(set(CHARTS) - ids)}, only in {name} {sorted(ids - set(CHARTS))}")
first = re.search(r"overview: \[\s*\{ id: '([a-z0-9_]+)'", js)
if not first or first.group(1) != "map":
    fail("the first Overview chart in app.js must stay 'map' (it is the hero)")

# ---------------------------------------------------------------- 2. SQL rules for each chart
for cid, spec in CHARTS.items():
    sql = spec["sql"]
    if "{f}" not in sql:
        fail(f"chart '{cid}': SQL has no {{f}} filter placeholder")
    if "%" in re.sub(r"%\((m1|m2|state|area)\)s", "", sql):
        fail(f"chart '{cid}': SQL contains a literal % (PyMySQL treats % as a parameter marker)")
    if re.search(r"(?i)\b(insert|update|delete|drop|alter|truncate|create)\b", sql):
        fail(f"chart '{cid}': chart SQL must be read-only")
    for who in re.split(r"\s*&\s*", spec["member"]):
        if who not in MEMBERS:
            fail(f"chart '{cid}': member '{who}' is not one of {MEMBERS}")
for cid, (files, note) in SOURCES.items():
    if not note:
        fail(f"chart '{cid}': SOURCES note is empty")
    for f in files:
        if not (A.SQL_DIR / f).exists():
            fail(f"chart '{cid}': source file sql/{f} does not exist")

# ---------------------------------------------------------------- 2b. query types and talking points
# The rubric grades the variety of the queries we present, so the charts must show
# every required type at least once, and each chart carries its talking points.
for cid, (qtype, techniques) in CHART_TYPES.items():
    if qtype not in QUERY_TYPES:
        fail(f"chart '{cid}': query type '{qtype}' is not one of {list(QUERY_TYPES)}")
    if not techniques:
        fail(f"chart '{cid}': CHART_TYPES has no technique text")
shown = {CHART_TYPES[c][0] for c in CHARTS if c != "kpis" and c in CHART_TYPES}
for t in REQUIRED_TYPES:
    if t not in shown:
        fail(f"no chart shows a '{QUERY_TYPES[t][0]}' query; every required type needs at least one chart")
for cid, points in TALKING_POINTS.items():
    if len(points) < 2 or any(not lead or not text for lead, text in points):
        fail(f"chart '{cid}': needs at least 2 talking points, each a (lead, text) pair")

# ---------------------------------------------------------------- 3. portfolio metadata
for q in PORTFOLIO:
    if q["member"] not in MEMBERS:
        fail(f"portfolio: {q['file']} has member '{q['member']}', not one of {MEMBERS}")
    if q["level"] not in ("basic", "advanced"):
        fail(f"portfolio: {q['file']} level must be 'basic' or 'advanced'")
    for key in ("question", "technique", "insight"):
        if not q.get(key):
            fail(f"portfolio: {q['file']} is missing '{key}'")

# ---------------------------------------------------------------- 4. live checks against MySQL
A.ensure_view()
client = A.app.test_client()
filters = ["", "?state=48&area=1&m1=6&m2=8", "?state=2", "?state=11&m1=3&m2=3"]
for q in filters:
    for cid in CHARTS:
        r = client.get(f"/api/chart/{cid}{q}")
        d = r.get_json()
        if r.status_code != 200:
            fail(f"chart '{cid}' {q or '(no filters)'}: {d.get('error', r.status_code)}")
        elif cid != "kpis" and d["rows"] and not d["figure"]:
            fail(f"chart '{cid}' {q or '(no filters)'}: rows came back but no figure was built")
        elif CHARTS[cid].get("index") and (not d.get("bench") or d["bench"].get("error")):
            fail(f"chart '{cid}' {q or '(no filters)'}: index timing failed: {(d.get('bench') or {}).get('error')}")
        elif CHARTS[cid].get("index") and q == "" and CHARTS[cid]["index"]["name"] not in d["bench"]["runs"][1]["step"]:
            fail(f"chart '{cid}': with no filters MySQL should start from {CHARTS[cid]['index']['name']} "
                 f"(run sql/schema/indexes.sql); it started with {d['bench']['runs'][1]['step']!r}")

listing = client.get("/api/queries").get_json()["queries"]
for q in listing:
    if q["member"] not in MEMBERS:
        fail(f"saved query {q['file']}: credited to '{q['member']}'. Add it to portfolio.py "
             f"or give the file an '-- Author:' line")
    r = client.get(f"/api/queries/{q['file']}").get_json()
    if r.get("error"):
        fail(f"saved query {q['file']}: {r['error']}")
    elif not r["results"]:
        fail(f"saved query {q['file']}: returned no result set")

for page in ("/", "/vendor/plotly.min.js", "/api/meta", "/api/schema", "/eer.png"):
    if client.get(page).status_code != 200:
        fail(f"{page} did not return 200")

# ---------------------------------------------------------------- 5. rubric minimums (report)
print("\nCharts per member (team rule: exactly 2 each, one author per chart; rubric: 8+ in total):")
for cid, s in CHARTS.items():
    if cid != "kpis" and "&" in s["member"]:
        fail(f"chart '{cid}' is credited to '{s['member']}': each chart has exactly one member")
for m in MEMBERS:
    n = sum(1 for cid, s in CHARTS.items() if cid != "kpis" and m in re.split(r"\s*&\s*", s["member"]))
    print(f"  {m:9} {n}")
    if n != 2:
        fail(f"{m} has {n} charts; the team agreed on exactly 2 per member")
if len(CHARTS) - 1 < 8:
    fail(f"only {len(CHARTS) - 1} charts; the rubric needs at least 8")
print("Query types on the charts (rubric: show a variety; all six required):")
for t in REQUIRED_TYPES:
    cids = [c for c in CHARTS if c != "kpis" and CHART_TYPES[c][0] == t]
    print(f"  {QUERY_TYPES[t][0]:16} {', '.join(cids) or '-- missing --'}")
print("Saved queries per member (rubric: 7 = at least 2 basic + 5 advanced):")
for m in MEMBERS:
    mine = [q for q in listing if q["member"] == m]
    b = sum(q["level"] == "basic" for q in mine)
    a = sum(q["level"] == "advanced" for q in mine)
    flag = "" if b >= 2 and a >= 5 else "   <- short of the rubric (tell the team; not a code error)"
    print(f"  {m:9} {len(mine):2} ({b} basic, {a} advanced){flag}")

print()
if problems:
    print(f"{len(problems)} problem(s) found.")
    sys.exit(1)
print(f"All checks passed: {len(CHARTS)} chart queries x {len(filters)} filter sets, "
      f"{len(listing)} saved queries, all pages.")
