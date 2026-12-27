"""Check an STL or 3MF model before slicing. Reads only; no network, no installs.

Usage: python -B check_model.py model.stl --bed 256 256 256 [--brim 5] [--margin 2] [--angle 45]
Exit codes: 0 no problem found, 1 problem found, 2 file could not be read.
Not checked: wall thickness, strength, self-intersections, slicer modifier parts, spacing between objects.
"""
import argparse
import collections
import math
import posixpath
import re
import struct
import sys
import xml.etree.ElementTree as ET
import zipfile

MAX_BYTES = 300_000_000  # refuse huge or booby-trapped files
UNITS = {"micron": 0.001, "millimeter": 1, "centimeter": 10, "inch": 25.4, "foot": 304.8, "meter": 1000}
IDENTITY = (1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0)


class ModelError(Exception):
    """The file is not a model this script can read."""


def read_stl(path):
    with open(path, "rb") as file:
        data = file.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ModelError("file is too large")
    if len(data) >= 84 and len(data) == 84 + 50 * struct.unpack_from("<I", data, 80)[0]:
        flat = (record[3:12] for record in struct.iter_unpack("<12fH", data[84:]))
        return [(f[0:3], f[3:6], f[6:9]) for f in flat]
    points = re.findall(rb"vertex\s+(\S+)\s+(\S+)\s+(\S+)", data)
    if not points or len(points) % 3:
        raise ModelError("not a complete STL file")
    points = [tuple(map(float, p)) for p in points]
    return list(zip(points[0::3], points[1::3], points[2::3]))


def local(tag):
    return tag.rsplit("}", 1)[-1]


def matrix(text):
    values = tuple(map(float, text.split())) if text else IDENTITY
    if len(values) != 12:
        raise ModelError("bad transform")
    return values


def move(point, m):
    x, y, z = point
    return tuple(x * m[i] + y * m[i + 3] + z * m[i + 6] + m[i + 9] for i in range(3))


def read_3mf(path):
    """Return {name: triangles in mm} for each object placed on the plate."""
    with zipfile.ZipFile(path) as archive:
        sizes = {i.filename: i.file_size for i in archive.infolist()}
        parts = {}

        def load(name):
            if name not in parts:
                if name not in sizes:
                    raise ModelError(f"missing part {name}")
                if sum(sizes[p] for p in parts) + sizes[name] > MAX_BYTES:
                    raise ModelError("file is too large")
                raw = archive.read(name)
                if b"<!DOCTYPE" in raw or b"<!ENTITY" in raw:
                    raise ModelError("unsafe XML")
                root = ET.fromstring(raw)
                objects = {o.get("id"): o for o in root.iter() if local(o.tag) == "object"}
                parts[name] = (root, objects, UNITS.get(root.get("unit", "millimeter"), 1))
            return parts[name]

        def part_path(element, current):
            target = next((v for k, v in element.attrib.items() if local(k) == "path"), None)
            return posixpath.normpath(target.lstrip("/")) if target else current

        def triangles(name, object_id, depth=0):
            _, objects, scale = load(name)
            if object_id not in objects or depth > 20:
                raise ModelError(f"bad object reference {object_id}")
            found = objects[object_id]
            if found.get("type", "model") != "model":
                return []
            points, result = [], []
            for e in found.iter():
                kind = local(e.tag)
                if kind == "vertex":
                    points.append(tuple(float(e.get(axis)) * scale for axis in "xyz"))
                elif kind == "triangle":
                    corners = [int(e.get(v)) for v in ("v1", "v2", "v3")]
                    if min(corners) < 0:
                        raise ModelError("bad triangle")
                    result.append(tuple(points[i] for i in corners))
                elif kind == "component":
                    m = matrix(e.get("transform"))
                    m = m[:9] + tuple(v * scale for v in m[9:])
                    child = triangles(part_path(e, name), e.get("objectid"), depth + 1)
                    result += [tuple(move(p, m) for p in t) for t in child]
            return result

        main = next((n for n in sizes if n.lower() == "3d/3dmodel.model"), None)
        if not main:
            raise ModelError("no 3D/3dmodel.model inside")
        root, _, scale = load(main)
        placed = {}
        for number, item in enumerate((e for e in root.iter() if local(e.tag) == "item"), 1):
            m = matrix(item.get("transform"))
            m = m[:9] + tuple(v * scale for v in m[9:])
            found = triangles(part_path(item, main), item.get("objectid"))
            placed[f"object {number}"] = [tuple(move(p, m) for p in t) for t in found]
        return placed


def measure(triangles, angle):
    """Size, mesh errors, bed contact and unsupported slope area of one object."""
    if not triangles:
        raise ModelError("no triangles")
    if not all(math.isfinite(c) for t in triangles for p in t for c in p):
        raise ModelError("invalid coordinates")
    low = [min(p[i] for t in triangles for p in t) for i in range(3)]
    high = [max(p[i] for t in triangles for p in t) for i in range(3)]
    edges = collections.Counter()
    volume = contact = overhang = 0.0
    limit = -math.sin(math.radians(angle)) - 1e-6
    for a, b, c in triangles:
        ka, kb, kc = (tuple(round(v, 4) for v in p) for p in (a, b, c))
        if len({ka, kb, kc}) == 3:
            edges.update(((ka, kb), (kb, kc), (kc, ka)))
        a, b, c = (tuple(p[i] - low[i] for i in range(3)) for p in (a, b, c))
        u, v = [b[i] - a[i] for i in range(3)], [c[i] - a[i] for i in range(3)]
        n = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
        double_area = math.sqrt(sum(i * i for i in n))
        volume += sum(a[i] * n[i] for i in range(3)) / 6
        if double_area and n[2] / double_area < limit:
            if max(a[2], b[2], c[2]) < 0.05:
                contact += double_area / 2
            else:
                overhang += double_area / 2
    return {
        "size": [high[i] - low[i] for i in range(3)],
        "bad_edges": sum(1 for (p, q), n in edges.items() if edges.get((q, p), 0) != n),
        "volume": volume,
        "contact": contact,
        "overhang": overhang,
    }


def review(result, bed, brim, margin):
    """Return (problems, things to look at)."""
    problems, notes = [], []
    x, y, z = result["size"]
    room = 2 * (brim + margin)
    if z > bed[2]:
        problems.append(f"too tall: {z:.1f} mm, printer height is {bed[2]:g}")
    if x + room > bed[0] or y + room > bed[1]:
        problems.append(
            f"does not fit this way: needs {x + room:.1f} x {y + room:.1f} mm with brim and margin, "
            f"bed is {bed[0]:g} x {bed[1]:g}; try turning it, a smaller brim or a split"
        )
    if max(x, y, z) < 5:
        problems.append("very small: the file may be in inches or meters")
    if result["bad_edges"]:
        problems.append(f"mesh is not closed or consistent: {result['bad_edges']} bad edges; repair it first")
    elif result["volume"] <= 0:
        problems.append("mesh is inside out")
    if x * y * z > 0 and result["volume"] > 0.98 * x * y * z:
        notes.append("solid block with no hollow: check that this is the shape you want")
    if result["contact"] < 1:
        notes.append("almost no flat contact with the bed: turn it, or add a base or support")
    elif z > 4 * math.sqrt(result["contact"]):
        notes.append("tall for its contact area: use a brim and check that it cannot tip")
    if result["overhang"] > 1:
        notes.append("steep undersides: look at them in the preview, turn the part or add support")
    return problems, notes


def main(argv=None):
    parser = argparse.ArgumentParser(description="Check an STL or 3MF before slicing.")
    parser.add_argument("model")
    parser.add_argument("--bed", nargs=3, type=float, required=True, metavar=("X", "Y", "Z"), help="mm")
    parser.add_argument("--brim", type=float, default=0, help="mm per side")
    parser.add_argument("--margin", type=float, default=2, help="free mm per side")
    parser.add_argument("--angle", type=float, default=45, help="overhang limit, degrees from vertical")
    args = parser.parse_args(argv)
    if min(args.bed) <= 0 or args.brim < 0 or args.margin < 0 or not 0 < args.angle < 90:
        parser.error("sizes must be positive and the angle between 0 and 90")
    try:
        if args.model.lower().endswith(".3mf"):
            objects = read_3mf(args.model)
        elif args.model.lower().endswith(".stl"):
            objects = {"model (STL has no unit, read as mm)": read_stl(args.model)}
        else:
            raise ModelError("use an .stl or .3mf file")
        if not objects:
            raise ModelError("nothing is placed on the plate")
        results = {name: measure(found, args.angle) for name, found in objects.items()}
    except (ModelError, OSError, ValueError, TypeError, IndexError, RuntimeError, NotImplementedError,
            zipfile.BadZipFile, ET.ParseError) as error:
        print(f"CANNOT READ: {error}")
        return 2
    failed = False
    for name, result in results.items():
        problems, notes = review(result, args.bed, args.brim, args.margin)
        failed |= bool(problems)
        print(name)
        print("  size: {:.2f} x {:.2f} x {:.2f} mm".format(*result["size"]))
        print(f"  solid volume: {abs(result['volume']) / 1000:.1f} cm3 (not the print weight)")
        print(f"  flat bed contact: {result['contact']:.0f} mm2; past {args.angle:g} deg: {result['overhang']:.0f} mm2")
        for text in problems:
            print(f"  PROBLEM: {text}")
        for text in notes:
            print(f"  LOOK: {text}")
    print("PROBLEMS FOUND" if failed else "OK: no problem found by these checks")
    print("Not checked: wall thickness, strength, fit between parts, slicer settings.")
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
