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

## Move the artwork

Draw the final state first. Add keyframes with `!pose time id [dx,dy [degrees [scale [opacity]]]]`. A bare ID resets to the drawing. Each pose is absolute relative to the original, with defaults 0,0 0 1 1. Use at most three decimal places. Ease smoothly between poses. Start at rest unless keyed at 0. Repeat a pose to hold. End each track explicitly at rest. Keep times increasing by at least .2s per ID.

    !pose 0 reply -170,-50 -12 .8 0
    !pose .6 reply -170,-50
    !pose 1.5 reply

Scale (.01–8) and turn clockwise (±1440°) around the resolved layout center. Then shift right/down (±16384px) in parent axes. Opacity is 0–1. Group children, labels and inner poses move together. For a hinge, center a sized group there and draw off-center inside it. Pins resolve once. Moving a node never reroutes a connector. Outside connectors stay fixed. Include them in the moving group or draw them after landing.

`!draw start duration id ...` traces solid arrows and lines once, with heads appearing in the last tenth. Set line=sketch or line=mono on board lines. For curves target a named g containing only unfilled solid paths, one contour each, traced together. Wait for drawing and enclosing poses to finish before flow or focus.

For example, put this group in the drawing, then add `!draw 1 .8 arc` to the timeline.

    g.arc 30,40 150x50
     path ~364872,3:M0 46Q75 -30 150 46

Use `!flow 1 2 rail>car` to send an existing object or group instead of a dot. Draw a static line ending at the object's final center, e.g. `l.rail:50,80 220,80 220,200` and `box.car 220,200c 74x40 blue:Car`. It waits at the start, moves upright and stays at the end. One trip per object. Keep the route and traveler separate, without poses inside or around either one.

All times are in seconds from the start of each pass, with up to three decimal places. Cues last at least 0.2s and must finish within the pass. Place cues at the left margin. List IDs together for parallel action except on !pose. Finish revealing the target and its parents before highlighting it. Avoid overlapping cues for the same effect on one target. Count each pose or cue target toward a limit of 128. Leave time to read the final state.

Open the standalone SVG in a browser that supports CSS motion paths. Prefer one play. Reload to replay, or let the host provide playback controls. Reduced motion, missing CSS support and PNG export show the complete drawing without transient marks. Attachment previews can be static. No script or network is needed. This prototype supports .pic timelines with all presets except pencil. XML and pencil drawings still render statically.
