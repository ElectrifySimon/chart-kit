"""German plant register -> cumulative capacity by commissioning year.

Input: data/de-plants-opsd-2020-10-01.csv, the German rows of Open Power System Data,
Conventional power plants, version 2020-10-01 (data.open-power-system-data.org), whose
per-row source field reads BNetzA/UBA. 879 units, 852 with a commissioning year.
Pulled with the luminus MCP tool get_power_plants, which caps at 200 rows, so the full
package CSV is read directly instead.

Output: data/de-large-plant-vintage.js, a 0.1 year series for the progressive reveal.
"""
import csv
import json
import pathlib
import statistics

ROOT = pathlib.Path("/home/simon/projects/chart-kit")
SRC = ROOT / "data" / "de-plants-opsd-2020-10-01.csv"
OUT = ROOT / "data" / "de-large-plant-vintage.js"

START, END, STEP = 1955, 2019, 0.1

units = []
for r in csv.DictReader(open(SRC, encoding="utf-8")):
    cap = float(r["capacity"] or 0)
    y = (r["commissioned"] or "").strip()
    try:
        year = int(float(y))
    except ValueError:
        year = None
    if cap <= 0:
        continue
    units.append({"name": r["name"], "fuel": r["energy_source"], "mw": cap, "year": year})

dated = [u for u in units if u["year"]]
total_mw = sum(u["mw"] for u in dated)
pre1990 = sum(u["mw"] for u in dated if u["year"] < 1990)
median_year = statistics.median([u["year"] for u in dated])

cum = {START: sum(u["mw"] for u in dated if u["year"] <= START)}
running = cum[START]
for y in range(START + 1, END + 1):
    running += sum(u["mw"] for u in dated if u["year"] == y)
    cum[y] = running

series, y = [], float(START)
while y <= END + 1e-9:
    lo, hi = int(y), min(int(y) + 1, END)
    frac = y - lo
    value = cum[lo] + (cum[hi] - cum[lo]) * frac if hi != lo else cum[lo]
    series.append([round(y, 1), round(value / 1000.0, 2)])
    y = round(y + STEP, 10)

payload = {
    "id": "de-plant-vintage",
    "series": series,
    "meta": {
        "title": ("Three fifths of Germany's registered generating capacity was commissioned "
                  "before 1990, and the median unit dates from 1989."),
        "unit": ("Gigawatts of capacity commissioned by year, cumulative, 830 generating units "
                 "in the German plant register."),
        "source": ("Bundesnetzagentur and Umweltbundesamt (2020). Kraftwerksliste [Data set], "
                   "via Open Power System Data, Conventional power plants, version 2020-10-01. "
                   "https://www.bundesnetzagentur.de/DE/Fachthemen/ElektrizitaetundGas/"
                   "Versorgungssicherheit/Erzeugungskapazitaeten/Kraftwerksliste/start.html"),
    },
    "facts": {
        "units": len(units),
        "dated_units": len(dated),
        "dated_mw": round(total_mw),
        "pre1990_share_mw": round(100 * pre1990 / total_mw, 1),
        "median_year": median_year,
        "newest_year": max(u["year"] for u in dated),
        "baseline_mw_at_start": round(cum[START]),
    },
}

OUT.write_text("window.CHART_DATA = " + json.dumps(payload, separators=(",", ":")) + ";\n")
f = payload["facts"]
print(OUT)
print("points", len(series), "| units", f["units"], "dated", f["dated_units"],
      "| total GW", round(f["dated_mw"] / 1000, 1), "| pre-1990 %", f["pre1990_share_mw"],
      "| median", f["median_year"], "| newest", f["newest_year"])
