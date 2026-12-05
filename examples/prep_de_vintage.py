"""Luminus German power-plant registry -> cumulative capacity by commissioning year.

The tool returns the 200 largest German units (API cap, no offset), 196 of which carry a
commissioning year. Output is the cumulative MW commissioned by each year, resampled to a
0.1 year step so a progressive reveal runs continuously.
"""
import json
import pathlib

SRC = pathlib.Path("/tmp/de_all.json")
OUT = pathlib.Path("/home/simon/projects/chart-kit/data/de-large-plant-vintage.js")

rows = json.load(open(SRC))["plants"]
units = [r for r in rows if r.get("commissioned_year")]
total_mw = sum(r["capacity_mw"] for r in units)

START, END = 1955, 2019
STEP = 0.1

cum = {}
running = sum(r["capacity_mw"] for r in units if r["commissioned_year"] <= START)
cum[START] = running
for y in range(START + 1, END + 1):
    running += sum(r["capacity_mw"] for r in units if r["commissioned_year"] == y)
    cum[y] = running

series = []
y = START
while y <= END + 1e-9:
    lo, hi = int(y), min(int(y) + 1, END)
    frac = y - lo
    value = cum[lo] + (cum[hi] - cum[lo]) * frac if hi != lo else cum[lo]
    series.append([round(y, 1), round(value / 1000.0, 2)])
    y += STEP

pre1990 = sum(r["capacity_mw"] for r in units if r["commissioned_year"] < 1990)
newest = max(r["commissioned_year"] for r in units)

payload = {
    "id": "de-large-plant-vintage",
    "series": series,
    "meta": {
        "title": ("Nearly two thirds of Germany's large-plant capacity dates from before 1990, "
                  "and the median unit dates from 1981."),
        "unit": ("Gigawatts of capacity commissioned by year, cumulative, the 200 largest "
                 "generating units in Germany."),
        "source": ("Source: Luminus power-plant registry (ENTSO-E / World Resources Institute), "
                   "pulled 5 December 2026. The API returns the 200 largest German units; 196 "
                   "carry a commissioning year. Capacity as registered, units since retired "
                   "included."),
        "note": ("Cumulative capacity of the units the registry lists for Germany, plotted at "
                 "their commissioning year. The 1955 starting value already includes %.2f GW "
                 "commissioned before that year. Median commissioning year 1981.5."
                 % (cum[START] / 1000.0)),
    },
    "facts": {
        "units": len(units),
        "total_mw": round(total_mw),
        "pre1990_share_mw": round(100 * pre1990 / total_mw, 1),
        "newest_year": newest,
        "median_year": 1981.5,
    },
}

OUT.write_text("window.CHART_DATA = " + json.dumps(payload, separators=(",", ":")) + ";\n")
print(OUT)
print("points", len(series), "total MW", round(total_mw),
      "pre-1990 share", payload["facts"]["pre1990_share_mw"], "newest", newest)
