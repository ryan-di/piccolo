# Piccolo

Write a diagram as compact Piccolo lines (.pic) or XML and render it locally to SVG or PNG. Piccolo supports nested layouts, free placement, anchors, routed arrows and custom SVG paths. Keep the source to edit the drawing later.

![A returns flowchart rendered with Piccolo's board preset](assets/flow.png)

The [flowchart source](skills/piccolo/examples/flow.xml) uses a row for the main path and a relative anchor for the repair branch. The [trail map](skills/piccolo/examples/trail.xml) positions labels on individual line vertices.

## Run the CLI

Use Python 3.10 or newer. From the repository root, change to the skill directory. If you extracted the standalone skill, start in the directory containing `SKILL.md` and skip the first command.

```sh
cd skills/piccolo
python3 scripts/draw.py examples/parcel.pic parcel.svg
python3 scripts/draw.py examples/flow.xml flow.svg board
python3 scripts/draw.py examples/trail.xml trail.svg pen
```

SVG needs only Python’s standard library. For PNG, use a virtual environment and add the optional rasterizer.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install resvg-py==0.6.0
python scripts/draw.py examples/parcel.pic parcel.png
```

On Windows, use `py -3` in place of `python3` and activate with `.venv\Scripts\Activate.ps1` in PowerShell. Keep virtual environments out of any skill or plugin you distribute.

The output filename sets the format. Choose a fresh output path for draw.py. The optional final argument selects the style.

| Style | Appearance |
| --- | --- |
| `board2` | Default in draw.py. Hand-drawn strokes, measured Patrick Hand outlines and improved spacing. |
| `boardwide` | Wider Architects Daughter lettering with measured advances. |
| `clean` | Precise geometry and system text. |
| `pen` | Paired curves, light hatching and handwritten labels. |
| `board` | Variable-width strokes, open arrowheads and solid fills. No automatic grid. |

## Install as a skill

**Codex.** Copy the complete [skill directory](skills/piccolo/) to `~/.agents/skills/piccolo` for one user, or to `.agents/skills/piccolo` in a project. Confirm that `SKILL.md` sits directly inside that folder. Use `/skills` to find it or type `$piccolo` in a prompt. See [OpenAI’s skill guide](https://learn.chatgpt.com/docs/build-skills).

**ChatGPT.** Where enabled, open Skills, choose Add and upload the standalone skill ZIP. Alternatively, use the skills-only plugin ZIP with Add ZIP file under Plugins on the web. Choose one method to avoid duplicate listings. Select Piccolo with `@`. File execution requires a session with Python access. Availability depends on account and workspace settings. See [Skills in ChatGPT](https://help.openai.com/en/articles/20001066-skills-in-chatgpt) and [Plugins in ChatGPT](https://help.openai.com/en/articles/20001256-plugins-in-chatgpt).

Try asking “Draw the steps from order to delivery with a branch for backorders. Use board style and return both the XML and the SVG.”

To package the standalone skill, ZIP the `piccolo` folder under `skills/`. For a [portable plugin](https://developers.openai.com/plugins/build/plugins), ZIP `plugin.json`, `assets/icon.svg` and `skills/piccolo/` at their repository-relative paths. Include only the listed files and the skill’s contents. Rendering runs locally and needs no MCP server, API key or browser.

## Author Piccolo lines

```text
720x380
b32 24,18:Review flow
=step box 168x68 blue r14
step.a 150,170c:Draft
step.b 400,170c green:Review
a:a.e b.w
```

Follow the [short skill guide](skills/piccolo/SKILL.md) and [full reference](skills/piccolo/REFERENCE.md). The .pic notation supports reusable styles, anchored positions, flow groups and manual routes. Use side centers for single arrivals and side-relative pins such as `node.w30` and `node.w70` for multiple arrivals on a box. The default board2 rendering has improved lettering and tracking.

### Wrap a label and reflow the diagram

Use `wrap280` for a fixed 280px width including padding. Edit the first label or change its width in [this example](skills/piccolo/examples/wrap.pic). The column grows with the text and the arrow follows both boxes.

```text
col pad24 gap40 f22 +fff align=center
b30:Order review
box.check wrap280 blue pad14:Check the delivery address and confirm the shipping date
box.send wrap280 green pad14:Send confirmation
a:check.s send.n
```

Run `python3 scripts/draw.py examples/wrap.pic review.svg` from the skill directory. Wrapping is optional on `t`, `b` and `box` in board2 and boardwide. Use `|` for a forced break. Keep a fixed toolbar outside the flow and set a height on the column above it to get overflow warnings.

## Author XML

```xml
<row pad="24" gap="64" bg="fff">
  <def name="stage" as="box" bg="d6f4ec" r="10" pad="14"/>
  <stage id="a">Draft</stage>
  <stage id="b">Review</stage>
  <a>a.e b.w</a>
</row>
```

The arrow runs from the east edge of Draft to the west edge of Review. Use [the XML reference](skills/piccolo/XML.md) for pins, size rules and shared styles. The original `scripts/piccolo.py` CLI and its clean default remain available. Omit the root background for transparency. Break long lines with `|` and inspect the result at the intended size. Bundled font presets measure glyphs; fallback fonts use estimates. Height and width warnings do not automatically resize the drawing. Routes use your points and do not avoid obstacles automatically.

The sketch styles draw common Latin letters as reusable outlines and retain invisible source text in SVG. Unsupported lines and clean labels use system fonts. Results can vary with available fonts and rasterizer versions. Review untrusted input before rendering. Piccolo rejects declarations, DTDs and oversized canvases, and accepts up to 256 KiB of UTF-8 XML.

## Check the installation

From the skill directory run `python3 scripts/test.py`, `python3 scripts/test_lines.py`, `python3 scripts/test_height.py` and `python3 scripts/test_wrap.py`. With the PNG dependency available, run `python scripts/test.py --png` to also check PNG rendering. Invalid path data fails before export; multiline overflow produces diagnostics. See [CHANGELOG.md](CHANGELOG.md) for release notes.

## Third-party notices

- Piccolo Pen contains modified outlines from [Patrick Hand](https://github.com/google/fonts/tree/main/ofl/patrickhand) under the [SIL Open Font License 1.1](skills/piccolo/assets/pen-OFL.txt).
- Piccolo Board contains modified outlines from [Architects Daughter](https://github.com/google/fonts/tree/main/ofl/architectsdaughter) under the [SIL Open Font License 1.1](skills/piccolo/assets/board-OFL.txt).
- Both subsets use compressed vector paths with rounded coordinates, a reduced character set and added directional arrows. The font notices accompany the assets and are also embedded in sketch SVGs.
- The optional [resvg-py 0.6.0](https://pypi.org/project/resvg-py/0.6.0/) package declares the MIT license. Install it separately for PNG. Python is also provided separately under its [own license](https://docs.python.org/3/license.html).

These notices cover the named components only. This distribution includes no separate software license for Piccolo’s original code.
