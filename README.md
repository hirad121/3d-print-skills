# 3d-print-skills
**Stop repeating failed 3D prints.** Two small skills for AI agents:

| Skill | What it makes the agent do |
|---|---|
| [3d-print-flow](skills/3d-print-flow/SKILL.md) | Ask first, check the model and the sliced file, test the risky part small, and say what is proven and what is a guess |
| [project-notes](skills/project-notes/SKILL.md) | Write each result and mistake down, so the next chat does not start from zero |

They do not design models or control your printer. Use them next to the CAD or slicer tools you already like. For FDM printers; examples use Bambu Studio.

Included: [check_model.py](skills/3d-print-flow/scripts/check_model.py) checks an STL or 3MF for bed fit with brim, holes in the mesh, overhangs and bed contact. Python 3.9+, no installs, no network.

## Install
First make a **private** GitHub repo for your prints and open it on your computer. Then pick one:

**Codex, Claude Code, Cursor and others** (needs Node.js), in that private repo's folder:
```
npx skills add hirad121/3d-print-skills
```
**Claude Code, as a plugin:**
```
/plugin marketplace add hirad121/3d-print-skills
/plugin install 3d-print-skills@3d-print-skills
```
**ChatGPT or another chat without skills:** upload both `SKILL.md` files, `design.md`, `settings.md` and `failures.md` to your chat project, and tell it to follow them.

Then say: *"Set up the 3D printing notes in my private project repo."*

## Public rules repo and private project repo
| Name | What it is | Your agent may |
|---|---|---|
| **public rules repo** | this repo | only read it |
| **private project repo** | your own private repo: models, photos, settings, notes | read it and save work there |

Never put your models, photos or notes in the public rules repo, issues included.

## What to expect
The value builds over weeks, not in one prompt. Each print adds its result, settings and mistakes to your notes, and the next chat reads them before it gives advice. The first answer may look much like any other agent's answer.

This works only if results are recorded, failures included.

## Safety
- Read any skill or script before you use it, this one included.
- The person starts every print and stays near the first layers. These rules lower risk; they do not guarantee a print.
- In your private project repo the agent may merge its own reviewed changes when all checks pass. To be asked first, write that in the `AGENTS.md` there.
- Guide values are starting points. Your spool label, printer manual and test prints win.

## How this was made
The lessons come from real work with a Bambu Lab A1. General guide values come from published sources and are marked as such. The text and code were written with the help of AI, under the direction of the owner.

License: [MIT](LICENSE).
