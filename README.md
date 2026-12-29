# Piccolo

Piccolo lets you and an agent edit diagrams as text. A `.pic` file is a compact intermediate representation of shapes, labels and connections. A deterministic Python renderer turns it into SVG locally. Change one line, review the diff and render again for a quick preview.

![A submitted post goes to review. Approval leads to publication. Otherwise the author revises and resubmits.](assets/examples/review.svg)

The [review flowchart](assets/examples/review.pic) uses the default `board` preset. The entire drawing takes 12 lines.

```text
800x292
=step box 160x64 gray f26
step.send 114,84c:Submit
d.check 400,84c 206x124 gray +fff f24:Approved?
step.live 686,84c +dce7f3 ~45658a #304f73:Publish
step.edit 400,232c:Revise
a:send.e check.w
a ~45658a:check.e live.w
t22 554,58c #304f73:Yes
a:check.s edit.n
t22 430,172c:No
a:edit.w 114,232 send.s
```

`=step` defines a reusable box. `a:send.e check.w` connects the Submit box’s east edge to the diamond’s west edge. Move a shape and its arrows follow. The bend at `114,232` stays fixed, so check the route after an edit.

## Render your first diagram

SVG needs only the **Python 3.10+** standard library. From the repository root, run the first command to reproduce the flowchart. The second command renders the same source with the `modern` preset.

```sh
python3 skills/piccolo/scripts/draw.py assets/examples/review.pic review.svg
python3 skills/piccolo/scripts/draw.py assets/examples/review.pic typed.svg modern
```

Open the SVG in a browser. Each run needs a fresh output filename. With the standalone skill, save the example above as `review.pic` beside `SKILL.md` and run `python3 scripts/draw.py review.pic review.svg` there.

**Optional PNG.** Install `resvg-py==0.6.0` in your Python environment for tools that need a bitmap. From the repository root, render directly at 2× (1600 × 584 pixels) or use `--scale 1` for the original size.

```sh
python3 skills/piccolo/scripts/draw.py assets/examples/review.pic review.png
python3 skills/piccolo/scripts/draw.py assets/examples/review.pic small.png --scale 1
```

## Use Piccolo with an agent

- **[Codex](https://learn.chatgpt.com/docs/build-skills)** — Copy the complete [skill folder](skills/piccolo/) to `.agents/skills/piccolo` in a project or `~/.agents/skills/piccolo` for your account. Keep `SKILL.md` directly inside `piccolo`.
- **[ChatGPT](https://help.openai.com/en/articles/20001066-skills-in-chatgpt)** — Where skill uploads and Python are available, run `python3 tools/package_skill.py piccolo.zip` from the repository root. In **Plugins → Skills → Add**, upload that ZIP.

> Use Piccolo to draw our publishing workflow. Show where a rejected post goes. Use straight arrows and our project colors. Keep the source and return the SVG.

The skill follows your style instructions first, then project conventions. Without either, it starts with restrained neutrals on white and uses color for key paths or states.

## More examples

![A web editor and a mobile app connect to separate points on one API. Inside the publishing service, the API queues jobs for a worker.](assets/examples/architecture.svg)

**[Service architecture](assets/examples/architecture.pic)** · Two clients enter at `api.w30` and `api.w70`. The `board` preset keeps the sketch lettering while `line=mono` straightens the connectors. Choose `line=sketch` for bowed strokes on individual arrows or lines.

![Publish post dialog with a title field, a visibility selector and separate Save draft and Publish actions.](assets/examples/wireframe.svg)

**[Wireframe](assets/examples/wireframe.pic)** · The `modern` preset gives the form sans serif labels. Each column groups a label with its field. The action buttons sit outside the columns at fixed positions.

## Choose a style

Append one preset after the output filename. Check wrapping and spacing when you change fonts.

| Look | Presets |
| --- | --- |
| Hand drawn | `board` (default), `pen` (light hatching) |
| Pencil | `pencil` (colored), `graphite` (monochrome) |
| Precise | `modern` (sans serif), `blueprint` (monospaced), `clean` (system fonts) |

Start with the [skill guide](skills/piccolo/SKILL.md) or explore [layout and wrapping](skills/piccolo/REFERENCE.md), [wireframes](skills/piccolo/UI.md) and [illustration](skills/piccolo/ART.md). The renderer also reads [XML](skills/piccolo/XML.md). See the [changelog](CHANGELOG.md) for release notes.

## Third-party notices

- Piccolo Pen contains modified outlines from [Patrick Hand](https://github.com/google/fonts/tree/main/ofl/patrickhand) under the [SIL Open Font License 1.1](skills/piccolo/assets/OFL.txt).
- Piccolo Board contains modified outlines from [Architects Daughter](https://github.com/google/fonts/tree/main/ofl/architectsdaughter) under the [SIL Open Font License 1.1](skills/piccolo/assets/OFL.txt).
- Piccolo Sans uses modified outlines from DM Sans Regular and Bold under the [SIL OFL 1.1](skills/piccolo/assets/OFL.txt).
- Piccolo Mono uses modified outlines from DM Mono Regular under the [SIL OFL 1.1](skills/piccolo/assets/OFL.txt).
- The subsets use compressed vector paths with rounded coordinates and reduced character sets. The font notices accompany the assets and are also embedded in sketch SVGs.
- The optional [resvg-py 0.6.0](https://pypi.org/project/resvg-py/0.6.0/) package declares the MIT license. Install it separately for PNG. Python is also provided separately under its [own license](https://docs.python.org/3/license.html).

These notices cover the named components only. This distribution includes no separate software license for Piccolo’s original code.
