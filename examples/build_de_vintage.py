"""Inline the German plant-vintage figure into one HTML, and write its CSV companions.

Output (into examples/dist/):
  German-Large-Plant-Vintage.html          single file, opens from disk
  German-Large-Plant-Vintage_cumulative.csv
  German-Large-Plant-Vintage_units.csv
"""
import base64
import hashlib
import csv
import json
import pathlib
import re

ROOT = pathlib.Path("/home/simon/projects/chart-kit")
PAGE = ROOT / "examples" / "de-large-plant-vintage.html"
DATA = ROOT / "data" / "de-large-plant-vintage.js"
REGISTRY = ROOT / "data" / "de-plants-opsd-2020-10-01.csv"
DIST = ROOT / "examples" / "dist"
DIST.mkdir(exist_ok=True)

BASIS = ("Bundesnetzagentur and Umweltbundesamt (2020), Kraftwerksliste, via Open Power "
         "System Data, Conventional power plants, version 2020-10-01")

# ---------------------------------------------------------------- single file
html = PAGE.read_text()

css = (ROOT / "chart-kit.css").read_text()
for weight in (400, 500, 600, 700):
    name = "figtree-latin-%d-normal.woff2" % weight
    b64 = base64.b64encode((ROOT / "vendor" / name).read_bytes()).decode()
    html = html.replace("url(../vendor/%s) format('woff2')" % name,
                        "url(data:font/woff2;base64,%s) format('woff2')" % b64)
html = html.replace('<link rel="stylesheet" href="../chart-kit.css">', "<style>\n" + css + "\n</style>")

for src, path in [
    ("../vendor/echarts.min.js", ROOT / "vendor" / "echarts.min.js"),
    ("../data/de-large-plant-vintage.js", DATA),
    ("../chart-kit.js", ROOT / "chart-kit.js"),
    ("../types/progressive-line.js", ROOT / "types" / "progressive-line.js"),
]:
    html = html.replace('<script src="%s"></script>' % src, "<script>\n" + path.read_text() + "\n</script>")

html = html.replace('<!-- Kit mode: add <link rel="stylesheet" href="chart-kit.css"> and the kit scripts, then the adapter\n     below delegates the card, the clock and the replay button to ChartKit.mount. -->\n', "")
stale = re.findall(r'<(?:script[^>]*\ssrc|link[^>]*\shref)="([^"]+)"', html)
assert not stale, "uninlined reference remains: %s" % stale
assert "url(../vendor" not in html

out = DIST / "German-Large-Plant-Vintage.html"
out.write_text(html)
print(out, round(len(html) / 1024), "KB")

# ---------------------------------------------------------------------- CSVs
payload = json.loads(DATA.read_text()[DATA.read_text().index("{"):DATA.read_text().rindex(";")])

cum = [[x, y] for x, y in payload["series"] if abs(x - round(x)) < 1e-9]
with open(DIST / "German-Large-Plant-Vintage_cumulative.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["commissioning_year", "cumulative_capacity_gw", "basis"])
    for x, y in cum:
        w.writerow([int(round(x)), f"{y:.2f}", BASIS])

rows = list(csv.DictReader(open(REGISTRY, encoding="utf-8")))
rows.sort(key=lambda r: -float(r["capacity"] or 0))
with open(DIST / "German-Large-Plant-Vintage_units.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["rank_by_capacity", "name", "fuel", "capacity_mw", "commissioned_year", "basis"])
    for i, r in enumerate(rows, 1):
        year = (r["commissioned"] or "").strip()
        w.writerow([i, r["name"], r["energy_source"], r["capacity"] or "",
                    int(float(year)) if year else "", BASIS])
print("csv rows", len(cum), len(rows))

# ----------------------------------------------------------------- figure.json
# The contract with chart-studio: sealed data plus the editable card defaults.
fp = ";".join("%.2f,%.2f" % (x, y) for x, y in payload["series"])
figure = {
    "schema": 1,
    "sealed": {
        "id": "de-plant-vintage",
        "schema": 1,
        "chartType": "area",
        "series": payload["series"],
        "x": {"min": 1955, "max": 2020, "step": 10},
        "y": {"min": 0, "max": 120, "step": 20},
        "value": {"prefix": "", "suffix": " GW", "decimals": 1},
        "hash": hashlib.sha256(fp.encode()).hexdigest(),
    },
    "card": {
        "kicker": "Figure",
        "headline": payload["meta"]["title"],
        "unit": payload["meta"]["unit"],
        "source": payload["meta"]["source"],
        "accent": "#0073ab",
        "ink": "#0f172a",
        "bg": "#ffffff",
        "format": "4:5",
        "effect": "none",
        "font": "inter",
    },
}
(DIST / "German-Large-Plant-Vintage.figure.json").write_text(json.dumps(figure, indent=2))
print("figure.json", figure["sealed"]["hash"][:10], len(payload["series"]), "points")
