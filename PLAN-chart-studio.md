# Chart studio: plan for approval

Standalone app, built on the card-studio template: `~/projects/card-studio`, React 19 and Vite, MIT,
live at electrifysimon.github.io/card-studio. New repo `chart-studio`, same skeleton, one new mode.
The chart and its numbers are sealed; everything around them is edited in the rail.

## Copied across unchanged

| File | What it gives us |
|---|---|
| `components/Stage.tsx` | the card frame at exact pixel size, 1080 wide |
| `components/EChart.tsx` | the echarts wrapper plus anchor resolution, so callouts land on points |
| `lib/timeline.ts`, `lib/anim.ts` | one `t` from 0 to 1 that every element reads; the reveal is already solved |
| `lib/export.ts`, `lib/gif.ts`, `lib/pdf.ts`, `lib/qr.ts` | PNG at true pixel size via snapdom, GIF and WebP via gifenc, PDF via jspdf |
| `lib/theme.ts` | tokens to CSS variables, so accent and ground are one control each |
| `lib/store.ts` | localStorage pattern, new key `figures:v1` |
| `components/ControlRail.tsx` | the rail shell: groups, sliders, swatches, file inputs |
| `styles.css` | card styles, plus a new `.card--figure` block |

## What changes

1. **Content model split in two.** `sealed` holds the id, chart type, series, x and y domains, tick
   steps, value format and a hash. `card` holds kicker, headline, unit line, source, date, byline,
   accent, ground, font, effect, format and callouts. The rail renders `card` only.
2. **One mode, `figure`.** `App.tsx` routes `#figure`. The speaker and carousel families do not come
   along; this app is not card-studio with a tab added.
3. **`lib/figure.ts`.** `loadFigure(json)`, `sha256(series)` through SubtleCrypto, `assertSealed`.
   A mismatch refuses to open the card and names the field that moved.
4. **Data in, never edited.** Drag a `<slug>.figure.json` onto the stage, or pick it in the rail.
   No CSV box, no chart-type picker, no axis controls: those are my side of the contract.
5. **Rail panels:** Content, Type, Colour, Format, Export. Word counters on title and source, live
   overflow and contrast checks, the same guardrails the single-page template has.
6. **Formats:** 4:5, 1:1, 16:9 and 1200x628 for link previews. `DIMS` gains two entries.
7. **Exports:** PNG at 2x, GIF and WebP of the reveal, PDF, copy to clipboard.

## The contract between the two repos

chart-kit writes `figure.json` with `schema: 1`. chart-studio reads it and cannot write it. The kit's
build also inlines the same JSON into the single-file HTML, so the standalone card and the studio
card are the same card. One JSON, two renderers, no drift.

## Phases

| Phase | Work | Time |
|---|---|---|
| 1 | Fork, strip to one mode, render a kit JSON through Stage and EChart | 3 h |
| 2 | `figure.ts`: load, hash, validate, drag and drop | 2 h |
| 3 | Rail panels, counters, live checks, save and reopen | half day |
| 4 | Formats and export parity: PNG 2x, GIF, WebP, PDF | 3 h |
| 5 | Deploy to Pages beside card-studio, same pipeline | 1 h |

Phases 1 to 4 run locally with `npm run dev`. Nothing is deployed until you have used it.

## Decisions I need

1. **Data in:** file drop only, or also a button that pulls the latest figure from the drop folder.
2. **First format:** 16:9 for decks, or keep 4:5 as the default for social.
3. **Look:** keep the dark effect grounds (aurora, mesh, grain), or restrict charts to the plain white
   analytical card and use the effects for speaker cards only.
4. **Outputs:** keep shipping the single-file HTML as well, or make the studio the only deliverable.
