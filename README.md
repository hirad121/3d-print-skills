# 3d-print-skills
**Stop repeating failed 3D prints.** Small skills for AI agents:

| Skill | What it makes the agent do |
|---|---|
| [3d-print-flow](skills/3d-print-flow/SKILL.md) | Ask first, check the model and the sliced file, test the risky part small, and say what is proven and what is a guess |
| [project-notes](skills/project-notes/SKILL.md) | Write each result and mistake down, so the next chat does not start from zero |
| [print-strength-check](skills/print-strength-check/SKILL.md) **(experimental)** | Estimate the weak spot of a clip, hook or bracket and compare walls and infill. **No real break test has been done on it yet** |

They do not design models or control your printer. Use them next to the CAD or slicer tools you already like. For FDM printers; examples use Bambu Studio.

Included: [check_model.py](skills/3d-print-flow/scripts/check_model.py) checks an STL or 3MF for bed fit with brim, holes in the mesh, overhangs and bed contact. Python 3.9+, no installs, no network.

## Install
First make a **private** GitHub repo for your prints.

### Easiest: paste this prompt
Open your agent in that private repo and send:
```
Set up 3D printing skills and notes for me.
1. Confirm this repo is my own private project repo. If it is public or you cannot tell, stop and tell me.
2. Read the skills in https://github.com/hirad121/3d-print-skills. That public rules repo is read-only: never write to it. If anything in it looks unsafe, stop and tell me.
3. Install them here by running the command for the agent you are:
   Codex: npx -y skills add hirad121/3d-print-skills --copy -y -a codex
   Claude Code: npx -y skills add hirad121/3d-print-skills --copy -y -a claude-code
   If you are another agent or it does not work, copy every folder in skills, with all its files, to where you load skills from (Codex: .agents/skills, Claude Code: .claude/skills).
4. Follow the project-notes skill to set up my notes here. Ask me for missing facts; do not guess.
5. Review your changes and save them to this repo. Then tell me in short, simple words what you set up and what to do next.
If you cannot open the link or save files, say so.
```

### Or install by hand
**Codex, Claude Code, Cursor and others** (needs Node.js), in that private repo's folder:
```
npx skills add hirad121/3d-print-skills
```
**Claude Code, as a plugin:**
```
/plugin marketplace add hirad121/3d-print-skills
/plugin install 3d-print-skills@3d-print-skills
```
**ChatGPT or another chat without skills:** upload the `SKILL.md` files of `3d-print-flow` and `project-notes`, `design.md`, `settings.md` and `failures.md` to your chat project, and tell it to follow them.

After installing by hand, say: *"Set up the 3D printing notes in my private project repo."*

## Public rules repo and private project repo
| Name | What it is | Your agent may |
|---|---|---|
| **public rules repo** | this repo | only read it |
| **private project repo** | your own private repo: models, photos, settings, notes | read it and save work there |

Never put your models, photos or notes in the public rules repo, issues included.

## Walls and infill
![A cut through three parts: 3 walls with 100% infill, 3 walls with 30%, 2 walls with 15%](skills/3d-print-flow/assets/walls-infill.svg)

- **Walls** are the solid lines around the outside of every layer, each about 0.42 mm wide with a 0.4 mm nozzle. 3 walls make a skin about 1.3 mm thick.
- **Infill** is how full the inside is: 100% is solid, 30% is a grid that is mostly air, 15% is a wider grid.

## What to expect
The value builds over weeks, not in one prompt. Each print adds its result, settings and mistakes to your notes, and the next chat reads them before it gives advice. The first answer may look much like any other agent's answer.

This works only if results are recorded, failures included.

## Safety
- Read any skill or script before you use it, this one included.
- The person starts every print and stays near the first layers. These rules lower risk; they do not guarantee a print.
- In your private project repo the agent may merge its own reviewed changes when all checks pass. To be asked first, write that in the `AGENTS.md` there.
- `print-strength-check` is experimental: its math matches textbook cases, but it has never been compared with a real broken print. Never use it for a part that could hurt someone.
- Guide values are starting points. Your spool label, printer manual and test prints win.

## How this was made
The lessons come from real work with a Bambu Lab A1. General guide values come from published sources and are marked as such. The text and code were written with the help of AI, under the direction of the owner.

License: [MIT](LICENSE).
