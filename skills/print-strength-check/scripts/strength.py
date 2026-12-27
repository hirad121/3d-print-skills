"""EXPERIMENTAL: estimate where a printed part is weakest. Never compared with a real broken print.

Usage: python -B strength.py case.json [--voxels 120000]
Needs: python -m pip install "numpy>=1.26" "scipy>=1.12" "pyamg>=5.1"
Limits and case format: ../SKILL.md and ../references/case-file.md.
Exit codes: 0 below the low limit, 1 risky or likely to break, 2 no reliable answer.
"""
import argparse
import json
import pathlib
import sys

import numpy as np
import pyamg
import scipy.sparse as sp
import scipy.sparse.linalg as sla
from scipy import ndimage

import check_model

MATERIALS = json.loads(pathlib.Path(__file__).with_name("strength-materials.json").read_text(encoding="utf-8"))
WINDOW = 1.0  # mm; stress is averaged over this size, because a sharp corner has no single true value
CLEAR = 1.5  # mm around loads and holds, where stress is artificial
MAX_CHANGE = 0.15  # allowed difference between the two grid sizes
SHEAR = 0.6  # layer strength when slid, as a share of its strength when pulled; assumed
CORNER = np.array([[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0], [0, 0, 1], [1, 0, 1], [1, 1, 1], [0, 1, 1]])


class CaseError(Exception):
    """The case cannot give a meaningful answer."""


def element(h, nu):
    """Stiffness and centre stress matrices of a box cell, E = 1, with extra bending modes (Wilson)."""
    elastic = np.zeros((6, 6))
    elastic[:3, :3] = nu
    elastic[range(3), range(3)] = 1 - nu
    elastic[range(3, 6), range(3, 6)] = (1 - 2 * nu) / 2
    elastic /= (1 + nu) * (1 - 2 * nu)
    sign = CORNER * 2 - 1

    def strain(gradient):
        rows = []
        for x, y, z in gradient:
            rows.append([[x, 0, 0], [0, y, 0], [0, 0, z], [y, x, 0], [0, z, y], [z, 0, x]])
        return np.hstack(rows)

    def gradients(p):
        parts = [[s[a] * np.prod([1 + s[b] * p[b] for b in range(3) if b != a]) / 8 for a in range(3)] for s in sign]
        return np.array(parts) * 2 / h, np.diag(-2.0 * np.array(p) * 2 / h)

    stiff, cross, inner = np.zeros((24, 24)), np.zeros((9, 24)), np.zeros((9, 9))
    g = 1 / np.sqrt(3)
    for p in np.array(np.meshgrid([-g, g], [-g, g], [-g, g])).reshape(3, -1).T:
        b, extra = (strain(part) for part in gradients(p))
        stiff += b.T @ elastic @ b * np.prod(h / 2)
        cross += extra.T @ elastic @ b * np.prod(h / 2)
        inner += extra.T @ elastic @ extra * np.prod(h / 2)
    return stiff - cross.T @ np.linalg.solve(inner, cross), elastic @ strain(gradients((0, 0, 0))[0])


def voxelize(triangles, h):
    """Return the filled grid. Coordinates: x and y centred on the part, z = 0 on the bed."""
    size = triangles.reshape(-1, 3).max(0) - triangles.reshape(-1, 3).min(0)
    low = np.array([-size[0] / 2, -size[1] / 2, 0])
    shape = np.maximum(np.rint(size / h).astype(int), 1)
    cell = size / shape  # stretched a little so the grid ends exactly on the part
    xs, ys = (low[i] + (np.arange(shape[i]) + 0.5) * cell[i] + 1e-5 * (i + 1.37) for i in (0, 1))
    change = np.zeros((shape[0], shape[1], shape[2] + 1), np.int16)
    for a, b, c in triangles:
        area = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        if abs(area) < 1e-12:
            continue
        flat = np.array([a, b, c])
        i0, i1 = np.searchsorted(xs, [flat[:, 0].min(), flat[:, 0].max()])
        j0, j1 = np.searchsorted(ys, [flat[:, 1].min(), flat[:, 1].max()])
        if i0 == i1 or j0 == j1:
            continue
        x, y = np.meshgrid(xs[i0:i1], ys[j0:j1], indexing="ij")
        u = ((x - a[0]) * (c[1] - a[1]) - (y - a[1]) * (c[0] - a[0])) / area
        v = ((b[0] - a[0]) * (y - a[1]) - (b[1] - a[1]) * (x - a[0])) / area
        i, j = np.nonzero((u >= 0) & (v >= 0) & (u + v <= 1))
        z = a[2] + u[i, j] * (b[2] - a[2]) + v[i, j] * (c[2] - a[2])
        level = np.clip(np.ceil(z / cell[2] - 0.5).astype(int), 0, shape[2])
        np.add.at(change, (i + i0, j + j0, level), -1 if area > 0 else 1)
    return np.cumsum(change, axis=2)[:, :, :-1] > 0, low, cell


def window_mean(field, cell):
    """Average over a WINDOW-sized box, with part weights at its ends so every grid uses the same size."""
    for axis, h in enumerate(cell):
        reach = int(np.ceil(WINDOW / 2 / h + 0.5))
        steps = np.abs(np.arange(-reach, reach + 1)) * h
        weight = np.clip((WINDOW / 2 - steps + h / 2) / h, 0, 1)
        field = ndimage.correlate1d(field, weight / weight.sum(), axis=axis, mode="constant")
    return field


class Grid:
    """One part cut into cubes, ready to solve for several wall and infill choices."""

    def __init__(self, triangles, h, nu):
        solid, self.low, h = voxelize(triangles, h)
        if not solid.any():
            raise CaseError("the part disappeared; is the mesh closed?")
        if ndimage.label(solid)[1] != 1:
            raise CaseError("the part is not one connected body at this grid size")
        self.h, self.solid = h, solid
        self.stiff, self.stress = element(h, nu)
        cells = np.argwhere(solid)
        nodes = np.array(solid.shape) + 1
        corner = cells[:, None] + CORNER[None]
        used, inverse = np.unique(np.ravel_multi_index(np.moveaxis(corner, 2, 0), nodes), return_inverse=True)
        self.links = inverse.reshape(-1, 8)
        self.points = np.stack(np.unravel_index(used, nodes), 1) * h + self.low
        self.centres = (cells + 0.5) * h + self.low
        # Distance from a cell centre to the surface: half a cell less than to the next empty centre.
        layer = [ndimage.distance_transform_edt(np.pad(solid[:, :, k], 1), sampling=h[:2])[1:-1, 1:-1] for k in range(solid.shape[2])]
        self.side = np.stack(layer, 2)[solid] - h[:2].mean() / 2
        padded = np.pad(solid, ((0, 0), (0, 0), (1, 1)))
        self.cap = np.stack([ndimage.distance_transform_edt(row, sampling=(1e6, h[2])) for row in padded])[:, :, 1:-1][solid] - h[2] / 2

    def inside(self, box):
        low, high = np.array(box[:3]) - 1e-6, np.array(box[3:]) + 1e-6
        found = np.flatnonzero(((self.points >= low) & (self.points <= high)).all(1))
        if not len(found):
            raise CaseError(f"box {box} touches no part of the model")
        return found

    def matrix(self, modulus):
        count = len(self.points)
        data, column = np.zeros((count, 27, 3, 3)), np.full((count, 27), -1)
        for a in range(8):
            for b in range(8):
                place = np.dot(CORNER[b] - CORNER[a] + 1, [9, 3, 1])
                block = self.stiff[3 * a:3 * a + 3, 3 * b:3 * b + 3]
                data[self.links[:, a], place] += modulus[:, None, None] * block
                column[self.links[:, a], place] = self.links[:, b]
        used = column >= 0
        start = np.r_[0, np.cumsum(used.sum(1))]
        return sp.bsr_matrix((data[used], column[used], start), shape=(3 * count, 3 * count)).tocsr()

    def solve(self, case, variant, modulus):
        infill = variant["infill"] / 100
        core = (self.side > variant["walls"] * case["line_width"]) & (self.cap > variant["caps"] * case["layer_height"])
        # Squared: thin infill is softer than its share of plastic. Pessimistic for the walls.
        e = np.where(core, modulus * infill ** 2, modulus)
        system = self.matrix(e)
        size = system.shape[0]
        move, force, fixed = np.zeros(size), np.zeros(size), np.zeros(size, bool)
        touched = []
        for hold in case["hold"]:
            nodes = self.inside(hold["box"])
            touched.append(nodes)
            for axis in hold["axes"]:
                fixed[3 * nodes + "xyz".index(axis)] = True
        for load in case["load"]:
            nodes = self.inside(load["box"])
            touched.append(nodes)
            for axis in range(3):
                if "move" in load and load["move"][axis] is not None:
                    if fixed[3 * nodes + axis].any():
                        raise CaseError("a load moves points that are held or already moved")
                    move[3 * nodes + axis], fixed[3 * nodes + axis] = load["move"][axis], True
                elif "force" in load:
                    force[3 * nodes + axis] += load["force"][axis] / len(nodes)
        modes = np.zeros((size, 6))
        x, y, z = self.points.T
        for axis in range(3):
            modes[axis::3, axis] = 1
        modes[1::3, 3], modes[2::3, 3], modes[0::3, 4] = -z, y, z
        modes[2::3, 4], modes[0::3, 5], modes[1::3, 5] = -x, -y, x
        if np.linalg.matrix_rank(modes[fixed]) < 6:
            raise CaseError("the part can still slide or turn: add a hold")
        free = ~fixed
        inner, right = system[free][:, free], force[free] - (system @ move)[free]
        if not right.any():
            raise CaseError("no load on the part")
        solver = pyamg.smoothed_aggregation_solver(inner, B=modes[free], max_coarse=100, coarse_solver="splu")
        answer, code = sla.cg(inner, right, rtol=1e-7, maxiter=1000, M=solver.aspreconditioner())
        if code:
            raise CaseError("the solver did not finish")
        move[free] = answer
        reaction = system @ move - force
        pushed = np.abs(reaction[fixed]).sum() + np.abs(force).sum()
        if np.abs((modes[:, :3].T @ (reaction * fixed + force))).max() > 1e-3 * pushed:
            raise CaseError("forces do not balance")
        stress = move.reshape(-1, 3)[self.links].reshape(-1, 24) @ self.stress.T * e[:, None]
        return self.report(case, stress, core, reaction, move, np.unique(np.concatenate(touched)))

    def report(self, case, stress, core, reaction, move, touched):
        plastic = np.zeros(self.solid.shape)
        plastic[self.solid] = ~core
        share = window_mean(plastic, self.h)

        def average(column):
            field = np.zeros(self.solid.shape)
            field[self.solid] = np.where(core, 0, stress[:, column])
            return (window_mean(field, self.h) / np.maximum(share, 1e-9))[self.solid]

        xx, yy, zz, xy, yz, zx = (average(i) for i in range(6))
        along = (xx + yy) / 2 + np.hypot((xx - yy) / 2, xy)
        across = np.hypot(np.maximum(zz, 0), np.hypot(yz, zx) / SHEAR)  # pulled or slid apart
        near = np.ones(self.solid.shape, bool)
        near[tuple(np.clip(((self.points[touched] - self.low) / self.h).astype(int), 0, np.array(self.solid.shape) - 1).T)] = False
        judged = ~core & (share[self.solid] > 0.2) & (ndimage.distance_transform_edt(near, sampling=self.h)[self.solid] > CLEAR)
        if not judged.any():
            raise CaseError("nothing left to judge away from the loads and holds")
        result = {"load": [], "shift": [], "move": float(np.linalg.norm(move.reshape(-1, 3), axis=1).max())}
        for name, value in (("across", across), ("along", along)):
            worst = np.argmax(np.where(judged, value, -np.inf))
            result[name], result[name + "_at"] = float(value[worst]), self.centres[worst].round(1).tolist()
        for load in case["load"]:
            nodes = self.inside(load["box"])
            result["shift"].append(move.reshape(-1, 3)[nodes].mean(0).round(4).tolist())
            if "move" in load:
                result["load"].append(float(np.linalg.norm(reaction.reshape(-1, 3)[nodes].sum(0))))
            else:
                result["load"].append(float(np.linalg.norm(load["force"])))
        return result


def read_case(path):
    case = json.loads(path.read_text(encoding="utf-8"))
    missing = {"model", "material", "line_width", "layer_height", "variants", "hold", "load"} - set(case)
    if missing:
        raise CaseError(f"case is missing: {', '.join(sorted(missing))}")
    if case["material"] not in MATERIALS:
        raise CaseError(f"unknown material; known: {', '.join(MATERIALS)}")
    for load in case["load"]:
        if ("move" in load) == ("force" in load):
            raise CaseError("each load needs either move (mm) or force (N)")
    for variant in case["variants"]:
        if not 0 < variant["infill"] <= 100 or variant["walls"] < 1:
            raise CaseError("each variant needs infill 1-100 and at least 1 wall")
    model = (path.parent / case["model"]).resolve()
    if model.suffix.lower() == ".3mf":
        objects = check_model.read_3mf(model)
        if len(objects) != 1:
            raise CaseError("the 3mf must hold exactly one object")
        triangles = next(iter(objects.values()))
    else:
        triangles = check_model.read_stl(model)
    if check_model.measure(triangles, 45)["bad_edges"]:
        raise CaseError("the mesh is not closed; repair it first")
    triangles = np.array(triangles, float)
    corner, far = triangles.reshape(-1, 3).min(0), triangles.reshape(-1, 3).max(0)
    return case, triangles - [(corner[0] + far[0]) / 2, (corner[1] + far[1]) / 2, corner[2]]


def analyse(case, triangles, voxels=120_000):
    """Solve every variant on two grids. Returns one result per variant."""
    material = MATERIALS[case["material"]]
    volume = float(np.einsum("ij,ij->i", triangles[:, 0], np.cross(triangles[:, 1], triangles[:, 2])).sum() / 6)
    if volume <= 0:
        raise CaseError("the mesh is inside out")
    fine = (volume / voxels) ** (1 / 3)
    runs = []
    for h in (fine * 1.4, fine):
        grid = Grid(triangles, h, material["poisson"])
        if abs(grid.solid.sum() * np.prod(grid.h) / volume - 1) > 0.05:
            raise CaseError("the grid does not match the part's volume: walls too thin for it, or overlapping bodies")
        runs.append([grid.solve(case, variant, material["modulus"]) for variant in case["variants"]])
        del grid
    results = []
    for variant, coarse, best in zip(case["variants"], *runs):
        ratios = {k: (best[k] / material[k][0], best[k] / material[k][1]) for k in ("across", "along")}
        weak = max(ratios, key=lambda k: ratios[k][0])
        low, high = ratios[weak]
        change = abs(best[weak] / coarse[weak] - 1) if coarse[weak] else 1.0
        verdict = "UNRELIABLE" if change > MAX_CHANGE else "BELOW LIMIT" if low < 1 else "RISKY" if high < 1 else "LIKELY BREAKS"
        results.append({**best, "variant": variant, "weak": weak, "change": change, "verdict": verdict,
                        "load_factor": 1 / low if low > 0 else float("inf"), "grid": fine})
    return results


def safest(loads, factor):
    """The largest load or spread that stays at the careful limit, rounded down."""
    vectors = [np.array([v or 0 for v in load.get("move", load.get("force"))], float) for load in loads]
    unit = "mm" if all("move" in load for load in loads) else "N" if all("force" in load for load in loads) else ""
    if unit == "mm" and len(vectors) == 2:
        size = np.linalg.norm(vectors[0] - vectors[1])  # two arms: how far apart in total
    elif unit and len(vectors) == 1:
        size = np.linalg.norm(vectors[0])
    else:
        size, unit = 1, "x this load"
    value = size * factor
    step = 10.0 ** (np.floor(np.log10(value)) - 1)
    return f"{np.floor(value / step + 1e-9) * step:.4g} {unit}"


def table(case, results):
    """Markdown table for the person, one row per option."""
    name = "Can open safely up to" if all("move" in load for load in case["load"]) else "Can carry safely up to"
    rows = [f"| Walls | Infill | Filament | Stress across layers | {name} |", "|---|---|---|---|---|"]
    for r in results:
        v = r["variant"]
        grams = f"{v['grams']:g} g" if "grams" in v else "slice to see"
        sound = r["verdict"] != "UNRELIABLE"
        stress = f"{r['across']:.0f} MPa" if sound else "not reliable"
        most = safest(case["load"], r["load_factor"]) if sound and np.isfinite(r["load_factor"]) else "-"
        rows.append(f"| {v['walls']} | {v['infill']}% | {grams} | {stress} | {most} |")
    return "\n".join(rows)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("case", type=pathlib.Path)
    parser.add_argument("--voxels", type=int, default=120_000, help="cubes in the fine grid, 5000-250000")
    args = parser.parse_args(argv)
    if not 5_000 <= args.voxels <= 250_000:
        parser.error("voxels must be 5000-250000: fewer is too rough, more can run out of memory")
    try:
        case, triangles = read_case(args.case)
        results = analyse(case, triangles, args.voxels)
    except (CaseError, check_model.ModelError, OSError, ValueError, KeyError, TypeError) as error:
        print(f"NO ANSWER: {error!r}")
        return 2
    limits = MATERIALS[case["material"]]
    print("EXPERIMENTAL: no real break test yet. Not for parts that could hurt someone.")
    print(f"{case['material']}: limits MPa across layers {limits['across']}, along layers {limits['along']}; grid {results[0]['grid']:.2f} mm")
    for r in results:
        v = r["variant"]
        print(f"\n{v['walls']} walls, {v['infill']}% infill: {r['verdict']}")
        print(f"  stress across layers {r['across']:.1f} MPa at {r['across_at']}; along layers {r['along']:.1f} MPa at {r['along_at']}")
        print(f"  force per load {[round(f, 1) for f in r['load']]} N; mean movement {r['shift']} mm; grid change {r['change']:.0%}")
        print(f"  low limit reached at {r['load_factor']:.2f} x this load")
    print("\n" + table(case, results))
    print("\nEstimate only: print one and test it. Not included: heat, repeated use, drops, moisture, print defects, stress inside the infill.")
    if any(r["verdict"] == "UNRELIABLE" for r in results):
        return 2
    return int(any(r["verdict"] != "BELOW LIMIT" for r in results))


if __name__ == "__main__":
    sys.exit(main())
