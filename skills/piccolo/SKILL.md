---
name: piccolo
description: Draw or edit diagrams, charts and wireframes locally as short Piccolo lines or XML.
---

Write UTF-8 .pic, one command per line. First line WIDTHxHEIGHT (white, 22px ink), then unindented commands. Example:

    800x600
    b38 40,18:Build flow
    =job box 140x64 blue
    job.a 140,176c:Plan
    job.b 410,176c green:Build
    a blue:a.e b.w
    t20 270,150c:ready
    l ~789,2,6:20,250 760,250
    path +ffeacc ~902:M20 280 L80 300 L20 320 Z

t text, b bold, optional size suffix. box rectangle, d diamond, o ellipse. Optional .id. x,y top left, append c to center or compass pin n s w e nw ne sw se. WidthxHeight. On t, b or box use wrap240 instead for 240px outer width and auto height (board2/boardwide). Shapes center labels. r12 radius, f24 size. Text after first colon is literal (no quotes, | breaks line). path:SVG commands starting M. Never path.id. For anchors indent path under a sized g.id. For a arrow or l line use comma pairs or earlier id.pin, e.g. a:x.e 80,40 y.n. Favor side centers. Split box arrivals at y.w30 and y.w70 (% down w/e, across n/s). Route around labels. Omit colon without content.
Use themes blue green orange red purple gray dark for shapes, text or strokes. Override +hex fill, #hex text, ~hex,width,dash stroke (width and dash optional, ~none disables). Reuse =name definitions. Indent only inside row col g groups. gap12 pad8. Omit positions for flowing row/col children. Keep labels clear of every line and border. Prefer 20px+ and ample side padding.
Save source. Run python3 scripts/draw.py input.pic new.png or new.svg. SVG needs Python 3.10+, PNG also resvg-py==0.6.0. Default board2. Legacy XML CLI scripts/piccolo.py defaults to clean. More in REFERENCE.md.
