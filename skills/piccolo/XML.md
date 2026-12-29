---
name: piccolo
description: Create or revise flowcharts, architecture diagrams, mobile wireframes, maps and visual explanations in compact XML. Use Piccolo for local SVG or PNG output with clean lines or hand-drawn lettering.
---

# Piccolo

Write a UTF-8 XML tree rooted in `row`, `col` or `g`. Omit declarations, DTDs and comments. Save the XML with the rendered file for later edits. Use a new output path. Run from the skill directory with paths to the user's working folder.

```sh
python3 scripts/draw.py input.xml out.svg
python3 scripts/piccolo.py input.xml clean.svg
python3 scripts/piccolo.py examples/flow.xml sketch.svg pen
```

Use Python 3.10+ alone for SVG. PNG requires `resvg-py==0.6.0`. If unavailable, supply the SVG and explain the PNG dependency. Choose a style for either format. PNG renders at 2× by default. Append `--scale 1` after the optional style for 1×. SVG stays at the source size. Both canvas and PNG must fit 8192px per side and 16 MP.

- `clean` (default in `piccolo.py`) uses regular text and precise strokes.
- `pen` adds warm fills, light hatching and paired strokes.
- `board` (default in `draw.py`) uses measured Patrick Hand lettering, solid fills and bowed arrows with open tips. It preserves the canvas color without adding a grid. Omit the root fill for transparency or use `bg="fff"` for white.

See [curated presets](REFERENCE.md#curated-presets) for `graphite`, `blueprint` and `modern`. Select the style on the command line. XML keeps the authored root background. For blueprint use `bg="f3f8fc"`. Pencil accepts `fade="s"` (or n/e/w) on a filled path. In [colored pencil](REFERENCE.md#colored-pencil), paths also accept pressure digits like `p="191"` and fill controls such as `shade="75"` or `shade="flat"`.

The sketch styles can add outlines to solid shapes. They preserve line vertices and authored paths. Piccolo Pen and Piccolo Board are modified Latin subsets of Patrick Hand and Architects Daughter under the OFL. The sketch SVG uses vector letters with invisible source text. Edit the XML. Clean text and lines outside the subsets use system fonts. Inspect at viewing size. Check labels, bends and contrast. Leave padding for ink and descenders.

```xml
<row pad="24" gap="64" bg="fff">
  <def name="job" as="box" bg="d6f4ec" r="9" pad="14"/>
  <job id="a">Draft</job><job id="b">Review</job>
  <a>a.e b.w</a>
</row>
```

- Nest `row`, `col` for flow or `g` for a free canvas. Set `s="390 844"` (width height, pixels), `s="80"` for width only. Use `-` to hug (default) and `*` to fill. Share remaining flow space equally among stars, e.g. `<g s="* 0"/>` in a row. Give free canvases explicit sizes. Set `gap`, uniform `pad`, cross-axis `align="start|center|end"` (row center, col start).
- Use `t` for text, `b` bold, `box` rectangle, `o` ellipse, `d` diamond. Shapes can contain centered labels. Use `|` for manual line breaks, escape `&` and `<` as `&amp;` and `&lt;` in XML. For optional wrapping on `t`, `b` or `box` with board, pencil or any curated preset, omit `s` and set `wrap="240"` for a 240px outer width and automatic height. See [wrapping](REFERENCE.md#optional-wrapping) for flow rules and limits. Text aligns start by default, or set `align`. Inherit `fs="18" ink="17283e"` through groups. Allow spare width for font variation.
- Use `bg="fff"` for fill, `pen="235276 2 6"` for stroke with optional width and dash length. Colors are RGB hex with optional # or `none`. Shapes and paths default to 2px ink strokes, groups to none. Set `pen="none"` for solid shapes, `r` for rounded rectangles or groups. Define reusable tags with `def`. Base them on built-ins or earlier definitions. Override attributes locally.
- Place overlays with `at="20,50"` relative to the parent’s padded origin. Or use `at="id.e 8,0 w"` to put the west point 8px beyond an earlier object's east edge. Offset and own pin optional, e.g. `at="240,50 c"`. Target defaults to c, pin to nw. Use nw n ne w c e sw s se. Overlays and marks skip flow and hug. Later paints on top.
- Draw polylines `<l id="road">0,90 100,60 200,80</l>` or arrows `<a>node.s road.p1</a>`. Mix points, earlier IDs and zero-based line vertices. Add bends inline or use `via="x"` or `"y"` for two-endpoint midpoint routing starting horizontally or vertically. For two arrivals on a box, try `<a>web.e check.w30</a>` and `<a>app.e check.w70</a>`. On `a` or `l`, set `line="sketch"` for gentle curves or `line="mono"` for straight runs. Both override the arrowhead with an open V on `a`. Omit the option to keep the preset's treatment. Connector pins accept 25–75 percent down w/e or across n/s on the resolved bounds. Arrows leave space at both named borders [as in .pic](REFERENCE.md#lines). Coordinates and logical vertices remain exact. Route around obstacles yourself. Use `<path> M0 0 Q20 50 60 20 </path>` for local SVG path geometry, translate with `at`. Use a sized group around paths for anchors.

Try [flow](examples/flow.xml) for anchored decisions or [trail](examples/trail.xml) for free geometry. Limit drawings to 256 KiB, 4096 nodes, 48 levels, 8192 px per side and 16 MP. Use unique IDs starting with a letter. Keep diagrams local. Inspect untrusted input before rasterizing.
