# Agent rules for the public rules repo
This is `3d-print-skills`, the **public rules repo**. It is public: everything here can be read and copied by anyone.

**Helping someone with a print?** Do not work here. Read [3d-print-flow](skills/3d-print-flow/SKILL.md) and [project-notes](skills/project-notes/SKILL.md) (for loaded parts also the experimental [print-strength-check](skills/print-strength-check/SKILL.md)), and save work only in the person's **private project repo**. Never push, open an issue or post their details here.

**Asked by the owner to change this repo?**
- Only general rules and lessons. No names, customers, models, photos, paths, addresses or private repo names.
- Each skill folder is installed alone, so everything it needs stays inside it.
- Every rule must change what an agent does. Cut the rest.
- Every check in code gets a test with a seeded fault.
- Before each push run both, and read each exit code:
  - `python -B -m unittest discover -s tests`
  - `python -B tools/check_repo.py`
- After changing `strength.py` (needs numpy, scipy, pyamg): also `python -B tests/plant_mistakes.py`. Keep the experimental label until real break tests support the tool.
