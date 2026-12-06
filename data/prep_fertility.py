"""Fertility rate by continent, 1950-2023 -> data/fertility-continents.js

Source: Our World in Data grapher "children-per-woman-un", which republishes the
UN World Population Prospects (2024 revision), variant estimates, both sexes.
Pulled 2026-12-06 from
  https://ourworldindata.org/grapher/children-per-woman-un.csv?v=1&csvType=full&useColumnShortNames=true
Continent rows are OWID aggregates (OWID_AFR and siblings), not single countries.

Output: one series per continent on a shared annual x grid, plus a figure.json
(schema 3, line-race) that chart-studio can read without the numbers moving.
"""
import csv
import io
import json
import pathlib
import urllib.request

ROOT = pathlib.Path("/home/simon/projects/chart-kit")
OUT_JS = ROOT / "data" / "fertility-continents.js"
OUT_FIG = ROOT / "data" / "fertility-continents.figure.json"

URL = ("https://ourworldindata.org/grapher/children-per-woman-un.csv"
       "?v=1&csvType=full&useColumnShortNames=true")
COL = "fertility_rate__sex_all__age_all__variant_estimates"

# OWID aggregate code -> (display name, colour)
CONTINENTS = {
    "OWID_AFR": ("Africa", "#d35079"),
    "OWID_ASI": ("Asia", "#0073a7"),
    "OWID_SAM": ("South America", "#8b5cf6"),
    "OWID_NAM": ("North America", "#f3913a"),
    "OWID_OCE": ("Oceania", "#14b8a6"),
    "OWID_EUR": ("Europe", "#7f9c1f"),
}
START, END = 1950, 2023


def fetch() -> str:
    req = urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read().decode("utf-8")


def main() -> None:
    rows = list(csv.DictReader(io.StringIO(fetch())))
    by_code = {r["code"]: r for r in rows if r["year"].isdigit()}
    series, facts = [], {}
    for code, (name, colour) in CONTINENTS.items():
        pts = []
        for r in rows:
            if r["code"] != code or not r["year"].isdigit():
                continue
            y = int(r["year"])
            if START <= y <= END and r[COL]:
                pts.append([y, round(float(r[COL]), 3)])
        pts.sort()
        if len(pts) != END - START + 1:
            raise SystemExit(f"{name}: {len(pts)} points, expected {END - START + 1}")
        series.append({"name": name, "color": colour, "points": pts})
        facts[name] = {"first": pts[0][1], "last": pts[-1][1]}

    payload = {
        "id": "fertility-continents",
        "series": series,
        "meta": {
            "title": "Every continent cut its fertility rate after 1950. Africa cut it least.",
            "unit": "Children per woman, total fertility rate. 1950 to 2023.",
            "source": "Source: UN World Population Prospects (2024) via Our World in Data.",
            "note": "Continental aggregates, both sexes, variant estimates.",
        },
        "facts": facts,
    }
    OUT_JS.write_text("window.CHART_DATA_FERTILITY = " + json.dumps(payload, separators=(",", ":")) + ";\n")

    # the studio contract: the numbers are sealed, the card is not
    fig = {
        "schema": 3,
        "sealed": {
            "id": "fertility-continents",
            "schema": 3,
            "chartType": "line-race",
            "series": [],
            "races": series,
            "highlight": "Africa",
            "x": {"min": START, "max": END, "step": 10},
            "y": {"min": 0, "max": 7, "step": 1},
            "value": {"prefix": "", "suffix": "", "decimals": 2},
            "hash": "",
        },
        "card": {
            "kicker": "Figure",
            "headline": payload["meta"]["title"],
            "unit": payload["meta"]["unit"],
            "source": payload["meta"]["source"],
            "headPill": "year-value",
            "format": "4:5",
            "palette": "paper",
            "accent": "#FFB020",
            "brandPlace": "footer-right",
            "tags": "",
        },
    }
    OUT_FIG.write_text(json.dumps(fig, indent=2) + "\n")

    # seal it with the studio's own fingerprint function, so both sides agree byte for byte
    import subprocess
    node = (
        "const fs=require('fs'),c=require('crypto');"
        "const f=JSON.parse(fs.readFileSync(process.argv[1],'utf8'));"
        "const fp=f.sealed.races.map(r=>r.name+'='+r.points.map(p=>p[0].toFixed(2)+','+p[1].toFixed(2)).join(';')).join('|');"
        "f.sealed.hash=c.createHash('sha256').update(fp).digest('hex');"
        "fs.writeFileSync(process.argv[1], JSON.stringify(f,null,2)+'\\n');"
        "console.log(f.sealed.hash)"
    )
    h = subprocess.run(["node", "-e", node, str(OUT_FIG)], capture_output=True, text=True, check=True)
    print("sealed hash", h.stdout.strip()[:16])

    print(OUT_JS, OUT_JS.stat().st_size, "B")
    print(OUT_FIG, OUT_FIG.stat().st_size, "B")
    for name, f in facts.items():
        print(f"  {name:<14} {f['first']:.2f} -> {f['last']:.2f}")


if __name__ == "__main__":
    main()
