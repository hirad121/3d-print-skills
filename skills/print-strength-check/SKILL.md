---
name: print-strength-check
description: EXPERIMENTAL. Estimates where a loaded 3D printed part is weakest and compares walls, infill and shapes, using a stress calculation that has never been checked against a real broken print. Use when a clip, hook, bracket or arm will be bent, pulled or pushed, when the user asks if a print will break, or whether 100%, 30% or 15% infill is strong enough.
license: MIT
---
# Print strength check (experimental)
**No real break test has been done yet.** The math matches textbook cases, but nobody has broken a print and compared it with this tool. Say this every time you give a result.

**Never use it when a failure could hurt someone:** shelves over people, children's products, anything that holds a person, vehicles, tools, electrics, pressure. Say that an engineer must check it, and stop.

## 1. Pick the cheapest honest check
| Part | Do |
|---|---|
| No load | Nothing |
| Small and cheap (about 10 g or less), failure harmless | Print one and test it. Do not run this tool first |
| Bigger, slow, or many copies | Run the tool, then test a small piece, then print |
| Failure could hurt someone | Stop: an engineer must check |

Ask what it fits onto (measured mm), what load or bend it gets, and what matters most: filament, strength or looks. Never guess a load.

## 2. Run
1. Once, after the person agrees to install them: `python -m pip install "numpy>=1.26" "scipy>=1.12" "pyamg>=5.1"`
2. Write a case file in the private project repo, next to the object's notes: [case-file.md](references/case-file.md).
3. `python -B scripts/strength.py path/to/case.json` (about 1-2 minutes, up to 4 GB of memory for the largest setting).
4. Check that `mean movement` shows the load where you meant it.

If you cannot run it, say so. Never estimate the numbers yourself.

## 3. Read the answer
| Verdict | Means |
|---|---|
| BELOW LIMIT | Under the careful limit. **Not a promise.** Print one and test it |
| RISKY | Between the careful limit and the data sheet value. Lower the load, change the shape, or test first |
| LIKELY BREAKS | Over the data sheet value |
| UNRELIABLE | The two grids disagree. Raise `--voxels`; do not quote the number |
| NO ANSWER | The case is wrong; the message says why |

- Trust it most for the **weak spot** and for **comparing options**, least for the exact load.
- Straight parts match known answers within 3-8%, curved edges within 12%. That is the math only; a real print can differ much more. Options closer than 12% are a tie.
- Round every number, and give one recommendation.

## 4. Show the result
Always show this table, one row per option. The tool prints it ready to copy:

| Walls | Infill | Filament | Stress across layers | Can open safely up to |
|---|---|---|---|---|
| 3 | 30% | 3.3 g | 23 MPa | 0.66 mm |

Then, in plain words:
- **Filament** comes from the slicer. If an option was not sliced, write "slice to see".
- **Stress across layers:** how hard the layers are being pulled or slid apart under the load you tested. Lower is better.
- **Can open safely up to:** how far the two arms of a clip can open, in total, before the stress reaches the careful limit. **Higher is better.** It is an estimate, not a promise.
- Do not mix it up with how far the real object opens the arms: that should be **well below** this number. 0 means it slides on freely; a little helps it grip; more than this number may crack it.
- For a part that is pushed or pulled the column says **Can carry safely up to**, in N (10 N is about 1 kg). Higher is better.
- If the verdict is RISKY or LIKELY BREAKS for the load they described, say so in a sentence under the table.
- One recommendation, the weak spot, and: "Experimental: no real break test yet. Print one and test it."
- If the options are within 12% of each other, say it is a tie and pick by filament or looks.

## 5. Test and record
Tell the person how to test safely: eye protection, slow load, hands and face away from the part. Write every result in the notes, breaks and survivals: [BREAK_TESTS.md](assets/BREAK_TESTS.md). Real results are worth more than this tool; when they disagree, believe the print.

## What it ignores
Heat, repeated use, drops, moisture, print defects, stress inside the infill, buckling of thin parts. It treats plastic as equally stiff in all directions and assumes layers slide apart at 0.6 of their pull strength.
