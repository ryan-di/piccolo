---
name: piccolo
description: Draw or edit diagrams, illustrations, charts and wireframes locally as compact Piccolo lines or XML.
---

UTF-8 .pic starts with WIDTHxHEIGHT. One command per line. Indent only in groups.

    800x420
    b38 40,18:Build flow
    =job box 160x64 gray
    job.a 60,150:Plan
    job.b 414,150 blue:Build
    a gray:a.e b.w
    t20 314,128c:ready
    l ~789,2,6:40,276 740,276

Use t text, b bold (optional size suffix), box, d diamond or o ellipse. Optional .id. x,y top left, suffix c for center or compass pin (n sw etc). WidthxHeight. On t, b or box use wrap240 instead for 240px outer width and auto height. Text after first colon is literal, | breaks lines. Omit colon if empty.

Themes blue green orange red purple gray dark. Override +hex fill, #hex text, ~hex,width,dash stroke (width and dash optional), ~none off. r12 radius, f24 size. Reuse =name definitions. Group with g. For row/col flow omit child positions. gap12 pad8.

a arrow, l line. Optional line=sketch or line=mono overrides the preset on either. Use comma pairs or earlier id.pin as in a:x.e 280,60 y.n. Use named sides for gaps at both ends. Favor side centers. Split box arrivals at y.w30 and y.w70 (% down w/e, across n/s). Route around labels. Prefer 20px+ and ample padding.

Follow the user's stated or known preferences for palette, background, typography and sketchiness. Match the project where unspecified. Otherwise use restrained neutrals on white. Accent key paths or states. Never assume green branding.

Keep nodes, arrows and meaningful group boundaries. Align peers. Skip decorative boxes and repeated subtitles.

Keep source. Return SVG alone by default. Run `python3 scripts/draw.py input.pic new.svg` (Python 3.10+). Use .png on request or for a preview where SVG can't display inline (resvg-py==0.6.0, 2× by default, `--scale 1` for 1×). Fresh output only. Default board. Or append graphite, blueprint, modern or pencil. Inspect spacing and wrapping.

For presentation or styling requests, use [visual direction](STYLE.md). As needed, see [animated SVG](MOTION.md), [paths and illustration](ART.md), [wireframes](UI.md), [layout and presets](REFERENCE.md) or [XML](XML.md).
