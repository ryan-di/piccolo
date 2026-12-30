# Changelog

## 0.5.0

- Add opt-in SVG animation to .pic drawings. Reveal groups, highlight shapes, trace strokes, move objects along fixed lines or animate their position, rotation, scale and opacity.
- Keep the complete drawing for reduced motion and PNG. XML and the pencil preset remain static.
- Add optional visual direction for presentations, illustrated explanations and screens. Existing presets and default styling stay the same.

## 0.4.2

- Use `board` for the measured Patrick Hand style previously called `board2`. It remains the default in `draw.py` for both .pic and XML, including wrapped labels.
- Remove the older Board rendering and the `boardwide` preset. Replace explicit `board2` or `boardwide` arguments with `board`. Graphite keeps its wider Architects Daughter lettering.

## 0.4.1

- Render PNG at 2× by default. Append `--scale 1` for original dimensions. SVG stays at the authored size.
- Remove the wash (watercolor) and editorial presets. Use pencil for directional fades and modern for sans lettering.
- Use bowed arcs, a steady stroke and an asymmetric open V for board, board2 and boardwide arrows. Other presets and ordinary lines retain their defaults.
- Select `line=sketch` or `line=mono` on an arrow or line, including in named definitions. XML accepts the same options.
- Leave a small gap at each named, painted end of an arrow. The shaft and tip follow the original route. Clearance adjusts for stroke width, angle and available space.
- Keep logical pins, bends, logical vertices, explicit coordinates and non-arrow geometry unchanged. Limit the gap on short approaches and warn when there is too little room.

## 0.4.0

- Add graphite, wash, editorial, blueprint and modern styles with measured wrapping. The default remains board2.
- Add colored pencil with variable pressure, tapered strokes and directional shading. Filled paths in wash and pencil can fade toward a chosen edge.
- Add four outline subsets, compress all six faces losslessly and decode glyphs on demand. Include the five complete font notices in one file.
- Add short illustration and wireframe guides and a reproducible standalone skill builder. The repository retains the test suite. Runtime dependencies are unchanged.

## 0.3.1

- Add centered side-relative connector pins such as `check.w30` and `check.w70`. Percentages 25–75 follow the resolved edge after wrapping and layout. Prefer side centers for single arrivals; use distinct pins in approach order for multiple arrivals. Keep intentional corners and manual routes available.
- Add connection, placement and reflow checks and document the compact syntax. No new dependencies.

## 0.3.0

- Add opt-in `wrap240` for text, bold text and boxes in board2 and boardwide. Set an outer width and let the bundled font determine the height. XML accepts `wrap="240"`.
- Recompute nested rows, columns and attached arrows after text or width edits. Absolute positions stay relative to the parent. Wrapped lines share one sketch seed so line count changes leave unrelated strokes stable.
- Preserve manual breaks and warn about long words, unmeasured system fonts and overflowing layouts. Include a runnable example and regression tests. No new dependencies.

## 0.2.0

- Add compact line-based .pic notation and a single draw.py entry point for .pic and XML.
- Add board2 (default in draw.py) and boardwide presets with measured lettering and improved spacing; retain the previous clean, pen and board styles and XML CLI.
- Validate complete SVG paths and report malformed path data before export.
- Warn when multiline labels exceed their resolved box height, using glyph bounds for bundled fonts and estimates for system fonts.
- Clarify point and anchor syntax, add a concise skill guide and separate references.
- No new runtime dependencies or font assets. Automatic text wrapping and obstacle avoidance are not implemented. Recolored reusable boxes should specify their desired radius.

## 0.1.0

- Initial XML renderer, SVG/PNG output and three drawing styles.
