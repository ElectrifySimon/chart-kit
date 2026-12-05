"""Build the single-file deliverable from the chart-kit sources.

Inlines echarts, chart-kit.js, the chart type, the data and the fonts, so the file
opens from disk with no server and no sibling folder.
"""
import base64
import pathlib
import re

ROOT = pathlib.Path(__file__).parent
OUT = ROOT / "dist" / "Annual-IOU-Transmission-Investment.html"

html = (ROOT / "index.html").read_text()

css = (ROOT / "vendor" / "fonts.css").read_text() + "\n" + (ROOT / "chart-kit.css").read_text()
for weight in (400, 500, 600, 700):
    name = "figtree-latin-%d-normal.woff2" % weight
    b64 = base64.b64encode((ROOT / "vendor" / name).read_bytes()).decode()
    css = css.replace("url(%s) format('woff2')" % name, "url(data:font/woff2;base64,%s) format('woff2')" % b64)

html = html.replace('<link rel="stylesheet" href="vendor/fonts.css">\n', "")
html = html.replace('<link rel="stylesheet" href="chart-kit.css">', "<style>\n" + css + "\n</style>")

for src, path in [
    ("vendor/echarts.min.js", ROOT / "vendor" / "echarts.min.js"),
    ("chart-kit.js", ROOT / "chart-kit.js"),
    ("types/progressive-line.js", ROOT / "types" / "progressive-line.js"),
    ("data/transmission-investment.js", ROOT / "data" / "transmission-investment.js"),
]:
    body = path.read_text()
    html = html.replace('<script src="%s"></script>' % src, "<script>\n" + body + "\n</script>")

stale = re.findall(r'<(?:script[^>]*\ssrc|link[^>]*\shref)="([^"]+)"', html)
assert not stale, "uninlined reference remains: %s" % stale

OUT.parent.mkdir(exist_ok=True)
OUT.write_text(html)
print(OUT, round(len(html) / 1024), "KB")
