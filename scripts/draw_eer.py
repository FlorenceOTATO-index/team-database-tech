"""Draw the FARS 2024 EER diagrams as SVG + PNG.

Two diagrams, one script:

  python scripts/draw_eer.py          the 31-relation analysis core, the final
                                      schema in docs/schema/core-schema.md
                                      -> docs/erd/fars_core31_eer.{svg,png}
  python scripts/draw_eer.py --full   all 53 relations, as drawn for the
                                      midterm -> docs/erd/fars_eer_full.{svg,png}

Chen notation, same palette as notebooks/saida/fars_core_eer_v2.svg.
Column counts are parsed from sql/schema/01_create_tables.sql; row counts and
participation constraints were measured on the loaded `fars` database.
Needs rsvg-convert on PATH for the PNG.
"""

import argparse
import math
import re
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DDL = ROOT / "sql" / "schema" / "01_create_tables.sql"
ERD = ROOT / "docs" / "erd"

NAVY, RED, GREY = "#1F3864", "#C00000", "#555555"
ENT_FILL, LOOKUP_FILL, ATTR_FILL, REL_FILL = "#B4C7E7", "#E4E9F2", "#F8CBAD", "#C5E0B4"
FONT = "Helvetica, Arial, sans-serif"
MONO = "Menlo, Consolas, monospace"

# SELECT COUNT(*) per table on the loaded fars database, 2026-10-08
ROWS = {
    "acc_aux": 36297, "accident": 36297, "age_band_map": 13, "bike_crash_group": 66,
    "calendar": 366, "cevent": 99225, "city": 5507, "code_labels": 8892, "county": 2827,
    "crash_pbszone": 8419, "crash_unit": 57537, "crashrf": 36587, "damage": 240091,
    "death_time": 1457, "distract": 56026, "drimpair": 56181, "driverrf": 62603,
    "drugs": 128399, "factor": 56076, "junc_intsec": 4, "maneuver": 56018, "miacc": 36297,
    "midrvacc": 36229, "miper": 64616, "nmcrash": 13054, "nmdistract": 9020,
    "nmimpair": 9037, "nmprior": 9344, "parkwork": 1526, "parkwork_hazmat": 1070,
    "pbtype": 8940, "ped_crash_group": 51, "per_aux": 88326, "person": 88326,
    "personrf": 88343, "pvehiclesf": 1526, "pvin_detail": 1465, "race": 88517,
    "roadfc_inter": 7, "safetyeq": 9020, "state_region": 51, "veh_aux": 56011,
    "vehicle": 56011, "vehiclesf": 56013, "vevent": 120270, "vin_detail": 49396,
    "violatn": 59670, "vision": 56049, "vpic_labels": 3170, "vpicdecode": 55087,
    "vpictrailerdecode": 1639, "vsoe": 120270, "weather": 36692,
}

# docs/schema/core-schema.md, section C: the 22 relations outside the analysis
# core, by the rule that cut them. They stay loaded in fars.
CUT_RULES = [
    ("1 · VIN decode describes the model (5)", ["vpicdecode", "vpictrailerdecode", "vin_detail",
                                                "pvin_detail", "vpic_labels"]),
    ("2 · Lookups for a code already present (8)", ["state_region", "county", "city", "roadfc_inter",
                                                    "junc_intsec", "age_band_map", "ped_crash_group",
                                                    "bike_crash_group"]),
    ("3 · Non-motorist detail, ~94% die (4)", ["nmcrash", "nmimpair", "nmprior", "nmdistract"]),
    ("4 · Redundant with vevent + cevent (1)", ["vsoe"]),
    ("5 · Too few rows for the model (3)", ["parkwork_hazmat", "crash_pbszone", "pvehiclesf"]),
    ("6 · Leakage: a row exists only if died (1)", ["death_time"]),
]
CUT = {t for _, ts in CUT_RULES for t in ts}
CORE = set(ROWS) - CUT


def column_counts():
    counts, table = {}, None
    for line in DDL.read_text().splitlines():
        m = re.match(r"CREATE TABLE `(\w+)`", line)
        if m:
            table, counts[m.group(1)] = m.group(1), 0
        elif table and re.match(r"\s+`\w+`\s+[A-Z]", line):
            counts[table] += 1
        elif line.startswith(")"):
            table = None
    return counts


COLS = column_counts()
assert len(COLS) == 53 and set(COLS) == set(ROWS), "DDL and row counts disagree"
assert len(CUT) == 22 and len(CORE) == 31, "core-schema.md says 31 kept, 22 cut"

back, front = [], []  # lines go under shapes
pos = {}  # name -> (x, y, half_w, half_h)


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def text(x, y, s, size=20, weight="400", fill=NAVY, anchor="middle", family=FONT, halo=False):
    # halo: white outline so labels stay legible where lines pass behind them
    if halo:
        tw = len(s) * size * (0.61 if "Menlo" in family else 0.62) + 8
        left = {"middle": x - tw / 2, "start": x - 4, "end": x - tw + 4}[anchor]
        front.append(f"<rect x='{left:.1f}' y='{y - size*0.7:.1f}' width='{tw:.1f}' height='{size*1.4:.1f}' fill='#FFFFFF'/>")
    front.append(
        f"<text x='{x}' y='{y}' font-family='{family}' font-size='{size}' font-weight='{weight}' "
        f"fill='{fill}' text-anchor='{anchor}' dominant-baseline='central'>{esc(s)}</text>")


def line(x1, y1, x2, y2, double=False, dashed=False, width=2.5):
    dash = " stroke-dasharray='12 8'" if dashed else ""
    if not double:
        back.append(f"<line x1='{x1}' y1='{y1}' x2='{x2}' y2='{y2}' stroke='{NAVY}' stroke-width='{width}'{dash}/>")
        return
    d = math.hypot(x2 - x1, y2 - y1) or 1
    ox, oy = -(y2 - y1) / d * 4, (x2 - x1) / d * 4
    for s in (1, -1):
        back.append(f"<line x1='{x1 + s*ox:.1f}' y1='{y1 + s*oy:.1f}' x2='{x2 + s*ox:.1f}' "
                    f"y2='{y2 + s*oy:.1f}' stroke='{NAVY}' stroke-width='2'{dash}/>")


def entity(name, x, y, table=None, weak=False, lookup=False, caption=True):
    hw, hh = max(95, len(name) * 7.6 + 30), 32
    fill = LOOKUP_FILL if lookup else ENT_FILL
    front.append(f"<rect x='{x-hw}' y='{y-hh}' width='{2*hw}' height='{2*hh}' fill='{fill}' stroke='{NAVY}' stroke-width='2.5'/>")
    if weak:
        front.append(f"<rect x='{x-hw+6}' y='{y-hh+6}' width='{2*hw-12}' height='{2*hh-12}' fill='none' stroke='{NAVY}' stroke-width='2'/>")
    text(x, y, name, size=21 if not lookup else 19, weight="700")
    if table and caption:
        text(x, y + hh + 17, f"{table} · {COLS[table]} cols · {ROWS[table]:,} rows", size=14,
             fill=GREY, family=MONO, halo=True)
    pos[name] = (x, y, hw, hh)


def attr(label, x, y, owner, kind="plain", owner_xy=None):
    """kind: plain | key | partial | multi"""
    hw, hh = max(62, len(label) * 7.2 + 26), 27
    ox, oy = owner_xy or pos[owner][:2]
    line(ox, oy, x, y)
    front.append(f"<ellipse cx='{x}' cy='{y}' rx='{hw}' ry='{hh}' fill='{ATTR_FILL}' stroke='{NAVY}' stroke-width='2'/>")
    if kind == "multi":
        front.append(f"<ellipse cx='{x}' cy='{y}' rx='{hw-6}' ry='{hh-6}' fill='none' stroke='{NAVY}' stroke-width='1.8'/>")
    text(x, y, label, size=16)
    if kind in ("key", "partial"):
        uw = len(label) * 4.9
        dash = " stroke-dasharray='5 4'" if kind == "partial" else ""
        front.append(f"<line x1='{x-uw}' y1='{y+11}' x2='{x+uw}' y2='{y+11}' stroke='{NAVY}' stroke-width='1.6'{dash}/>")
    pos[label] = (x, y, hw, hh)


def rel(name, x, y, ident=False):
    hw, hh = max(78, len(name) * 6.6 + 26), 40
    pts = f"{x},{y-hh} {x+hw},{y} {x},{y+hh} {x-hw},{y}"
    front.append(f"<polygon points='{pts}' fill='{REL_FILL}' stroke='{NAVY}' stroke-width='2.5'/>")
    if ident:
        k = 0.78
        pts2 = f"{x},{y-hh*k} {x+hw*k},{y} {x},{y+hh*k} {x-hw*k},{y}"
        front.append(f"<polygon points='{pts2}' fill='none' stroke='{NAVY}' stroke-width='1.8'/>")
    text(x, y, name, size=14, weight="700")
    pos[name] = (x, y, hw, hh)


def card(rname, ename, label, at=0.45, side=1):
    """Cardinality label on the rel->entity segment, `at` of the way from the diamond."""
    rx, ry = pos[rname][:2]
    ex, ey = pos[ename][:2]
    d = math.hypot(ex - rx, ey - ry) or 1
    px, py = -(ey - ry) / d * 16 * side, (ex - rx) / d * 16 * side
    text(rx + (ex - rx) * at + px, ry + (ey - ry) * at + py, label, size=19, weight="700", halo=True)


def connect(e1, r, e2, c1, c2, total1=False, total2=False, dashed=False, at1=0.45, at2=0.45):
    for e, c, t, at in ((e1, c1, total1, at1), (e2, c2, total2, at2)):
        line(*pos[r][:2], *pos[e][:2], double=t, dashed=dashed)
        if c:
            card(r, e, c, at=at)


def spec(sup, x, y, subs, labels, disc):
    """Disjoint, total specialization: double line sup->circle, IS-A arcs to subtypes."""
    sx, sy = pos[sup][:2]
    line(sx, sy, x, y, double=True)
    front.append(f"<circle cx='{x}' cy='{y}' r='28' fill='#FFFFFF' stroke='{NAVY}' stroke-width='2.5'/>")
    text(x, y, "d", size=24, weight="700")
    text(x + 40, y - 38, f"on {disc}", size=15, fill=RED, anchor="start")
    for sub, lab in zip(subs, labels):
        bx, by = pos[sub][:2]
        line(x, y, bx, by)
        mx, my = x + (bx - x) * 0.45, y + (by - y) * 0.45
        ang = math.degrees(math.atan2(by - y, bx - x))
        front.append(f"<path d='M -9 -13 A 13 13 0 0 0 -9 13' transform='translate({mx:.1f},{my:.1f}) rotate({ang:.1f})' "
                     f"fill='none' stroke='{NAVY}' stroke-width='2.5'/>")
        lx, ly = x + (bx - x) * 0.7, y + (by - y) * 0.7
        text(lx + (26 if bx >= x else -26), ly - 6, lab, size=15, fill=RED, halo=True,
             anchor="start" if bx >= x else "end")


def captioned(name, x, y, table, weak=True):
    """Entity whose caption is split over two lines (for tight rows)."""
    entity(name, x, y, table, weak=weak, caption=False)
    text(x, y + 49, f"{table} · {COLS[table]} cols", size=14, fill=GREY, family=MONO, halo=True)
    text(x, y + 67, f"{ROWS[table]:,} rows", size=14, fill=GREY, family=MONO, halo=True)


def legend(LX, LY):
    text(LX, LY, "Legend", size=26, weight="700", anchor="start")
    items = [
        ("rect", "Entity (strong)"), ("weak", "Weak entity — identified through its owner"),
        ("lookup", "Lookup / reference entity"), ("diamond", "Relationship"),
        ("ddiamond", "Identifying relationship"), ("oval", "Attribute"), ("key", "Key attribute"),
        ("partial", "Partial key (dashed underline)"), ("multi", "Multivalued attribute (own table)"),
        ("double", "Total participation"), ("single", "Partial participation"),
        ("dashed", "Logical link, not enforced by an FK"), ("circle", "Disjoint specialization, ⊂ = IS-A"),
    ]
    for i, (kind, label) in enumerate(items):
        y = LY + 50 + i * 54
        cx = LX + 60
        if kind in ("rect", "weak", "lookup"):
            f = LOOKUP_FILL if kind == "lookup" else ENT_FILL
            front.append(f"<rect x='{cx-50}' y='{y-18}' width='100' height='36' fill='{f}' stroke='{NAVY}' stroke-width='2.2'/>")
            if kind == "weak":
                front.append(f"<rect x='{cx-45}' y='{y-13}' width='90' height='26' fill='none' stroke='{NAVY}' stroke-width='1.8'/>")
        elif kind in ("diamond", "ddiamond"):
            front.append(f"<polygon points='{cx},{y-22} {cx+50},{y} {cx},{y+22} {cx-50},{y}' fill='{REL_FILL}' stroke='{NAVY}' stroke-width='2.2'/>")
            if kind == "ddiamond":
                front.append(f"<polygon points='{cx},{y-15} {cx+37},{y} {cx},{y+15} {cx-37},{y}' fill='none' stroke='{NAVY}' stroke-width='1.6'/>")
        elif kind in ("oval", "key", "partial", "multi"):
            front.append(f"<ellipse cx='{cx}' cy='{y}' rx='50' ry='20' fill='{ATTR_FILL}' stroke='{NAVY}' stroke-width='2'/>")
            if kind == "multi":
                front.append(f"<ellipse cx='{cx}' cy='{y}' rx='44' ry='14' fill='none' stroke='{NAVY}' stroke-width='1.6'/>")
            if kind in ("key", "partial"):
                dash = " stroke-dasharray='5 4'" if kind == "partial" else ""
                text(cx, y - 2, "attr", size=15)
                front.append(f"<line x1='{cx-16}' y1='{y+8}' x2='{cx+16}' y2='{y+8}' stroke='{NAVY}' stroke-width='1.6'{dash}/>")
        elif kind == "double":
            line(cx - 50, y, cx + 50, y, double=True)
        elif kind == "single":
            line(cx - 50, y, cx + 50, y)
        elif kind == "dashed":
            line(cx - 50, y, cx + 50, y, dashed=True)
        elif kind == "circle":
            front.append(f"<circle cx='{cx}' cy='{y}' r='18' fill='#FFFFFF' stroke='{NAVY}' stroke-width='2.2'/>")
            text(cx, y, "d", size=18, weight="700")
        text(LX + 135, y, label, size=18, anchor="start")
    text(LX, LY + 50 + 13 * 54, "Caption under each box: table · columns · rows", size=16, fill=GREY, anchor="start")


def table_panel(MX, MY, heading, groups, indent=470, wrap=92):
    """Heading, then one row per group: bold title, then its tables wrapped at `wrap` chars."""
    text(MX, MY, heading, size=26, weight="700", anchor="start")
    y = MY + 50
    for title, tables in groups:
        text(MX, y, title, size=18, weight="700", anchor="start")
        chunk, lines_out = [], []
        for t in tables:
            if sum(len(c) + 3 for c in chunk) + len(t) > wrap:
                lines_out.append(chunk)
                chunk = []
            chunk.append(t)
        lines_out.append(chunk)
        for row in lines_out:
            text(MX + indent, y, " · ".join(row), size=17, family=MONO, fill="#333333", anchor="start")
            y += 30
        y += 12
    return y


def save(name, W, H):
    out = ERD / name
    svg = (f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 {W} {H}' width='{W}' height='{H}'>\n"
           f"<rect width='{W}' height='{H}' fill='#FFFFFF'/>\n" + "\n".join(back + front) + "\n</svg>\n")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.with_suffix(".svg").write_text(svg)
    if shutil.which("rsvg-convert"):
        subprocess.run(["rsvg-convert", "-o", str(out.with_suffix(".png")), str(out.with_suffix(".svg"))], check=True)
    print(f"wrote {out.with_suffix('.svg')}")


# ============================================================================
# The 31-relation analysis core (default)
# ============================================================================
def draw_core():
    W, H = 6000, 3520

    # ------------------------------------------------------------ ACCIDENT zone
    entity("ACCIDENT", 3000, 560, "accident")
    attr("ST_CASE", 2660, 810, "ACCIDENT", "key")
    attr("FATALS", 2870, 840, "ACCIDENT")
    attr("CRASHRF", 3110, 840, "ACCIDENT", "multi")
    attr("WEATHER", 3340, 810, "ACCIDENT", "multi")

    entity("CALENDAR", 3000, 115, "calendar", lookup=True)
    rel("ON_DATE", 3000, 300)
    connect("ACCIDENT", "ON_DATE", "CALENDAR", "N", "1", total1=True, total2=True)

    # crash-level 1:1 extensions, left
    entity("ACC_AUX", 2000, 430, "acc_aux", weak=True)
    entity("MIACC", 2000, 560, "miacc", weak=True)
    entity("MIDRVACC", 2000, 690, "midrvacc", weak=True)
    for e, r, y, tot in (("ACC_AUX", "HAS_AUX", 430, True), ("MIACC", "HAS_MI", 560, True),
                         ("MIDRVACC", "HAS_MIDRV", 690, False)):
        rel(r, 2470, y, ident=True)
        connect("ACCIDENT", r, e, "1", "1", total1=tot, total2=True)

    # crash events, right
    entity("CRASH_EVENT", 4000, 560, "cevent", weak=True)
    rel("HAS_EVENT", 3530, 560, ident=True)
    connect("ACCIDENT", "HAS_EVENT", "CRASH_EVENT", "1", "N", total1=True, total2=True)
    attr("EVENTNUM", 3880, 400, "CRASH_EVENT", "partial")
    attr("SOE", 4130, 400, "CRASH_EVENT")

    # standalone code decoder
    entity("CODE_LABELS", 1000, 470, "code_labels", lookup=True)
    text(1000, 560, "No relationship lines: decodes coded values", size=16, fill=GREY)
    text(1000, 584, "in any table, keyed by (column, code).", size=16, fill=GREY)

    # ------------------------------------------------------------ PERSON zone
    rel("INCLUDES", 2150, 960, ident=True)
    entity("PERSON", 1700, 1200, "person", weak=True)
    connect("ACCIDENT", "INCLUDES", "PERSON", "1", "N", total1=True, total2=True)
    attr("VEH_NO", 2090, 1215, "PERSON", "partial")
    attr("PER_NO", 2110, 1300, "PERSON", "partial")
    attr("PER_TYP", 2070, 1390, "PERSON")
    attr("INJ_SEV", 1990, 1480, "PERSON")
    text(2090, 1480, "← analysis target (4 = died)", size=15, fill=RED, anchor="start", halo=True)
    attr("RACE", 1440, 1480, "PERSON", "multi")
    attr("PERSONRF", 1180, 1510, "PERSON", "multi")

    entity("PER_AUX", 850, 1000, "per_aux", weak=True)
    entity("MIPER", 850, 1180, "miper", weak=True)
    entity("DRUG_TEST", 850, 1360, "drugs")
    rel("HAS_PAUX", 1260, 1000, ident=True)
    connect("PERSON", "HAS_PAUX", "PER_AUX", "1", "1", total1=True, total2=True)
    rel("HAS_MIPER", 1260, 1180, ident=True)
    connect("PERSON", "HAS_MIPER", "MIPER", "1", "1", total2=True)
    rel("TESTED", 1260, 1360)
    connect("PERSON", "TESTED", "DRUG_TEST", "1", "N", total1=True, total2=True)
    attr("drug_id", 850, 1490, "DRUG_TEST", "key")

    entity("OCCUPANT", 2200, 1750)
    entity("NON_MOTORIST", 1200, 1750)
    spec("PERSON", 1700, 1600, ["NON_MOTORIST", "OCCUPANT"], ["VEH_NO = 0", "VEH_NO > 0"], "PER_TYP")
    attr("SEAT_POS", 2200, 1900, "OCCUPANT")

    for e, tbl, r, x, tot in (("PBTYPE", "pbtype", "HAS_PB", 950, False),
                              ("SAFETYEQ", "safetyeq", "HAS_SEQ", 1450, True)):
        captioned(e, x, 2170, tbl)
        rel(r, x, 2000, ident=True)
        connect("NON_MOTORIST", r, e, "1", "1", total1=tot, total2=True, at1=0.5)
    text(1200, 2330, "Non-motorist child tables FK to person; 0 of their rows are occupants.", size=15, fill=GREY)

    # ------------------------------------------------------------ CRASH_UNIT zone
    rel("HAS_UNIT", 3850, 960, ident=True)
    entity("CRASH_UNIT", 4300, 1200, "crash_unit", weak=True)
    connect("ACCIDENT", "HAS_UNIT", "CRASH_UNIT", "1", "N", total1=True, total2=True)
    attr("BODY_TYP", 4880, 1110, "CRASH_UNIT")
    attr("MOD_YEAR", 4950, 1210, "CRASH_UNIT")
    attr("ROLLOVER", 4920, 1310, "CRASH_UNIT")
    attr("VEH_NO ", 4810, 1405, "CRASH_UNIT", "partial")
    attr("unit_type", 4660, 1500, "CRASH_UNIT")
    text(5060, 1210, "← D9: unit facts kept on the supertype", size=15, fill=GREY, anchor="start")

    entity("UNIT_EVENT", 5300, 930, "vevent", weak=True)
    rel("HAS_UEVENT", 4800, 930, ident=True)
    connect("CRASH_UNIT", "HAS_UEVENT", "UNIT_EVENT", "1", "N", total1=True, total2=True)
    rel("REFERS_TO", 5300, 560)
    connect("UNIT_EVENT", "REFERS_TO", "CRASH_EVENT", "N", "1", total1=True, total2=True, at2=0.2)
    attr("VEVENTNUM", 5700, 1030, "UNIT_EVENT", "partial")
    text(5340, 640, "D6: vevent → cevent", size=15, fill=GREY, anchor="start")

    entity("VEHICLE", 3800, 1750, "vehicle")
    entity("PARKED_WORK_VEH", 4950, 1750, "parkwork")
    spec("CRASH_UNIT", 4300, 1600, ["VEHICLE", "PARKED_WORK_VEH"], ["unit_type = 'V'", "unit_type = 'P'"], "unit_type")

    # OCCUPIES: not an FK (VEH_NO = 0 encodes "no unit"), so dashed
    rel("OCCUPIES", 3000, 1750)
    connect("OCCUPANT", "OCCUPIES", "CRASH_UNIT", "N", "1", total1=True, dashed=True, at2=0.25)

    # vehicle multivalued attributes, one row with a gap for HAS_VAUX
    vmv = [("DAMAGE", 3130), ("DISTRACT", 3300), ("DRIMPAIR", 3480), ("DRIVERRF", 3660),
           ("FACTOR", 3930), ("MANEUVER", 4100), ("VEHICLESF", 4285), ("VIOLATION", 4475), ("VISION", 4650)]
    for lab, x in vmv:
        attr(lab, x, 2160, "VEHICLE", "multi")
    attr("TRAV_SP", 3420, 1840, "VEHICLE")
    entity("VEH_AUX", 3800, 2480, "veh_aux", weak=True)
    rel("HAS_VAUX", 3800, 2330, ident=True)
    connect("VEHICLE", "HAS_VAUX", "VEH_AUX", "1", "1", total1=True, total2=True, at1=0.15)

    attr("PTYPE", 5250, 1930, "PARKED_WORK_VEH")
    text(4900, 1990, "parkwork FKs: accident (D3) and crash_unit (D5);", size=15, fill=GREY)
    text(4900, 2014, "none to vehicle.", size=15, fill=GREY)

    # ------------------------------------------------------------ annotations
    text(60, 60, "FARS 2024 — EER Model of the 31-Relation Analysis Core", size=40, weight="700", anchor="start")
    text(60, 108, "Final schema: the 31 relations in docs/schema/core-schema.md · Chen notation", size=20,
         fill=GREY, anchor="start")
    text(60, 136, "Columns from sql/schema/01_create_tables.sql; rows and participation measured on the loaded fars database",
         size=20, fill=GREY, anchor="start")
    text(60, 164, "All 53 tables stay loaded; the 22 outside the core are listed at bottom right", size=20,
         fill=GREY, anchor="start")

    text(3000, 1110, "Two specializations, both disjoint (d) and total (double line)", size=19,
         weight="700", fill=RED)
    text(3000, 1145, "CRASH_UNIT on unit_type: VEHICLE 56,011 + PARKED_WORK_VEH 1,526 = 57,537", size=17, fill=RED)
    text(3000, 1175, "PERSON on PER_TYP: OCCUPANT 79,306 + NON_MOTORIST 9,020 = 88,326", size=17, fill=RED)
    text(3000, 1215, "PERSON maps to one table (PER_TYP discriminator); CRASH_UNIT maps to three", size=16, fill=GREY)
    text(3000, 1640, "OCCUPIES is not an FK: VEH_NO = 0 encodes “no unit”,", size=15, fill=GREY)
    text(3000, 1662, "so the 9,020 non-motorist rows would violate it.", size=15, fill=GREY)
    text(3000, 1684, "292 units carry no occupant (CRASH_UNIT partial).", size=15, fill=GREY)

    # divider, legend, and the two table panels
    back.append(f"<line x1='60' y1='2640' x2='{W-60}' y2='2640' stroke='#C8CED8' stroke-width='2'/>")
    legend(80, 2710)

    groups = [
        ("Strong entity", ["accident"]),
        ("Weak entity, identifying 1:N", ["crash_unit", "person", "cevent", "vevent"]),
        ("Subtype tables (CRASH_UNIT)", ["vehicle", "parkwork"]),
        ("Entity with surrogate key", ["drugs"]),
        ("1:1 extension (weak, same key as owner)", ["acc_aux", "miacc", "midrvacc", "veh_aux",
                                                      "per_aux", "miper", "pbtype", "safetyeq"]),
        ("Multivalued attribute", ["crashrf", "weather", "damage", "distract", "drimpair", "driverrf",
                                   "factor", "maneuver", "vehiclesf", "violatn", "vision", "race", "personrf"]),
        ("Lookup, FK-enforced", ["calendar"]),
        ("Code decoder, joined by column name", ["code_labels"]),
    ]
    groups = [(f"{t} ({len(ts)})", ts) for t, ts in groups]
    mapped = [t for _, ts in groups for t in ts]
    assert sorted(mapped) == sorted(CORE), "core panel must cover the 31 core relations exactly once"
    table_panel(1300, 2710, f"Where each core table appears ({len(mapped)} relations)", groups, indent=470, wrap=80)

    cut = [(f"Rule {t}", ts) for t, ts in CUT_RULES]
    y = table_panel(3560, 2710, f"Outside the analysis core ({len(CUT)} relations, still loaded)", cut,
                    indent=480, wrap=72)
    text(3560, y + 20, "Cut rules, leakage columns and the INJ_SEV target: docs/schema/core-schema.md", size=16,
         fill=GREY, anchor="start")
    text(3560, y + 46, "Design decisions D1–D9: docs/schema/relational-schema.md", size=16, fill=GREY, anchor="start")

    save("fars_core31_eer", W, H)


# ============================================================================
# All 53 relations, as drawn for the midterm (--full)
# ============================================================================
def draw_full():
    W, H = 6000, 3620

    # ------------------------------------------------------------ ACCIDENT zone
    entity("ACCIDENT", 3000, 560, "accident")
    attr("ST_CASE", 2660, 810, "ACCIDENT", "key")
    attr("FATALS", 2870, 840, "ACCIDENT")
    attr("CRASHRF", 3110, 840, "ACCIDENT", "multi")
    attr("WEATHER", 3340, 810, "ACCIDENT", "multi")

    # lookups above the crash
    for name, tbl, x, rname, fk in (("CALENDAR", "calendar", 2350, "ON_DATE", True),
                                     ("STATE_REGION", "state_region", 2780, "IN_STATE", False),
                                     ("COUNTY", "county", 3220, "IN_COUNTY", False),
                                     ("CITY", "city", 3650, "IN_CITY", False)):
        entity(name, x, 115, tbl, lookup=True)
        rel(rname, x, 290)
        connect("ACCIDENT", rname, name, "N", "1", total1=True, total2=fk, dashed=not fk)

    # crash-level 1:1 extensions, left
    entity("ACC_AUX", 2000, 430, "acc_aux", weak=True)
    entity("MIACC", 2000, 560, "miacc", weak=True)
    entity("MIDRVACC", 2000, 690, "midrvacc", weak=True)
    for e, r, y, tot in (("ACC_AUX", "HAS_AUX", 430, True), ("MIACC", "HAS_MI", 560, True),
                         ("MIDRVACC", "HAS_MIDRV", 690, False)):
        rel(r, 2470, y, ident=True)
        connect("ACCIDENT", r, e, "1", "1", total1=tot, total2=True)
    for name, tbl, y, rname in (("ROADFC_INTER", "roadfc_inter", 360, "ROAD_FC"),
                                ("JUNC_INTSEC", "junc_intsec", 500, "JUNC")):
        entity(name, 1080, y, tbl, lookup=True)
        rel(rname, 1560, y)
        connect("ACC_AUX", rname, name, "N", "1", dashed=True)

    # crash-level children, right
    entity("CRASH_PBSZONE", 4000, 430, "crash_pbszone", weak=True)
    entity("PARKWORK_HAZMAT", 4000, 560, "parkwork_hazmat", weak=True)
    entity("CRASH_EVENT", 4000, 690, "cevent", weak=True)
    for e, r, y, c in (("CRASH_PBSZONE", "HAS_PBSZ", 430, "1"), ("PARKWORK_HAZMAT", "HAS_PHAZ", 560, "1"),
                       ("CRASH_EVENT", "HAS_EVENT", 690, "N")):
        rel(r, 3530, y, ident=True)
        connect("ACCIDENT", r, e, "1", c, total1=(e == "CRASH_EVENT"), total2=True)
    attr("EVENTNUM", 4420, 600, "CRASH_EVENT", "partial")
    attr("SOE", 4400, 790, "CRASH_EVENT")

    # ------------------------------------------------------------ PERSON zone
    rel("INCLUDES", 2150, 960, ident=True)
    entity("PERSON", 1700, 1200, "person", weak=True)
    connect("ACCIDENT", "INCLUDES", "PERSON", "1", "N", total1=True, total2=True)
    attr("VEH_NO", 2090, 1215, "PERSON", "partial")
    attr("PER_NO", 2110, 1300, "PERSON", "partial")
    attr("PER_TYP", 2070, 1390, "PERSON")
    attr("RACE", 1440, 1440, "PERSON", "multi")
    attr("PERSONRF", 1180, 1460, "PERSON", "multi")

    entity("DEATH_TIME", 850, 930, "death_time", lookup=True)
    entity("PER_AUX", 850, 1060, "per_aux", weak=True)
    entity("MIPER", 850, 1190, "miper", weak=True)
    entity("DRUG_TEST", 850, 1320, "drugs")
    entity("AGE_BAND_MAP", 165, 1060, "age_band_map", lookup=True)
    rel("DIED_AT", 1260, 930)
    connect("PERSON", "DIED_AT", "DEATH_TIME", "N", "1", total1=True)
    rel("HAS_PAUX", 1260, 1060, ident=True)
    connect("PERSON", "HAS_PAUX", "PER_AUX", "1", "1", total1=True, total2=True)
    rel("HAS_MIPER", 1260, 1190, ident=True)
    connect("PERSON", "HAS_MIPER", "MIPER", "1", "1", total2=True)
    rel("TESTED", 1260, 1320)
    connect("PERSON", "TESTED", "DRUG_TEST", "1", "N", total1=True, total2=True)
    rel("AGE_BAND", 500, 1060)
    connect("PER_AUX", "AGE_BAND", "AGE_BAND_MAP", "N", "1", dashed=True)
    attr("drug_id", 850, 1440, "DRUG_TEST", "key")

    entity("OCCUPANT", 2200, 1750)
    entity("NON_MOTORIST", 1200, 1750)
    spec("PERSON", 1700, 1490, ["NON_MOTORIST", "OCCUPANT"], ["VEH_NO = 0", "VEH_NO > 0"], "PER_TYP")
    attr("SEAT_POS", 2200, 1900, "OCCUPANT")

    for lab, x, y in (("NMCRASH", 760, 1650), ("NMIMPAIR", 700, 1750), ("NMPRIOR", 760, 1850)):
        attr(lab, x, y, "NON_MOTORIST", "multi")
    for e, tbl, r, x, tot in (("PBTYPE", "pbtype", "HAS_PB", 880, False),
                              ("SAFETYEQ", "safetyeq", "HAS_SEQ", 1200, True),
                              ("NMDISTRACT", "nmdistract", "HAS_NMD", 1520, True)):
        captioned(e, x, 2170, tbl)
        rel(r, x, 2000, ident=True)
        connect("NON_MOTORIST", r, e, "1", "1", total1=tot, total2=True, at1=0.5)
    entity("PED_CRASH_GROUP", 640, 2480, "ped_crash_group", lookup=True)
    entity("BIKE_CRASH_GROUP", 1150, 2480, "bike_crash_group", lookup=True)
    rel("PED_GRP", 640, 2340)
    rel("BIKE_GRP", 1150, 2340)
    connect("PBTYPE", "PED_GRP", "PED_CRASH_GROUP", "N", "1", dashed=True)
    connect("PBTYPE", "BIKE_GRP", "BIKE_CRASH_GROUP", "N", "1", dashed=True)

    # ------------------------------------------------------------ CRASH_UNIT zone
    rel("HAS_UNIT", 3850, 960, ident=True)
    entity("CRASH_UNIT", 4300, 1200, "crash_unit", weak=True)
    connect("ACCIDENT", "HAS_UNIT", "CRASH_UNIT", "1", "N", total1=True, total2=True)
    attr("unit_type", 4720, 1470, "CRASH_UNIT")
    attr("VEH_NO ", 4760, 1370, "CRASH_UNIT", "partial")

    entity("UNIT_EVENT", 5250, 930, "vevent", weak=True)
    entity("VPICDECODE", 5250, 1080, "vpicdecode", weak=True)
    entity("VPIC_TRAILER", 5250, 1230, "vpictrailerdecode", weak=True)
    for e, r, y, c, tot in (("UNIT_EVENT", "HAS_UEVENT", 930, "N", True), ("VPICDECODE", "HAS_VPIC", 1080, "1", False),
                            ("VPIC_TRAILER", "HAS_TRLR", 1230, "N", False)):
        rel(r, 4800, y, ident=True)
        connect("CRASH_UNIT", r, e, "1", c, total1=tot, total2=True)
    rel("REFERS_TO", 4820, 690)
    connect("UNIT_EVENT", "REFERS_TO", "CRASH_EVENT", "N", "1", total1=True, total2=True, at2=0.35)
    entity("VSOE", 5610, 800, "vsoe", weak=True, caption=False)
    text(5610, 742, f"vsoe · {COLS['vsoe']} cols · {ROWS['vsoe']:,} rows", size=14, fill=GREY, family=MONO)
    rel("HAS_SOE", 5610, 930, ident=True)
    connect("UNIT_EVENT", "HAS_SOE", "VSOE", "1", "1", total1=True, total2=True, at1=0.6, at2=0.6)
    attr("VEVENTNUM", 5660, 1040, "UNIT_EVENT", "partial")
    attr("TRAILER_NO", 5680, 1330, "VPIC_TRAILER", "partial")

    entity("VEHICLE", 3800, 1750, "vehicle")
    entity("PARKED_WORK_VEH", 4950, 1750, "parkwork")
    spec("CRASH_UNIT", 4300, 1490, ["VEHICLE", "PARKED_WORK_VEH"], ["unit_type = 'V'", "unit_type = 'P'"], "unit_type")

    # OCCUPIES: not an FK (VEH_NO = 0 encodes "no unit"), so dashed
    rel("OCCUPIES", 3000, 1750)
    connect("OCCUPANT", "OCCUPIES", "CRASH_UNIT", "N", "1", total1=True, dashed=True, at2=0.25)

    # vehicle multivalued attributes, one row with gaps for the two relationship lines
    vmv = [("DAMAGE", 2960), ("DISTRACT", 3140), ("DRIMPAIR", 3320), ("DRIVERRF", 3500), ("FACTOR", 3800),
           ("MANEUVER", 4110), ("VEHICLESF", 4300), ("VIOLATION", 4490), ("VISION", 4670)]
    for lab, x in vmv:
        attr(lab, x, 2160, "VEHICLE", "multi")
    attr("TRAV_SP", 3450, 1830, "VEHICLE")
    entity("VEH_AUX", 3540, 2480, "veh_aux", weak=True)
    entity("VIN_DETAIL", 4080, 2480, "vin_detail", lookup=True)
    rel("HAS_VAUX", 3600, 2330, ident=True)
    connect("VEHICLE", "HAS_VAUX", "VEH_AUX", "1", "1", total1=True, total2=True, at1=0.15)
    rel("HAS_VIN", 4020, 2330)
    connect("VEHICLE", "HAS_VIN", "VIN_DETAIL", "N", "1", total1=True, total2=True, at1=0.15)

    attr("PTYPE", 4800, 1960, "PARKED_WORK_VEH")
    attr("PVEHICLESF", 5130, 1980, "PARKED_WORK_VEH", "multi")
    entity("PVIN_DETAIL", 5560, 2200, "pvin_detail", lookup=True)
    rel("HAS_PVIN", 5470, 1750)
    connect("PARKED_WORK_VEH", "HAS_PVIN", "PVIN_DETAIL", "N", "1", dashed=True, at2=0.5)

    # ------------------------------------------------------------ annotations
    text(60, 60, "FARS 2024 — Full EER Model", size=40, weight="700", anchor="start")
    text(60, 108, "All 53 relations in sql/schema/01_create_tables.sql · Chen notation", size=20,
         fill=GREY, anchor="start")
    text(60, 136, "Row counts and participation measured on the loaded fars database, 2026-10-08", size=20,
         fill=GREY, anchor="start")

    text(3000, 1110, "Two specializations, both disjoint (d) and total (double line)", size=19,
         weight="700", fill=RED)
    text(3000, 1145, "CRASH_UNIT on unit_type: VEHICLE 56,011 + PARKED_WORK_VEH 1,526 = 57,537", size=17, fill=RED)
    text(3000, 1175, "PERSON on PER_TYP: OCCUPANT 79,306 + NON_MOTORIST 9,020 = 88,326", size=17, fill=RED)
    text(3000, 1215, "PERSON maps to one table (PER_TYP discriminator); CRASH_UNIT maps to three", size=16, fill=GREY)
    text(3000, 1640, "OCCUPIES is not an FK: VEH_NO = 0 encodes “no unit”,", size=15, fill=GREY)
    text(3000, 1662, "so the 9,020 non-motorist rows would violate it.", size=15, fill=GREY)
    text(3000, 1684, "292 units carry no occupant (CRASH_UNIT partial).", size=15, fill=GREY)
    text(1200, 2600, "Non-motorist child tables FK to person; 0 of their rows are occupants.", size=15, fill=GREY)
    text(5130, 2045, "FK → accident only (D3)", size=14, fill=GREY)

    # divider + legend
    back.append(f"<line x1='60' y1='2690' x2='{W-60}' y2='2690' stroke='#C8CED8' stroke-width='2'/>")
    legend(80, 2760)

    # table -> construct mapping, every one of the 53 relations
    groups = [
        ("Strong entity", ["accident"]),
        ("Weak entity, identifying 1:N", ["crash_unit", "person", "cevent", "vevent", "vpictrailerdecode"]),
        ("Subtype tables (CRASH_UNIT)", ["vehicle", "parkwork"]),
        ("Entity with surrogate key", ["drugs"]),
        ("1:1 extension (weak, same key as owner)", ["acc_aux", "miacc", "midrvacc", "crash_pbszone",
                                                      "parkwork_hazmat", "vsoe", "vpicdecode", "veh_aux",
                                                      "per_aux", "miper", "pbtype", "safetyeq", "nmdistract"]),
        ("Multivalued attribute", ["crashrf", "weather", "damage", "distract", "drimpair", "driverrf",
                                   "factor", "maneuver", "vehiclesf", "violatn", "vision", "pvehiclesf",
                                   "race", "personrf", "nmcrash", "nmimpair", "nmprior"]),
        ("Lookup, FK-enforced", ["calendar", "death_time", "vin_detail"]),
        ("Lookup, logical only (dashed)", ["state_region", "county", "city", "roadfc_inter", "junc_intsec",
                                           "age_band_map", "ped_crash_group", "bike_crash_group", "pvin_detail"]),
        ("Code decoders, joined by column name", ["code_labels", "vpic_labels"]),
    ]
    mapped = [t for _, ts in groups for t in ts]
    assert sorted(mapped) == sorted(COLS), "mapping panel must cover every table exactly once"
    groups = [(f"{t} ({len(ts)})", ts) for t, ts in groups]
    table_panel(1300, 2760, f"Where each table appears ({len(mapped)} relations)", groups)

    # standalone code decoders
    entity("CODE_LABELS", 4950, 3150, "code_labels", lookup=True)
    entity("VPIC_LABELS", 5500, 3150, "vpic_labels", lookup=True)
    text(5225, 3270, "No relationship lines: these decode coded values", size=16, fill=GREY)
    text(5225, 3294, "in any table, keyed by (column, code) / (attribute, id).", size=16, fill=GREY)
    text(5225, 3350, "Design decisions D1–D9: docs/schema/relational-schema.md", size=16, fill=GREY)

    save("fars_eer_full", W, H)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--full", action="store_true", help="draw all 53 relations (the midterm diagram)")
    args = ap.parse_args()
    draw_full() if args.full else draw_core()
