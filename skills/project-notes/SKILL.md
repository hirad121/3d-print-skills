---
name: project-notes
description: Gives AI chats a memory that survives - keeps short, honest notes in the person's private project repo so the next chat knows what was done, what failed and what is proven, and uses GitHub safely without wasting Actions minutes. Use when starting or continuing 3D printing or other project work, after a print, test, decision or mistake, when the user asks to save, update or compress notes, or before a commit, pull request or merge.
license: MIT
---
# Project notes
Everything here happens in the person's **private project repo**. The **public rules repo** these skills come from is only read, never changed.

Notes state what is true now, for a reader who has never seen the chat.

## Set up the private project repo (once)
1. Ask for the person's yes and a name.
   - You can create repos: create it as private, for example `gh repo create NAME --private --add-readme`, then confirm with `gh repo view OWNER/NAME --json visibility`.
   - You cannot: give the clicks. GitHub > **+** > **New repository** > name > **Private** > **Add a README file** > **Create repository**.
   - No GitHub: the person keeps a private folder instead. Same files, same rules.
2. Copy [START.md](assets/START.md), [LESSONS.md](assets/LESSONS.md) and [AGENTS.md](assets/AGENTS.md) into the private project repo. For 3D printing add the templates in the `3d-print-flow` skill's `assets/`.
3. Can you write there? If yes, save files yourself. If no, show the full text of each changed file with its name, so the person can save it. Never say it is saved.
4. Fill in only what is known. Do not create empty files for later.

## Files in the private project repo
| File | Holds |
|---|---|
| `AGENTS.md` | short rules for agents, not the public `AGENTS.md` |
| `START.md` | status now, open items, next step, list of objects |
| `LESSONS.md` | one row per mistake or near miss |
| `PRINTER.md`, `PROFILES.md` | equipment; settings from real prints |
| `objects/NAME/NOTES.md` | one object: purpose, measurements, attempts |

## Every session
**Start:** pull the newest version. Read `START.md`, `LESSONS.md`, then the object's notes.
**During:** after each result, decision or mistake, update the file that owns the fact.
**End:** re-read `START.md`. Is every line still true? Report what changed, what was checked, what the person must check, and the next step.

## Save tokens
The next agent should find what it needs by reading as little as possible.
- `START.md` is the entry point: status, next step and a link to each file. Keep it under about 60 lines.
- Read only `START.md`, `LESSONS.md` and the notes of the object you work on. Open other files when a link or the task needs them.
- Search for a word before you read a long file. Read settings from model files with a script, not by opening the whole file.
- Finished work is one line. Details stay in the object's notes.

## Writing rules
These apply to every `.md` file in the private project repo.
- **Edit in place.** Replace the old sentence. No "Update:" paragraphs, no history of edits.
- **One owner per fact.** It lives in one file; others link to it. After a change, search every note for the old wording.
- **Compress, never lose facts.** Keep numbers, dates, reasons and exact names; cut the story. Compare old and new before saving.
- **Label facts:** `VERIFIED yyyy-mm-dd` (printed, measured or run), `NOTE source, yyyy-mm-dd` (read, or told by the person), `UNVERIFIED` (guess).
- **Count and measure** before writing a number. Keep its unit.
- Absolute dates, never "yesterday".
- One claim per line, so a proven half cannot hide an unproven half.
- No passwords, keys, printer access codes, serial numbers, IP addresses, home paths, customer details or photos of people.
- Split a file by topic when it gets long (about 20 KB).

Add a lesson row for every mistake you made **or almost made**, in the same session. It says what happened, why, and what to do instead. If a script can catch it next time, name the script.

## Git
1. Confirm you are in the private project repo and GitHub shows it as private. If it is public or unknown, stop and tell the person.
2. Pull, then work on a branch. Check which branch you are on before editing.
3. Read `git status` and the full diff. Add named files only. Look for secrets, private data and files you did not mean to add.
4. Run each check alone and read its exit code. Do not pipe it or chain the commit after it: that hides failures.
5. Open a pull request, review it again, and wait for its checks.
6. **All green: merge without asking**, unless the `AGENTS.md` in the private project repo says to ask. If something failed, is unclear or could not be checked, do not merge; fix it or report it. No checks listed is not green: run the local ones.
7. Never force push. Never change repo visibility, access or secrets.

A secret that was pushed is leaked, even after deletion: tell the person to revoke it at once.

## Save Actions minutes
- A private project repo with only notes and models needs no GitHub Actions. Local checks are enough.
- Push once when ready, not after every edit. Put notes in the same pull request as the work.
- If Actions exist: run on pull requests only, skip note-only changes, set a timeout, cancel older runs.
- On failure read the whole log and fix every case before pushing again.
- Paid minutes only with the person's yes.
