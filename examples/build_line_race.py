"""Inline the fertility line-race into one HTML.

Output: examples/dist/Fertility-Continents-Line-Race.html, opens from disk.
"""
import base64
import pathlib
import re

ROOT = pathlib.Path("/home/simon/projects/chart-kit")
PAGE = ROOT / "examples" / "line-race.html"
DIST = ROOT / "examples" / "dist"
DIST.mkdir(exist_ok=True)

html = PAGE.read_text()
css = (ROOT / "chart-kit.css").read_text()
for weight in (400, 500, 600, 700):
    name = "figtree-latin-%d-normal.woff2" % weight
    b64 = base64.b64encode((ROOT / "vendor" / name).read_bytes()).decode()
    css = css.replace("url(../vendor/%s) format('woff2')" % name,
                      "url(data:font/woff2;base64,%s) format('woff2')" % b64)
html = html.replace('<link rel="stylesheet" href="../chart-kit.css">', "<style>\n" + css + "\n</style>")

for src, path in [
    ("../vendor/echarts.min.js", ROOT / "vendor" / "echarts.min.js"),
    ("../chart-kit.js", ROOT / "chart-kit.js"),
    ("../types/line-race.js", ROOT / "types" / "line-race.js"),
    ("../data/fertility-continents.js", ROOT / "data" / "fertility-continents.js"),
]:
    html = html.replace('<script src="%s"></script>' % src, "<script>\n" + path.read_text() + "\n</script>")

stale = re.findall(r'<(?:script[^>]*\ssrc|link[^>]*\shref)="([^"]+)"', html)
assert not stale, "uninlined reference remains: %s" % stale
assert "url(../vendor" not in html

out = DIST / "Fertility-Continents-Line-Race.html"
out.write_text(html)
print(out, round(len(html) / 1024), "KB")
