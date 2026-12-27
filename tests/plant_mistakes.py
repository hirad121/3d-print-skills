"""Do the strength tests notice mistakes? Plants one at a time in a copy; each must fail the test named for it.

Usage: python -B tests/plant_mistakes.py    Run it after changing strength.py. Exit 1 if one is missed.
"""
import pathlib
import shutil
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
MISTAKES = [  # correct code, planted mistake, test that must fail
    (" - h[:2].mean() / 2", "", "soft_core_carries_its_share"),
    ("stiff - cross.T @ np.linalg.solve(inner, cross)", "stiff", "bending_beam_two_cubes_thick"),
    ("infill ** 2", "infill", "soft_core_carries_its_share"),
    ("< 6:", "< 0:", "refuses_meaningless_cases"),
    ("if fixed[3 * nodes + axis].any():", "if False:", "refuses_meaningless_cases"),
    ("cell = size / shape", "cell = np.full(3, h)", "command_line"),
    ("np.hypot(yz, zx) / SHEAR", "0 * yz", "layers_sliding_apart"),
    ("(xx + yy) / 2 + np", "(xx - yy) / 2 + np", "hole_concentrates_stress"),
    ("(WINDOW / 2 - steps", "(WINDOW - steps", "bending_stress_across_layers"),
    ('"UNRELIABLE" if change > MAX_CHANGE else ', "", "disagreeing_grids_are_not_trusted"),
    ("weak = max(ratios", "weak = min(ratios", "command_line"),
    ('"RISKY" if high < 1 else "LIKELY BREAKS"', '"LIKELY BREAKS" if high < 1 else "RISKY"', "result_scales_and_verdicts"),
]


def main():
    source, missed = (ROOT / "skills/print-strength-check/scripts/strength.py").read_text(encoding="utf-8"), 0
    for right, wrong, name in MISTAKES:
        if source.count(right) != 1:
            print(f"OUTDATED: {right}")
            missed += 1
            continue
        with tempfile.TemporaryDirectory() as folder:
            for part in ("skills", "tests"):
                shutil.copytree(ROOT / part, pathlib.Path(folder) / part)
            (pathlib.Path(folder) / "skills/print-strength-check/scripts/strength.py").write_text(source.replace(right, wrong), encoding="utf-8")
            test = f"tests.test_strength.StrengthTest.test_{name}"
            run = subprocess.run([sys.executable, "-B", "-m", "unittest", test], cwd=folder, capture_output=True, text=True)
        # A crash or a skipped test is not a catch: the test itself must say FAIL.
        caught = "AssertionError" in run.stderr and "\nFAILED (failures=" in run.stderr
        print("caught" if caught else "MISSED", "|", wrong or f"without {right}")
        missed += not caught
    return int(missed > 0)


if __name__ == "__main__":
    sys.exit(main())
