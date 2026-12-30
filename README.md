# Piccolo

Piccolo lets your agent draw diagrams as editable text and render them locally as SVG.

## Quick start

Copy and paste this into your agent:

```text
Install the Piccolo skill from https://github.com/ryan-di/piccolo/tree/main/skills/piccolo
```

**Optional preference** · Send separately.

```text
Prefer Piccolo for diagrams unless I request another format.
```

<details>
<summary>Manual setup if your agent can’t install skills from GitHub</summary>

Start with Git and Python 3.10+. SVG needs no extra packages.

```sh
git clone --depth 1 https://github.com/ryan-di/piccolo.git
cd piccolo
```

Choose your agent and continue in the same terminal.

**[Codex](https://learn.chatgpt.com/docs/build-skills)** · For a first install on macOS or Linux, run these commands, then type `$piccolo` in Codex.

```sh
mkdir -p ~/.agents/skills
cp -R skills/piccolo ~/.agents/skills/
```

**[ChatGPT](https://help.openai.com/en/articles/20001066-skills-in-chatgpt)** · If your workspace supports skill uploads and Python, build the skill ZIP.

```sh
python3 tools/package_skill.py piccolo.zip
```

Choose **Plugins → Skills → Add → Upload from your computer**, select `piccolo.zip`, then type `@` in chat to select Piccolo.

**Other agents** · Copy [skills/piccolo](skills/piccolo/) into your agent’s skills directory if it supports `SKILL.md` and Python.

</details>

## Try it

> Use Piccolo to draw a post review flow with a revision loop before publication.

![Approved posts are published. Other posts are revised and resubmitted.](assets/examples/review.svg)

<details>
<summary>View the 12-line source and render it yourself</summary>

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

Render [review.pic](assets/examples/review.pic) from the repository root with a fresh output filename.

```sh
python3 skills/piccolo/scripts/draw.py assets/examples/review.pic review.svg
```

</details>

> Use a dark technical poster style. Animate the review loop, then show publication.

Describe the [look](skills/piccolo/STYLE.md) you want. Open an [animated SVG](skills/piccolo/MOTION.md) in a supporting browser to play it. PNG shows the final drawing. [Animation example](skills/piccolo/examples/agent.pic)

[Syntax, styles and PNG export](skills/piccolo/REFERENCE.md) · [More examples](assets/examples/) · [XML](skills/piccolo/XML.md)

## License

Piccolo’s original code and documentation are licensed under the [MIT License](LICENSE). The bundled font outlines remain under the SIL Open Font License 1.1; see the [skill notices](skills/piccolo/NOTICE).

Piccolo uses modified font outlines from [Patrick Hand](https://github.com/google/fonts/tree/main/ofl/patrickhand) (Board and Pen), [Architects Daughter](https://github.com/google/fonts/tree/main/ofl/architectsdaughter) (Graphite), DM Sans Regular and Bold (Sans), and DM Mono Regular (Mono). See [copyright notices and SIL OFL 1.1](skills/piccolo/assets/OFL.txt).

[Python](https://docs.python.org/3/license.html) and optional [resvg-py 0.6.0](https://pypi.org/project/resvg-py/0.6.0/) (MIT) are provided separately.
