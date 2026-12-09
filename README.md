# chart-kit

Shared infrastructure for custom charts. A custom chart is one that no engine ships: the progressive line, the line race, the load duration curve with a shaded band, a slope chart, a ridge of hourly profiles. The chart type changes; everything around it does not.

The kit authors figures.

| Field | Value |
|---|---|
| What it is | JavaScript kit that authors custom chart types for sealed figure cards |
| Ships | Two types, progressive line and line race, plus the card shell and clock |
| Output | A `figure.json` with a sealed series block and an editable card block |
| Demo | None hosted; `examples/` and `index.html` are local build tests |
| Verification | `self-test.html`, 23 assertions across the kit and both types |
| Dependencies | ECharts, vendored; no build step, no bundler |
| Licence | MIT |
It is not published as a site: there is no hosted demo here. A figure reaches an audience through [chart-studio](https://github.com/ElectrifySimon/chart-studio), which reads the sealed `figure.json` this kit writes. The pages under `examples/` are local build tests.

This kit owns the surroundings, so a new type is a small file:

| Concern | Where |
|---|---|
| House tokens and palette | `chart-kit.js` (`TOKENS`, `PALETTE`), `chart-kit.css` |
| Figure card: title, unit, source, replay | `ChartKit.shell()`, `.ck-figure` |
| Axis, gridline and tooltip defaults | `ChartKit.axisX`, `axisY`, `tip`, `base` |
| The animation clock, fps telemetry, reduced motion | `ChartKit.mount()` |
| Resize, replay, destroy | `ChartKit.mount()` |
| Type registry | `ChartKit.register(name, {create})` |

## Usage

```html
<link rel="stylesheet" href="vendor/fonts.css">
<link rel="stylesheet" href="chart-kit.css">
<script src="vendor/echarts.min.js"></script>
<script src="chart-kit.js"></script>
<script src="types/progressive-line.js"></script>
<script src="data/my-series.js"></script>
<script>
  ChartKit.mount(document.getElementById('chart'), {
    type: 'progressive-line',
    data: window.CHART_DATA.series,     // [[x, y], ...]
    title: 'Annual ... investment, 1955 to 2025',
    unit: 'Billion 2025 dollars, ...',
    source: 'Source: FERC and EEI ...',
    note: 'Optional caveat under the card',
    duration: 7000,
    options: {x: {min: 1955, max: 2025, step: 10}, y: {min: 0, max: 40, step: 5}}
  });
</script>
```

`ChartKit.mount` returns a handle: `{chart, state, draw, play, replay, finish, resize, destroy}`. `state` carries `{frames, progress, fps, done, lastX, lastY}`, which is what the tests read.

## Adding a type

A type supplies `create(ctx)` returning three things:

```js
ChartKit.register('my-type', {
  create: function (ctx) {
    // ctx: {chart, data, options, tokens, palette, shell, state}
    return {
      option: {...},                       // initial ECharts option
      frame: function (frac, state) {      // partial option, merged every tick
        return {series: [{id: 'main', data: slice}]};
      },
      done: function (state) {             // partial option, merged once at the end
        return {tooltip: ChartKit.tip(...)};
      },
      resize: function (state) {}          // optional, after chart.resize()
    };
  }
});
```

Rules that keep types interchangeable:

- Give every series an `id` and update by merge. Never `setOption(opt, true)`.
- Pass `animation: false` inside `frame`, or the tick fights the tween.
- Round any fractional x before it reaches an axis label or a tooltip.
- Leave the card, the clock, the replay button and the tooltip to the kit. A type that builds
its own DOM breaks the shared look and the tests.

## Verification

`self-test.html` mounts the progressive line at 1.6 s and then a six-stroke line race, and asserts 23 things: registry, shell, canvas, width tracking, mid-run progress, completion, frame count, frame rate, tooltip arming, ink on the canvas, replay, resize, and for the race the six heads, the label band and the year badge. Open it in a browser and read the block at the foot, or read `window.__selfTest` from the console.

Run it after any change to `chart-kit.js`. A type is not done until the self test passes with the type mounted.

## Line race type

`types/line-race.js` draws several named strokes on one clock, each carrying its name and current value at the head, with a single year counter. Use it when the story is the gap opening or closing between entities, not the shape of one series.

```js
data: [{name: 'Africa', color: '#d35079', points: [[1950, 6.436], ...]}, ...]
options: {x: {min, max, step}, y: {min, max, step}, value: {prefix, suffix, decimals},
          emphasis: 'Africa'}
```

The names live in a reserved band on the right of the plot, so no stroke runs under its own label; two entities with the same value are pushed apart in pixel space instead of printing on top of each other. Data must share one x grid; the shortest series sets the clock.

## Files

| Path | What |
|---|---|
| `chart-kit.js` | tokens, axes, tooltip, shell, clock, registry, mount |
| `chart-kit.css` | page, figure card, control and badge styles, breakpoints |
| `types/progressive-line.js` | the first type: line that draws itself, head readout |
| `types/line-race.js` | many named strokes, head labels, year counter |
| `data/transmission-investment.js` | generated data, 1,401 dense points |
| `data/fertility-continents.js` | six continents, UN WPP 2024 via OWID, 1950 to 2023 |
| `data/prep_fertility.py` | refetches the OWID CSV, writes the JS and the sealed figure |
| `examples/` | worked figures: German plant vintage from Luminus, with its prep script |
| `examples/line-race.html` | the race, on the fertility data |
| `examples/build_line_race.py` | single-file build of the race |
| `gen_data.py` | regenerates that data file from the yearly series |
| `index.html` | working example, the transmission figure |
| `self-test.html` | 23 assertions over the kit and both mounted types |
| `build.py` | inlines everything into `dist/` for delivery |

## Conventions

- Figtree, vendored. No CDN at runtime.
- Blue `#0073AB`, ink `#0f172a`, muted `#64748b`, gridline `#e2e8f0`.
- Units in the unit line, never in an axis name.
- One readout per chart. A second floating badge duplicates the head and reads as a stray tooltip.

## Licence

This is a personal project, published for anyone to use under the MIT licence in LICENSE. The software is provided as is, without warranty and without liability, as set out there.
