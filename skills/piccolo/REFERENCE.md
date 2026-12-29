# Piccolo reference

Piccolo runs locally without registration or a server. Run from the skill directory. Keep the .pic or XML source for edits.

```sh
python3 scripts/draw.py examples/parcel.pic parcel.svg
python3 scripts/draw.py examples/parcel.pic parcel.png
python3 scripts/draw.py examples/parcel.pic loose.svg boardwide
python3 scripts/draw.py examples/flow.xml legacy.svg board
python3 scripts/draw.py examples/wrap.pic wrap.svg
```

Use Python 3.10+ and a fresh destination file. PNG additionally requires resvg-py 0.6.0. For legacy XML, scripts/piccolo.py preserves the old interface and clean default. See XML.md for the full XML reference. draw.py reads either notation and defaults to board2 for both.

## Curated presets

Append a single lowercase name to the CLI command, for example `python3 scripts/draw.py examples/wrap.pic note.png editorial`. Skip the name for board2. Use the same source to try different finishes. Fonts change line breaks and group sizes. Check labels, spacing and routes after switching.

| Name | Appearance and usage |
| --- | --- |
| `graphite` | White paper, paired pencil strokes, light hatching and handwritten lettering. Colors become gray. Use text or symbols as well as color. |
| `wash` | Muted watercolor with pooled pigments and pencil outlines. Also accepts `watercolor`. Try a closed filled path behind the linework, such as `path +9cc3be ~none fade=s:M30 40Q95 5 170 48L150 133H40Z`. |
| `editorial` | Ivory paper, fine rules, charcoal and sage. Use `b` at 28px or larger for serif display headings and smaller bold text for emphasis. Keep margins generous. |
| `blueprint` | Blue-white paper, precise square geometry, open arrows and monospaced annotations. Allow extra width for labels. |
| `modern` | White canvas, sans lettering, rounded themed boxes and muted fills. Useful for products and wireframes. |

A short size header picks the preset paper. An explicit group root keeps its supplied background or stays transparent. Named themes adapt to the preset. For editorial, blueprint and modern, explicit RGB colors take priority when written after the theme. Graphite and wash reinterpret colors. Some sketch styles add outlines even to filled shapes with `~none`. A filled path with `~none` avoids that outline.

Wash and pencil accept `fade=n`, `fade=s`, `fade=e` or `fade=w` on a filled path. The pigment fades toward the specified edge of the path bounds. The outline stays visible. Remove this option when using the other styles. The graphite and wash filters use no remote assets. Viewers can differ in filter support. Use the PNG export for a fixed rasterization.

## Colored pencil

Use `python3 scripts/draw.py scene.pic drawing.png pencil`. A short size header gives warm paper. Ordinary shapes, wrapping, arrowheads and routes retain board2 coordinates. Paths also get pressure, taper and broken fibers. The SVG contains groups of editable vector marks and retains each centerline as `data-curve`. Edit the .pic for reproducible changes. A seeded SVG grain filter needs viewer support. No bitmap or font download is involved.

    300x200
    =ink path ~373235,6
    path +eda466 ~none shade=68:M41 107Q94 19 236 64L224 139Q94 169 41 107Z
    ink p=181:M38 113Q87 16 242 65
    ink p=360:M229 87Q240 160 108 142
    path ~97745a,1.6:M84 122L95 141M94 118L104 134

Use a few long curves for the pose. Block in color first, then draw selective open contours. A light second attempt slightly off the first can suggest a hand seeking the line. Let posture, asymmetry, eye direction and the empty space between figures tell the story. Use named groups to move parts. Text uses board2 lettering. Draw custom hand lettering as paths only when needed.

Pencil-only options are optional on `path`. Place them before the colon.

- `p=291` samples pressure along each subpath's length. Use 2–12 digits. 0 lifts, 5 is nominal width and 9 pushes hard. Use consecutive zeros for a gap. Use an undashed, visible stroke. Without this option variations are automatic.
- `shade=65` sets the fill's main stroke direction clockwise from horizontal. Use integer degrees from -180 to 180, or `shade=flat` for solid highlights and eyes. Fills can spill a few pixels. Keep small details apart. Directional fade and flat shading cannot be combined.
- For quick drafting, use fewer paths and reuse aliases. High-detail scenes generate large SVGs. A page can use up to 180,000 curve samples and 120,000 shading strokes. Simplify long curves or shade fewer regions if needed.

## Lines

First put a size such as 800x600 on its own line. This is a g group on the preset paper with a 22px font. Alternatively use an explicit g, row or col root with options. First-level children start at column zero. Indent nested children with spaces below a group. Blank lines are ignored. There is no comment syntax.

Start each node with a type. Except on path nodes and definitions, append an optional unique ID after a period. Start the ID with a letter or underscore. Space-separated options come before the first colon. The rest of the line is literal, including subsequent colons, quotation marks, & and <. No XML escaping is required for .pic. Leading and trailing spaces are trimmed. A vertical bar breaks a text line and cannot be printed as a literal bar. Use manual breaks alone or combine them with wrapping. Omit the colon on nodes with no content.

```
800x600
b36 30,24:Release plan
=stage box 160x68 blue r12
stage.a 140,220c:Check A & B
stage.b 570,220c green:Deploy
a.edge via=x:a.e b.w
t20 @a.s/0,20/n:Needs review
t20 @b.s/0,20/n:Result: ready
```

Use t and b for text and bold text. Append integer sizes to those two commands or set f20. Shapes box, d and o center a label. A position like 130,80 uses the top left of the object relative to the parent’s padded origin. Add c for its center or a compass pin such as nw or s. Use @a.e/14,0/w for the west edge at a 14px offset from an earlier node’s east edge. Set size with 140x60. A dash hugs content and a star fills remaining space. In row or col, omit the position for automatically flowing children. Use gap12, pad8 and align=center, start or end. Explicitly placed children and marks skip flow.

Use l for polylines and a for arrows. Enter at least two points after the colon. Separate x and y with a comma and points with spaces. Write `l:76,270 184,242`. Bare numbers like `l:76 270 184 242` fail. You can mix coordinates with earlier IDs, pins and zero-based vertices such as edge.p1. Add bends explicitly or use via=x or via=y with two endpoints for a midpoint route. Route manually around labels and borders.

Aim at side centers (`node.w`, `node.e`, `node.n`, `node.s`). For two arrivals on a box, use separate pins in approach order.

```
460x240
box.web 20,40 140x48 blue:Online store
box.app 20,152 140x48 blue:Mobile app
box.check 270,76 160x88 green:Validate
a via=x:web.e check.w30
a via=x:app.e check.w70
```

On `a` and `l`, append an integer from 25 to 75 to a side. Percentages run top to bottom on west/east and left to right on north/south. They follow the final bounding rectangle after layout. Use plain side centers for diamonds and ellipses. For three arrivals on a tall box, try `w25`, `w`, `w75`. Check tip spacing at export size. If crowded, enlarge the side or use another side. Repeated pins share a logical target. If midpoint bends overlap, use direct lines or distinct bends. Later nodes paint on top.

Use named sides such as `a:send.e review.w30` for a small gap at each painted border or fill. With 2px strokes and a perpendicular approach, each end retreats 4.5px from its pin, usually leaving 2–3 clear pixels. Thick strokes and oblique approaches need more room. Corner pins use the approach direction. Bends and logical vertices such as `edge.p0` stay fixed.

Each end uses at most 45% of its first nonzero leg, or 25% each when both ends share one leg. Leave a longer, straighter approach if warned. Very short arrows can still be hard to read. Piccolo does not reroute a line that crosses a shape. Use coordinates for exact contact. Centers, unpainted layout bounds, line vertices, plain lines and free paths keep their exact positions.

`a` has one head at the end, chosen by the preset. Board, board2, boardwide and wash use a light sketch stroke and open V, pen and graphite use curved open arms, and blueprint uses an angular open head. Clean, pencil and editorial use filled triangles. Modern uses a notched dart. Use `l` for no head. Other markers need separate shapes or paths.

Choose a connector treatment on `a` or `l`. Omit it for the preset default. `line=sketch` adds one bowed arc per leg and unequal arms. Allow up to 5px for the curve between pins. `line=mono` draws straight runs and a symmetric V. Both keep a light, steady weight and use open arrowheads on `a` only. They override the preset's marker shape, leaving other objects alone. `l` has no head or automatic gap. Use a definition to repeat a choice.

```
400x220
box.x 24,40 110x128 blue:Input
box.y 256,40 120x128 green:Output
=link a line=mono
link:x.e30 y.w30
link line=sketch:x.e70 y.w70
l line=mono ~789,2,6:24,193 376,193
```

Use path for SVG path data starting with M or m. Each number must be finite and within ±100000. Use one comma or whitespace between coordinates, or compact SVG forms such as `M1e1 20l30-5`. Arc flags are single digits 0 or 1. An extra comma like `path:M10,,15L80 15` is invalid. A path may be translated but cannot have its own ID. Replace `path.wave` with a sized named group and indent the path inside it. Anchors follow the group rectangle.

```
320x140
g.wave 20,40 100x60
  path ~257,3:M0 30Q50 0 100 30
box.end 210,45 90x50 green:Done
a:wave.e end.w
```

On invalid input the CLI reports the source line for path and point errors and exits nonzero before writing a file. Check the exit code and inspect the exported image. An empty canvas, invisible marks or geometry entirely outside the frame can intentionally produce a blank image.

Use the blue, green, orange, red, purple, gray and dark themes, then override with +hex for fill, #hex for ink, ~hex for stroke, ~hex,3 for a 3px stroke and ~hex,3,6 to dash it. Accepts 3 or 6 RGB digits. Use ~none to omit an explicit pen. Sketch painting may still outline a filled shape. Set r12 for corner radius. When recoloring a reusable box with a theme, repeat its radius on the instance to avoid the preset’s theme radius. Themes affect ink for text, stroke for marks and fill, stroke and ink for shapes. Define =name type options to reuse a style and dimensions. Use distinct names that do not shadow built-ins or size suffixes. Generic XML attribute options like s=80 and pen=222/2/4 are accepted, with slash in place of spaces. Unknown commands and unsupported keys are errors. Output is limited to 8192px per side and 16 MP. Keep input within 256 KiB, 4096 nodes and 48 levels.

## Optional wrapping

```text
500x380
col 24,24 452x260 gap36
  box.check wrap240 blue pad12:Review the address and check the delivery date
  box.send wrap240 green pad12:Send confirmation
a:check.s send.n
t20 24,324:Order history
```

- Use `wrap240` (or `wrap=240`) on `t`, `b` or `box` with board2, boardwide or any of the five curated presets. The outer width is an integer from 1 to 8192 without leading zeros. It must exceed twice the padding. Height follows the measured lines and padding. Omit all other sizes, including inherited `s`, `WxH` and fill stars. A reusable style can supply the wrap width and an instance can override it.
- Piccolo fits as many words as possible per line using the bundled font’s advances and tracking. Only ordinary spaces allow soft breaks. Spaces within a line are preserved. Spaces at breaks are dropped. A `|` forces a new line. Blank lines count, including one for an empty label. Leave side padding for letters that overhang their advances.
- Overlong words stay intact with a warning. If a paragraph between forced breaks needs a system font, Piccolo warns and leaves that paragraph unwrapped. For either case, widen the label or add manual breaks and inspect the output. A wrapped label taller than 8192px is rejected.
- Rows and columns measure flowing children before positioning them. An edited label can change its row’s height, move siblings and shift later anchors. Absolute coordinates stay relative to the padded parent. Arrows follow their named endpoints. Explicit bends stay where you placed them.
- A fixed frame stays fixed. Set a column height above a footer, as in the example, to get a flow overflow warning. Unbounded flow can collide with fixed items silently. Piccolo does not move overlays, clip excess text to a box or route around obstacles.

## Lettering and portability

board2 uses the existing Piccolo Pen subset of Patrick Hand with Board strokes. boardwide widens the existing Piccolo Board subset of Architects Daughter. Both apply tracking, increased weight at small sizes, measured advances and 1.54em leading for multiline labels. board, pen and clean retain their old behavior. Choice of font is optional through the preset. The subset copyright notices and SIL OFL 1.1 terms are in assets/OFL.txt and are embedded for the bundled faces in the SVG. No external fonts are required for covered characters.

Editorial and modern use Piccolo Sans outlines derived from DM Sans Regular and Bold. Editorial headings use Piccolo Serif derived from Cormorant Garamond Regular. Blueprint uses Piccolo Mono derived from DM Mono Regular. These are compact, modified Latin subsets. Letter placement uses glyph advances and tracking without pair kerning or complex shaping. Graphite uses the boardwide lettering and wash uses board2.

Inspect text in the final file at viewing size. Fully covered labels use fixed outlines, with invisible source text for reference. Unsupported characters can switch an entire line to local system fonts. The new styles warn about this. Mixed scripts can render differently or lack glyphs on a different computer. Verify those lines locally before sharing. For multiline labels, height warnings include padding and the resolved line positions. The five curated presets, pencil, board2, boardwide, board and pen measure bundled glyph ink. Clean and fallback system fonts use an estimate. Increase the box height or reduce font size. These warnings do not change layout. They do not detect every collision. Leave generous side margins, route around labels and keep captions away from reference lines. Treat source files as local trusted inputs. For freeform art, use explicit paths and check the result manually.
