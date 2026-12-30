# Motion preview

For animated SVG, append a timeline after a .pic drawing. Run the usual command with a fresh .svg destination. For example, save this as relay.pic and run `python3 scripts/draw.py relay.pic relay.svg`.

    600x190
    box.ask 36,58 148x74 blue:Ask
    box.reply 414,58 148x74 gray:Reply
    a.route:ask.e reply.w
    !play 5
    !show 0 .5 ask
    !show .6 .5 route reply
    !flow 1.2 1.5 route
    !focus 2.7 1 reply

- `!play seconds [count [#rrggbb]]` sets one timeline, 1–60 seconds per pass. Use 1–8 plays. Defaults are one play and blue (#2864c2).
- `!show start duration id ...` fades in named objects, including labels and group contents. Objects stay visible. Reveal each object at most once.
- `!focus start duration id ...` temporarily outlines a painted box, ellipse or diamond.
- `!flow start duration id ...` highlights an arrow or line and sends a dot along its painted shaft. Use named connectors, even when their endpoints are coordinates. Leave at least 1px of travel after pin clearance. The dot shrinks on routes shorter than 14px.

All times are in seconds from the start of each pass, with up to three decimal places. Cues last at least 0.2s and must finish within the pass. Place cues at the left margin. List IDs together for parallel action. Finish revealing the target and its parents before highlighting it. Avoid overlapping cues for the same effect on one target. Limit 128 targets across cues. Leave time to read the final state.

Open the standalone SVG in a browser that supports CSS motion paths. Reload to replay. Reduced motion, missing CSS support and PNG export show the complete drawing without transient marks. Attachment previews can be static. No script or network is needed. This prototype supports .pic timelines with all presets except pencil. XML and pencil drawings still render statically.
