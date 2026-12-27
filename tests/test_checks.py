"""Every check must catch a seeded fault, not only pass on good input."""
import contextlib
import io
import pathlib
import shutil
import struct
import sys
import tempfile
import unittest
import zipfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "skills/3d-print-flow/scripts")]
import check_model  # noqa: E402
import check_repo  # noqa: E402

FACES = [(0, 2, 1), (0, 3, 2), (4, 5, 6), (4, 6, 7), (0, 1, 5), (0, 5, 4),
         (1, 2, 6), (1, 6, 5), (2, 3, 7), (2, 7, 6), (3, 0, 4), (3, 4, 7)]


def points(x, y, z, top=1.0):
    return [(0, 0, 0), (x, 0, 0), (x, y, 0), (0, y, 0), (0, 0, z), (x * top, 0, z), (x * top, y, z), (0, y, z)]


def box(x, y, z, top=1.0):
    p = points(x, y, z, top)
    return [tuple(p[i] for i in face) for face in FACES]


def three_mf(path, unit="millimeter", transform="", prefix="", split=False):
    space = 'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02"'
    mesh = "".join('<vertex x="%g" y="%g" z="%g"/>' % p for p in points(10, 20, 30))
    faces = "".join('<triangle v1="%d" v2="%d" v3="%d"/>' % f for f in FACES)
    solid = f'<object id="1" type="model"><mesh><vertices>{mesh}</vertices><triangles>{faces}</triangles></mesh></object>'
    link = ('<object id="2" type="model"><components><component p:path="/3D/Objects/a.model" objectid="1" '
            'transform="2 0 0 0 1 0 0 0 1 0 0 0"/></components></object>')
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("3D/3dmodel.model", f'{prefix}<model unit="{unit}" {space} xmlns:p="urn:p"><resources>{link if split else solid}'
                   f'</resources><build><item objectid="{2 if split else 1}" {transform}/></build></model>')
        if split:
            z.writestr("3D/Objects/a.model", f'<model unit="{unit}" {space}><resources>{solid}</resources></model>')


class Base(unittest.TestCase):
    def setUp(self):
        self.dir = pathlib.Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.dir)

    def run_model(self, name, *extra):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = check_model.main([str(self.dir / name), "--bed", "256", "256", "256", *extra])
        return code, out.getvalue()

    def stl(self, triangles, name="a.stl"):
        body = b"".join(struct.pack("<12fH", 0, 0, 0, *(c for p in t for c in p), 0) for t in triangles)
        (self.dir / name).write_bytes(bytes(80) + struct.pack("<I", len(triangles)) + body)


class ModelTest(Base):
    def test_good_box(self):
        self.stl(box(20, 20, 20))
        code, out = self.run_model("a.stl")
        self.assertEqual(code, 0, out)
        self.assertIn("20.00 x 20.00 x 20.00", out)
        self.assertIn("8.0 cm3", out)
        self.assertIn("solid block", out)
        self.assertIn("contact: 400 mm2; past 45 deg: 0", out)

    def test_ascii_stl(self):
        text = "solid a\n" + "".join("vertex %g %g %g\n" % p for t in box(20, 20, 20) for p in t)
        (self.dir / "a.stl").write_text(text)
        self.assertEqual(self.run_model("a.stl")[0], 0)

    def test_brim_counts_against_the_bed(self):
        self.stl(box(250, 250, 10))
        self.assertEqual(self.run_model("a.stl")[0], 0)
        code, out = self.run_model("a.stl", "--brim", "5")
        self.assertEqual(code, 1)
        self.assertIn("does not fit", out)

    def test_faults_are_found(self):
        good = box(20, 20, 20)
        cases = {
            "too tall": box(20, 20, 300),
            "not closed": good[:-1],
            "consistent": [good[0][::-1]] + good[1:],
            "inside out": [t[::-1] for t in good],
            "very small": box(1, 1, 1),
        }
        for message, triangles in cases.items():
            with self.subTest(message):
                self.stl(triangles)
                code, out = self.run_model("a.stl")
                self.assertEqual(code, 1, out)
                self.assertIn(message, out)

    def test_overhang_angle(self):
        self.stl(box(20, 20, 20, top=2.5))  # leans out 56 deg
        self.assertIn("steep undersides", self.run_model("a.stl")[1])
        self.assertNotIn("solid block", self.run_model("a.stl")[1])
        self.assertNotIn("steep undersides", self.run_model("a.stl", "--angle", "60")[1])

    def test_3mf_unit_and_transform(self):
        three_mf(self.dir / "a.3mf", "centimeter", 'transform="1 0 0 0 1 0 0 0 0.5 0 0 0"')
        code, out = self.run_model("a.3mf")
        self.assertEqual(code, 0, out)
        self.assertIn("100.00 x 200.00 x 150.00", out)

    def test_3mf_with_mesh_in_another_part(self):
        three_mf(self.dir / "a.3mf", split=True)
        self.assertIn("20.00 x 20.00 x 30.00", self.run_model("a.3mf")[1])

    def test_unreadable_files(self):
        (self.dir / "a.stl").write_bytes(b"not a model")
        (self.dir / "b.3mf").write_bytes(b"not a zip")
        three_mf(self.dir / "c.3mf", prefix='<!DOCTYPE x [<!ENTITY a "b">]>')
        (self.dir / "d.obj").write_text("v 0 0 0")
        self.stl([((0, 0, 0), (float("nan"), 0, 0), (0, 1, 0))], "e.stl")
        for name in ("a.stl", "b.3mf", "c.3mf", "d.obj", "e.stl", "missing.stl"):
            with self.subTest(name):
                self.assertEqual(self.run_model(name)[0], 2)


class RepoTest(Base):
    def test_this_repo_is_clean(self):
        self.assertEqual(check_repo.check(ROOT), [])

    def test_both_model_readers_are_the_same_file(self):
        # Each skill installs alone, so the reader exists twice.
        copies = [(ROOT / "skills" / s / "scripts/check_model.py").read_bytes() for s in ("3d-print-flow", "print-strength-check")]
        self.assertEqual(*copies)

    def test_seeded_leaks_and_breaks(self):
        # Built from pieces so this file does not trip the check itself.
        seeds = {
            "a.md": "C:" + "\\Users\\someone", "b.md": "/ho" + "me/someone", "c.md": "192.168" + ".1.20",
            "d.md": "me" + "@example.com", "e.md": "ghp" + "_" + "a" * 36, "f.md": "pass" + "word: hunter22",
            "g.md": "-----BEGIN " + "PRIVATE KEY", "h.md": "[x](gone.md)", "i.stl": "solid", "j.md": "AKIA" + "A" * 16,
            "k.svg": "<svg onload='x'/>", "l.svg": "<svg><script/></svg>",
        }
        for name, text in seeds.items():
            (self.dir / name).write_text(text)
        found = "\n".join(check_repo.check(self.dir))
        for name in seeds:
            self.assertIn(name, found)

    def test_bad_skill(self):
        folder = self.dir / "skills" / "good-name"
        folder.mkdir(parents=True)
        (folder / "SKILL.md").write_text("---\nname: other\ndescription: a: b\n---\n[x](../up.md)\n")
        found = "\n".join(check_repo.check(self.dir))
        for part in ("name must match", "description must", "inside the skill"):
            self.assertIn(part, found)


if __name__ == "__main__":
    unittest.main()
