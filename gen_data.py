"""Regenerate data/transmission-investment.js from the digitised yearly series.

Input:  ../li-transmission-chart source series (year, billion real 2025$)
Output: data/transmission-investment.js, one window.CHART_DATA object with both
        the yearly points and the dense 0.05 year curve the reveal loop draws.
"""
import json
import pathlib

import numpy as np

SERIES = pathlib.Path("/home/simon/.hermes/profiles/quinn/cache/scratch/series.json")
OUT = pathlib.Path(__file__).parent / "data" / "transmission-investment.js"

yearly = json.load(open(SERIES))
years = np.array([y for y, _ in yearly], float)
vals = np.array([v for _, v in yearly], float)

# monotone cubic (Fritsch-Carlson)
h = np.diff(years)
delta = np.diff(vals) / h
m = np.zeros_like(vals)
m[0], m[-1] = delta[0], delta[-1]
for i in range(1, len(vals) - 1):
    if delta[i - 1] * delta[i] <= 0:
        m[i] = 0.0
    else:
        w1 = 2 * h[i] + h[i - 1]
        w2 = h[i] + 2 * h[i - 1]
        m[i] = (w1 + w2) / (w1 / delta[i - 1] + w2 / delta[i])

STEP = 0.05
xs = np.arange(years[0], years[-1] + 1e-9, STEP)
ys = np.empty_like(xs)
for i, x in enumerate(xs):
    k = min(max(np.searchsorted(years, x, side="right") - 1, 0), len(years) - 2)
    t = (x - years[k]) / h[k]
    t2, t3 = t * t, t * t * t
    ys[i] = ((2 * t3 - 3 * t2 + 1) * vals[k]
             + (t3 - 2 * t2 + t) * h[k] * m[k]
             + (-2 * t3 + 3 * t2) * vals[k + 1]
             + (t3 - t2) * h[k] * m[k + 1])

dense = [[round(float(x), 2), round(float(y), 2)] for x, y in zip(xs, np.clip(ys, 0, None))]

payload = {
    "id": "transmission-investment",
    "series": dense,
    "yearly": [[int(y), round(float(v), 2)] for y, v in yearly],
    "meta": {
        "title": "Annual investor-owned utility transmission investment, 1955 to 2025",
        "unit": "Billion 2025 dollars, annual, investor-owned utilities in the United States.",
        "source": ("Source: FERC and EEI, as published by Ryan Wiser, LBNL, December 2026. "
                   "Values digitised from the published chart, about plus or minus 0.5 billion. "
                   "Anchors checked against the original: 1966 $11.1B, 2017 $25.9B."),
        "note": ("Digitised from the published animation, calibrated against the $0 to $40 grid. "
                 "Curve resampled to a 0.05 year step so the sweep runs continuously."),
    },
}

OUT.write_text("window.CHART_DATA = " + json.dumps(payload, separators=(",", ":")) + ";\n")
print(OUT, len(dense), "dense points", len(yearly), "yearly")
