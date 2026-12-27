"""The strength tool must match textbook answers and refuse bad cases."""
import contextlib
import importlib.util
import io
import json
import pathlib
import struct
import sys
import tempfile
import unittest

READY = all(importlib.util.find_spec(name) for name in ("numpy", "scipy", "pyamg"))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "skills/print-strength-check/scripts"))
if READY:
    import numpy as np
    import strength

FACES = [(0, 2, 1), (0, 3, 2), (4, 5, 6), (4, 6, 7), (0, 1, 5), (0, 5, 4),
         (1, 2, 6), (1, 6, 5), (2, 3, 7), (2, 7, 6), (3, 0, 4), (3, 4, 7)]
E = 2888


def box(x, y, z):
    x, y = x / 2, y / 2
    p = [(-x, -y, 0), (x, -y, 0), (x, y, 0), (-x, y, 0), (-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z)]
    return np.array([[p[i] for i in face] for face in FACES], float)


def strip(inner, outer, height, closed=True):
    """A flat plate between two rows of points: tubes, holes and open rings."""
    count, faces = len(inner), []
    for i in range(count if closed else count - 1):
        a, b, c, d = inner[i], outer[i], outer[(i + 1) % count], inner[(i + 1) % count]
        quad = [(*q, 0) for q in (a, b, c, d)]
        top = [(*q, height) for q in (a, b, c, d)]
        faces += [(quad[0], quad[2], quad[1]), (quad[0], quad[3], quad[2]), (top[0], top[1], top[2]), (top[0], top[2], top[3])]
        faces += [(quad[1], quad[2], top[2]), (quad[1], top[2], top[1]), (quad[3], quad[0], top[0]), (quad[3], top[0], top[3])]
    if not closed:
        for i, turn in ((0, 1), (count - 1, -1)):
            q = [(*inner[i], 0), (*outer[i], 0), (*outer[i], height), (*inner[i], height)]
            faces += [f[::turn] for f in ((q[0], q[1], q[2]), (q[0], q[2], q[3]))]
    return np.array(faces, float)


def circle(radius, angles):
    return np.c_[np.cos(angles), np.sin(angles)] * radius


def case(hold, load, walls=99, infill=100):
    return {"material": "esun-pla-plus", "line_width": 0.42, "layer_height": 0.2, "hold": hold, "load": load,
            "variants": [{"walls": walls, "infill": infill, "caps": 0}]}


@unittest.skipUnless(READY, "needs numpy, scipy and pyamg")
class StrengthTest(unittest.TestCase):
    def solve(self, part, setup, h):
        return strength.Grid(part, h, 0.35).solve(setup, setup["variants"][0], E)

    def test_straight_pull_across_layers(self):
        setup = case([{"box": [-5, -5, 0, 5, 5, 0], "axes": "z"}, {"box": [0, 0, 0, 0, 0, 0], "axes": "xy"},
                      {"box": [5, 0, 0, 5, 0, 0], "axes": "y"}], [{"box": [-5, -5, 20, 5, 5, 20], "move": [None, None, 0.1]}])
        found = self.solve(box(10, 10, 20), setup, 1.0)
        self.assertAlmostEqual(found["across"], E * 0.1 / 20, delta=0.05)
        self.assertAlmostEqual(found["load"][0], E * 0.1 / 20 * 100, delta=5)

    def test_bending_beam_two_cubes_thick(self):
        # Beam 40 x 4 x 2 mm: deflection F L^3 / 3 E I plus shear.
        setup = case([{"box": [-20, -2, 0, -20, 2, 2], "axes": "xyz"}], [{"box": [20, -2, 0, 20, 2, 2], "force": [0, 0, -5]}])
        found = self.solve(box(40, 4, 2), setup, 1.0)
        exact = 5 * 40 ** 3 / (3 * E * 4 * 2 ** 3 / 12) + 5 * 40 / (5 / 6 * E / 2.7 * 8)
        self.assertAlmostEqual(found["move"] / exact, 1, delta=0.03)

    def test_bending_stress_across_layers(self):
        # Column 10 x 10 x 40 mm pushed sideways. Averaged over the outer half millimetre at mid height.
        setup = case([{"box": [-5, -5, 0, 5, 5, 0], "axes": "xyz"}], [{"box": [-5, -5, 40, 5, 5, 40], "force": [50, 0, 0]}])
        found = self.solve(box(10, 10, 40), setup, 0.5)
        height = found["across_at"][2]
        exact = 50 * (40 - height) * 4.75 / (10 ** 4 / 12)
        self.assertAlmostEqual(found["across"] / exact, 1, delta=0.06)

    def test_round_column_on_a_square_grid(self):
        # Steps on a curved surface must not spoil force or bending stress.
        turn = np.linspace(0, 2 * np.pi, 96, endpoint=False)
        part, area = strip(circle(1e-6, turn), circle(5, turn), 30), np.pi * 25
        bottom = [{"box": [-9, -9, 0, 9, 9, 0], "axes": "xyz"}]
        pull = self.solve(part, case(bottom, [{"box": [-9, -9, 30, 9, 9, 30], "move": [None, None, 0.1]}]), 0.4)
        self.assertAlmostEqual(pull["load"][0] / (E * area * 0.1 / 30), 1, delta=0.04)
        bend = self.solve(part, case(bottom, [{"box": [-9, -9, 30, 9, 9, 30], "force": [50, 0, 0]}]), 0.4)
        surface = 50 * (30 - bend["across_at"][2]) * 5 / (np.pi * 5 ** 4 / 4)
        self.assertTrue(0.85 < bend["across"] / surface < 1.05, bend["across"] / surface)

    def test_open_ring_spreads_like_the_formula(self):
        # Closest known answer to a clip: a slit ring pulled open. Bending, stretch and shear terms.
        turn = np.linspace(0.02, 2 * np.pi - 0.02, 160)
        part, radius, force = strip(circle(9, turn), circle(11, turn), 4, closed=False), 10, 4.0
        hold = [{"box": [-12, -1, 0, -8.5, 1, 4], "axes": "xyz"}]
        load = [{"box": [8.5, 0, 0, 11.5, 0.6, 4], "force": [0, force, 0]}, {"box": [8.5, -0.6, 0, 11.5, 0, 4], "force": [0, -force, 0]}]
        found = self.solve(part, case(hold, load), 0.25)
        opened = found["shift"][0][1] - found["shift"][1][1]
        exact = 3 * np.pi * force * radius ** 3 / (E * 4 * 2 ** 3 / 12) + np.pi * force * radius / 8 * (1 / E + 1.2 * 2.7 / E)
        self.assertAlmostEqual(opened / exact, 1, delta=0.06)

    def test_hole_concentrates_stress(self):
        # Kirsch, with Heywood's factor for a plate that is not endless. Curved edges become steps, so one grid
        # may be 12% off either way; the mean of several must be close.
        turn, half = np.linspace(0, 2 * np.pi, 160, endpoint=False), 24
        square = circle(1, turn) / np.abs(circle(1, turn)).max(1)[:, None] * half
        part, ratios = strip(circle(4, turn), square, 1), []
        hold = [{"box": [-half, -half, 0, -half, half, 1], "axes": "x"}, {"box": [-half, -1, 0, -half, 1, 1], "axes": "yz"}]
        load = [{"box": [half, -half, 0, half, half, 1], "move": [10 * 2 * half / E, None, None]}]
        for h in (0.5, 0.4, 0.36):
            found = self.solve(part, case(hold, load), h)
            r = np.linspace(4, 4.5 + h / 2, 50)  # what the window sees from the centre of the edge cell
            share = 8 / (2 * half)
            narrow = (2 + (1 - share) ** 3) / (1 - share) / 3
            exact = narrow * (found["load"][0] / (2 * half) / 2 * (2 + (4 / r) ** 2 + 3 * (4 / r) ** 4)).mean()
            ratios.append(found["along"] / exact)
            self.assertLess(abs(found["along_at"][0]), 1.5)
            self.assertAlmostEqual(ratios[-1], 1, delta=0.13)
        self.assertAlmostEqual(np.mean(ratios), 1, delta=0.05)

    def test_layers_sliding_apart(self):
        # Narrow short beam, layers along it: shear at mid height is 1.5 F / A. (Wide beams carry more at the edges.)
        setup = case([{"box": [-10, -2, 0, -10, 2, 8], "axes": "xyz"}], [{"box": [10, -2, 0, 10, 2, 8], "force": [0, 0, -120]}])
        found = self.solve(box(20, 3, 8), setup, 0.5)
        self.assertAlmostEqual(found["across"] / (1.5 * 120 / 24 / strength.SHEAR), 1, delta=0.08)

    def test_same_answer_when_turned_or_from_3mf(self):
        hold, load = [{"box": [-5, -5, 0, 5, 5, 0], "axes": "xyz"}], [{"box": [-5, -5, 25, 5, 5, 25], "force": [50, 0, 0]}]
        first = self.solve(box(6, 10, 25), case([{**hold[0], "box": [-3, -5, 0, 3, 5, 0]}], load), 0.5)
        second = self.solve(box(10, 6, 25), case(hold, [{**load[0], "force": [0, 50, 0]}]), 0.5)
        self.assertAlmostEqual(first["across"] / second["across"], 1, delta=0.01)

    def test_disagreeing_grids_are_not_trusted(self):
        setup = case([{"box": [-15, -5, 0, -15, 5, 9], "axes": "xyz"}], [{"box": [15, -5, 0, 15, 5, 9], "force": [0, 0, -1]}])
        old = strength.MAX_CHANGE
        self.addCleanup(setattr, strength, "MAX_CHANGE", old)
        strength.MAX_CHANGE = 0.0
        self.assertEqual(strength.analyse(setup, box(30, 6, 3), 5000)[0]["verdict"], "UNRELIABLE")

    def test_window_is_the_same_size_on_every_grid(self):
        # A ramp from 0 at a free face: the mean of the first half millimetre is 0.25 mm times the slope.
        for h in (0.2, 0.29, 0.41):
            x = (np.arange(60) + 0.5) * h
            ramp = np.broadcast_to(x[:, None, None], (60, 20, 20)).copy()
            cell = np.full(3, h)
            mean = strength.window_mean(ramp, cell) / strength.window_mean(np.ones_like(ramp), cell)
            self.assertAlmostEqual(np.interp(1.5, x, mean[:, 10, 10]), 1.5, places=2)
            weight = strength.window_mean(np.pad(np.ones((1, 1, 1)), 10), cell)
            self.assertAlmostEqual(weight.max(), h ** 3, delta=0.02 * h)

    def test_soft_core_carries_its_share(self):
        ends = [{"box": [-5, -5, 0, 5, 5, 0], "axes": "xyz"}], [{"box": [-5, -5, 20, 5, 5, 20], "move": [0, 0, 0.1]}]
        full = self.solve(box(10, 10, 20), case(*ends), 0.5)["load"][0]
        light = self.solve(box(10, 10, 20), case(*ends, walls=3, infill=50), 0.5)["load"][0]
        core = 7 * 7 / 100  # walls of 1.26 mm fill three 0.5 mm cubes per side at this grid
        self.assertAlmostEqual(light / full, 1 - core * 0.75, delta=0.06)

    def test_result_scales_and_verdicts(self):
        hold = [{"box": [-5, -5, 0, 5, 5, 0], "axes": "xyz"}]
        seen = []
        for force in (300, 2000, 6000):
            setup = case(hold, [{"box": [-5, -5, 30, 5, 5, 30], "force": [0, 0, force]}])
            seen.append(strength.analyse(setup, box(10, 10, 30), 6000)[0])
        self.assertEqual([r["verdict"] for r in seen], ["BELOW LIMIT", "RISKY", "LIKELY BREAKS"])
        self.assertAlmostEqual(seen[1]["across"] / seen[0]["across"], 2000 / 300, places=2)

    def test_refuses_meaningless_cases(self):
        part, up = box(10, 10, 20), [{"box": [-5, -5, 20, 5, 5, 20], "force": [0, 0, 9]}]
        down = {"box": [-5, -5, 0, 5, 5, 0], "axes": "xyz"}
        cases = {"slide or turn": case([{**down, "axes": "z"}], up), "touches no part": case([{**down, "box": [50] * 6}], up),
                 "no load": case([down], [{**up[0], "force": [0, 0, 0]}]),
                 "already moved": case([down], [{"box": down["box"], "move": [None, None, 1]}])}
        for message, setup in cases.items():
            with self.subTest(message), self.assertRaisesRegex(strength.CaseError, message):
                self.solve(part, setup, 1.0)
        two = np.concatenate([part, part + [30, 0, 0]])
        with self.assertRaisesRegex(strength.CaseError, "connected"):
            strength.Grid(two - [15, 0, 0], 1.0, 0.35)

    def run_file(self, triangles, setup):
        with tempfile.TemporaryDirectory() as folder:
            body = b"".join(struct.pack("<12fH", 0, 0, 0, *t.ravel(), 0) for t in triangles)
            path = pathlib.Path(folder)
            (path / "a.stl").write_bytes(bytes(80) + struct.pack("<I", len(triangles)) + body)
            (path / "case.json").write_text(json.dumps({"model": "a.stl", **setup}))
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                code = strength.main([str(path / "case.json"), "--voxels", "5000"])
            return code, out.getvalue()

    def test_command_line(self):
        setup = case([{"box": [-5, -5, 0, 5, 5, 0], "axes": "xyz"}], [{"box": [-5, -5, 30, 5, 5, 30], "force": [0, 0, 300]}])
        code, out = self.run_file(box(10, 10, 30), setup)
        self.assertEqual(code, 0, out)
        self.assertIn("Estimate only", out)
        self.assertIn("EXPERIMENTAL: no real break test yet", out)
        code, out = self.run_file(box(10, 10, 30)[:-1], setup)
        self.assertEqual(code, 2)
        self.assertIn("not closed", out)


    def test_table_for_the_person(self):
        clip = [{"move": [None, None, 0.5]}, {"move": [None, None, -0.5]}]
        self.assertEqual(strength.safest(clip, 0.669), "0.66 mm")
        self.assertEqual(strength.safest([{"force": [0, 0, -300]}], 4.34), "1300 N")
        self.assertEqual(strength.safest([{"force": [0, 0, 1]}, {"force": [0, 1, 0]}], 2.0), "2 x this load")
        good = {"variant": {"walls": 3, "infill": 30, "grams": 3.3}, "across": 23.5, "load_factor": 0.669, "verdict": "RISKY"}
        bad = {"variant": {"walls": 2, "infill": 15}, "across": 24.7, "load_factor": 0.6, "verdict": "UNRELIABLE"}
        rows = strength.table({"load": clip}, [good, bad]).splitlines()
        self.assertIn("Can open safely up to", rows[0])
        self.assertIn("Can carry safely up to", strength.table({"load": [{"force": [0, 0, 1]}]}, [good]))
        self.assertEqual(rows[2], "| 3 | 30% | 3.3 g | 24 MPa | 0.66 mm |")
        self.assertEqual(rows[3], "| 2 | 15% | slice to see | not reliable | - |")

    def test_example_in_the_guide_runs(self):
        guide = (pathlib.Path(strength.__file__).parents[1] / "references/case-file.md").read_text(encoding="utf-8")
        example = json.loads(guide.split("```json")[1].split("```")[0])
        example.pop("model")
        self.assertIn(self.run_file(box(10, 10, 30), example)[0], (0, 1))


if __name__ == "__main__":
    unittest.main()
