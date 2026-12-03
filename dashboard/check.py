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
from query_figures import BUILDERS as PAGE_BUILDERS  # noqa: E402
from query_pages import MEMBERS, PAGES  # noqa: E402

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
shown |= {t for p in PAGES for t in p["coverage"]}
for t in REQUIRED_TYPES:
    if t not in shown:
        fail(f"no Overview chart or query tab shows a '{QUERY_TYPES[t][0]}' query; every required type needs one")
for cid, points in TALKING_POINTS.items():
    if len(points) < 2 or any(not lead or not text for lead, text in points):
        fail(f"chart '{cid}': needs at least 2 talking points, each a (lead, text) pair")

# ---------------------------------------------------------------- 3. query tabs
for p in PAGES:
    if p["member"] not in MEMBERS:
        fail(f"tab '{p['id']}': member '{p['member']}' is not one of {MEMBERS}")
    for t in p["coverage"]:
        if t not in QUERY_TYPES:
            fail(f"tab '{p['id']}': coverage '{t}' is not one of {list(QUERY_TYPES)}")
    if len(p["visuals"]) != 2:
        fail(f"tab '{p['id']}': needs exactly 2 visualizations, has {len(p['visuals'])}")
    for v in p["visuals"]:
        if v["id"] not in PAGE_BUILDERS:
            fail(f"tab '{p['id']}': visual '{v['id']}' has no builder in query_figures.BUILDERS")
    for f, _ in p["show"] + [p["run"]]:
        if not (A.SQL_DIR / f).exists():
            fail(f"tab '{p['id']}': saved file sql/{f} does not exist")
if sorted(p["member"] for p in PAGES) != sorted(MEMBERS):
    fail(f"each member presents exactly one query: tabs are credited to {[p['member'] for p in PAGES]}")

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

for p in PAGES:
    r = client.get(f"/api/page/{p['id']}")
    d = r.get_json()
    if r.status_code != 200:
        fail(f"tab '{p['id']}': {d.get('error', r.status_code)}")
        continue
    if not any(t["rows"] for t in d["tables"]):
        fail(f"tab '{p['id']}': the query returned no rows")
    if not d["headline"] or not d["why"]:
        fail(f"tab '{p['id']}': insight is empty")
    if len(d["visuals"]) != 2 or not all(v["figure"]["data"] for v in d["visuals"]):
        fail(f"tab '{p['id']}': both visualizations need a figure with data")

for page in ("/", "/vendor/plotly.min.js", "/api/meta", "/api/schema", "/eer.png"):
    if client.get(page).status_code != 200:
        fail(f"{page} did not return 200")

# ---------------------------------------------------------------- 5. rubric minimums (report)
print("\nQuery tabs (team rule: one presented query per member, 2 visualizations each; rubric: 8+ in total):")
for p in PAGES:
    print(f"  {p['code']:4} {p['member']:9} {', '.join(QUERY_TYPES[t][0] for t in p['coverage']):28} "
          f"{len(p['visuals'])} charts")
n_vis = sum(len(p["visuals"]) for p in PAGES)
if n_vis < 8:
    fail(f"only {n_vis} visualizations on the query tabs; the rubric needs at least 8")
print("Query types shown (rubric: show a variety; all six required):")
for t in REQUIRED_TYPES:
    where = [f"{p['code']} tab" for p in PAGES if t in p["coverage"]]
    where += [c for c in CHARTS if c != "kpis" and CHART_TYPES[c][0] == t]
    print(f"  {QUERY_TYPES[t][0]:16} {', '.join(where) or '-- missing --'}")

print()
if problems:
    print(f"{len(problems)} problem(s) found.")
    sys.exit(1)
print(f"All checks passed: {len(CHARTS)} Overview queries x {len(filters)} filter sets, "
      f"{len(PAGES)} query tabs with {n_vis} charts, all pages.")
