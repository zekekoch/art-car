#!/usr/bin/env python3
"""1:12 print files: one car base, two sets of pods, and the cloverleaf roof.

    pip install manifold3d trimesh numpy networkx lxml
    python3 make_chairs_print.py

Writes print/*.3mf, one file per plate, each laid out for a 256 x 256 mm bed
(Bambu X1, P1 and A1). Everything is built from the same geometry as the 3D
viewers (make_chairs.py, ../receivers/make_receivers.py), scaled 1:12.

  base-body.3mf        the frame with the receiver notches and the two rear roof-post
                       sockets; turned to the bed diagonal because it is 258 mm long
  base-receivers.3mf   its eight receivers (glue into the notches; same parts as
                       ../receivers/print-A.3mf) and the six roof-post brackets that
                       glue to the outside of the rail (four) and the front face (two)
  disc-pods-1/2.3mf    chair 1 with disc canopies: six pods, arms printed on
  disc-canopies.3mf    their six discs
  devo-pods-1/2.3mf    chair 2, devo hat: six pods
  devo-canopies.3mf    their six stepped canopies
  roof-1..4.3mf        the cloverleaf in four quarters, printed top face down, and
                       its eight posts

Fit, all from ../receivers (the same numbers as the printed tongues):
  - Each pod's arms are printed tongues: the receiver bore less 0.25 mm a side,
    a 1 mm stop collar on the top and both sides where the arm meets the
    receiver mouth, and a 2.0 mm cross hole for a 1.75 mm filament pin 2 in
    (4.2 mm) inside the mouth. Slide the pod in until the collar stops, push the pin.
  - The canopy post is printed on the pod, ending in a peg; the canopy has a socket
    under it (0.2 mm clearance). Glue it, or leave it loose to swap canopies.
  - Roof posts are 2 in (4.2 mm) rods printed lying down; they drop 1.5 in
    (3.2 mm) into the base sockets and the bosses under the roof.

Printing: pods stand on their arms with the floor 1-2 mm up, and the curved
posts lean out, so turn on tree supports for the pods. Canopies, roof quarters,
posts and the base print without supports. Glue the roof quarters edge to edge
(a strip of tape under the joint while it sets).
"""
import math
import sys
from pathlib import Path

import numpy as np
import trimesh
from manifold3d import CrossSection, Manifold, OpType

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
import make_chairs as C  # noqa: E402

R, BM = C.R, C.BM
def box(x0, x1, y0, y1, z0, z1):
    """BM.box with every axis sorted."""
    (x0, x1), (z0, z1) = sorted((x0, x1)), sorted((z0, z1))
    return BM.box(x0, x1, y0, y1, z0, z1)


SCALE = BM.SCALE
mm = BM.inch
OUT = HERE / "print"
BED, GAP = 250.0, 4.0                    # usable bed and spacing, mm
CLEAR = mm(0.2)                          # socket clearance, in inches of car
PEG = 1.5                                # canopy peg length, in


# ================================================================== pod arms
def printed_arm(p, a):
    """The arm as a printable tongue joined to the pod floor, in car inches (world)."""
    tw, th = R.tongue_section_in()
    zc = R.DECK + R.REC_H / 2
    z0, z1 = zc - th / 2, zc + th / 2
    floor_bot = C.FT - R.DECK_PLY
    col, col_len = mm(R.P_COLLAR_MM), mm(R.P_COLLAR_LEN_MM)
    r_pin = mm(R.P_PIN_MM) / 2
    if a["kind"] == "lateral":
        s, x = a["side"], a["x"]
        mouth = s * R.hw(x)
        y_in = s * (R.hw(x) - R.ENGAGE)
        y_out = s * (R.OPEN_Y + R.arc_v(p, a["u"]) - 1)
        bar = box(x - tw / 2, x + tw / 2, y_in, y_out, z0, z1)
        collar = box(x - tw / 2 - col, x + tw / 2 + col, mouth, mouth + s * col_len, z0, z1 + col)
        web = box(x - tw / 2, x + tw / 2, mouth, y_out, z0 + 0.01, floor_bot + 0.3)
        pin = (Manifold.cylinder(tw * 3, r_pin, r_pin, 24, True).rotate([0, 90, 0])
               .translate([x, mouth - s * R.PIN_IN, zc]))
    else:
        y = a["y"]
        if a["mouth"] == "front":
            mouth, x_in, x_out, d = 0.0, R.ENGAGE, p["base"][0] + 1, -1
        else:
            mouth, x_in, x_out, d = R.L, R.L - R.ENGAGE, p["base"][0] + R.arc_v(p, a["u"]) - 1, 1
        bar = box(x_in, x_out, y - tw / 2, y + tw / 2, z0, z1)
        collar = box(mouth, mouth + d * col_len, y - tw / 2 - col, y + tw / 2 + col, z0, z1 + col)
        web = box(mouth, x_out, y - tw / 2, y + tw / 2, z0 + 0.01, floor_bot + 0.3)
        pin = (Manifold.cylinder(tw * 3, r_pin, r_pin, 24, True).rotate([90, 0, 0])
               .translate([mouth - d * R.PIN_IN, y, zc]))
    return (bar + collar + web) - pin


# ============================================================ pods, canopies
UNDER_FLOOR = {"mirror", "chrome"}        # skirts below the floor: left off the print


def post_end(p):
    """World (x, y) of the top of the curved post (same formula as make_chairs)."""
    rb = p["hw"] - C.WALL_T / 2
    side = math.radians(35.0)
    bx, by = rb * math.sin(side), p["leg"] + rb * math.cos(side)
    ex, ey = 0.45 * bx, p["leg"] + 0.45 * (by - p["leg"])
    return C.world_xy(p, ex, ey)


def split_pod(p, build):
    res = build(p)
    parts = res[0] if isinstance(res, tuple) else res
    cz = C.CANOPY_Z[p["name"]]
    solid = Manifold.batch_boolean([m for k, m in parts.items() if k not in UNDER_FLOOR and not m.is_empty()],
                                   OpType.Add)
    big = 400.0
    below = solid ^ box(-big, big, -big, big, -10, cz)
    above = solid ^ box(-big, big, -big, big, cz, 300)
    ex, ey = post_end(p)
    r = C.POST_D / 2
    peg = Manifold.cylinder(PEG, r * 0.8, r * 0.8, 24).translate([ex, ey, cz - 0.01])
    sock = Manifold.cylinder(PEG + 0.2, r * 0.8 + CLEAR, r * 0.8 + CLEAR, 24).translate([ex, ey, cz - 0.1])
    pod = below + peg
    for a in p["arms"]:
        pod = pod + printed_arm(p, a)
    return pod, above - sock


# ================================================================ base, roof
def build_base(o):
    """Body with the two rear sockets on top; the six brackets that hang off its sides
    and front are separate parts (the body only just fits the bed diagonal as it is)."""
    body = BM.build_body(R.notch_boxes(o))
    brackets, rear, holes = [], [], []
    for x, y, k in C.roof_post_spots(o):
        r = C.POST_OD / 2 + CLEAR
        hole = Manifold.cylinder(10, r, r, 24).translate([x, y, C.post_foot(k)])
        if k == "rear":
            rear.append(C.post_socket(x, y, k))
            holes.append(hole)
        else:
            brackets.append((k, C.post_socket(x, y, k) - hole))
    # the first tube clips the (estimated) steering block by 2 in, as ../receivers/README.md says;
    # in the print the block gives way so the receiver and the tongue inside it fit
    tubes = [box(*R.footprint(r), R.DECK, R.DECK + R.REC_H + 0.01) for r in o["receivers"]]
    base = (Manifold.batch_boolean([body] + rear, OpType.Add)
            - Manifold.batch_boolean(holes + tubes, OpType.Add))
    recs = [R.build_receiver(r) for r in o["receivers"]]
    return base, recs, brackets


def build_roof_print(o):
    """The cloverleaf, upside down (top face on the bed), cut in four, with post bosses."""
    parts, info = C.build_roof(o)
    roof = parts["roof"] + parts["rim"]
    # panels as a shallow engraving in the top face instead of standing proud
    panels = parts["solar"].translate([0, 0, -0.15 - 0.2])
    roof = roof - panels
    z_under = C.ROOF_TOP - C.ROOF_RIM
    bosses, holes = [], []
    for x, y, k in C.roof_post_spots(o):
        bosses.append(Manifold.cylinder(C.ROOF_RIM - C.ROOF_SKIN + 0.01, 1.75, 1.75, 32).translate([x, y, z_under]))
        r = C.POST_OD / 2 + CLEAR
        holes.append(Manifold.cylinder(C.POST_SOCKET + 0.1, r, r, 24).translate([x, y, z_under - 0.1]))
    roof = (roof + Manifold.batch_boolean(bosses, OpType.Add)) - Manifold.batch_boolean(holes, OpType.Add)
    bb = roof.bounding_box()
    x_mid = (bb[0] + bb[3]) / 2
    big = 400.0
    quarters = []
    for xs in ((-big, x_mid), (x_mid, big)):
        for ys in ((0, big), (-big, 0)):
            quarters.append(roof ^ box(xs[0], xs[1], ys[0], ys[1], 0, 300))
    posts = []
    for x, y, k in C.roof_post_spots(o):
        length = (z_under + C.POST_SOCKET) - C.post_foot(k)
        posts.append(length)
    return quarters, posts


# ================================================================== layout
def to_print(m, flip=False, rot_z=0.0):
    """Car inches to a printable mm mesh resting on z = 0."""
    if flip:
        m = m.rotate([180, 0, 0])
    if rot_z:
        m = m.rotate([0, 0, rot_z])
    t = C.to_mesh(m.scale([SCALE] * 3))
    t.apply_translation(-t.bounds[0])
    return t


def rod(length_in):
    d = C.POST_OD * SCALE
    m = Manifold.cylinder(length_in * SCALE, d / 2, d / 2, 24).rotate([0, 90, 0])
    t = C.to_mesh(m)
    t.apply_translation(-t.bounds[0])
    return t


def pack(meshes, name):
    """Shelf-pack onto as many 250 mm plates as needed; one 3MF per plate."""
    items = []
    for label, t in meshes:
        e = t.extents
        if e[0] > BED or e[1] > BED:
            raise SystemExit(f"{name}: {label} is {e[0]:.0f} x {e[1]:.0f} mm, too big for the bed")
        if e[1] > e[0] and e[1] <= BED:          # long side along x
            t = t.copy()
            t.apply_transform(trimesh.transformations.rotation_matrix(math.pi / 2, [0, 0, 1]))
            t.apply_translation(-t.bounds[0])
        items.append((label, t))
    items.sort(key=lambda it: -it[1].extents[1])
    plates, cur, x, y, row_h = [], [], 0.0, 0.0, 0.0
    for label, t in items:
        w, h = t.extents[0], t.extents[1]
        if x + w > BED:
            x, y, row_h = 0.0, y + row_h + GAP, 0.0
        if y + h > BED:
            plates.append(cur)
            cur, x, y, row_h = [], 0.0, 0.0, 0.0
        t = t.copy()
        t.apply_translation([x, y, 0])
        cur.append((label, t))
        x += w + GAP
        row_h = max(row_h, h)
    if cur:
        plates.append(cur)
    files = []
    for i, plate in enumerate(plates, 1):
        scene = trimesh.Scene()
        for label, t in plate:
            scene.add_geometry(t, node_name=label, geom_name=label)
        fn = f"{name}-{i}.3mf" if len(plates) > 1 else f"{name}.3mf"
        scene.export(OUT / fn)
        files.append((fn, [lbl for lbl, _ in plate]))
    return files


def pack_round(meshes, name):
    """Round canopies: two big ones on one diagonal of a plate, two small in the
    other corners (a plain shelf pack only gets one 127 mm disc per plate)."""
    big = [m for m in meshes if max(m[1].extents[:2]) > 110]
    small = [m for m in meshes if max(m[1].extents[:2]) <= 110]
    plates = []
    while big or small:
        plate = []
        for corner in ((0, 0), (1, 1)):
            if big:
                plate.append((big.pop(0), corner))
        for corner in ((1, 0), (0, 1)):
            if small:
                plate.append((small.pop(0), corner))
        plates.append(plate)
    files = []
    for i, plate in enumerate(plates, 1):
        scene = trimesh.Scene()
        for (label, t), (cx, cy) in plate:
            t = t.copy()
            w, h = t.extents[:2]
            t.apply_translation([cx * (BED - w), cy * (BED - h), 0])
            scene.add_geometry(t, node_name=label, geom_name=label)
        fn = f"{name}-{i}.3mf" if len(plates) > 1 else f"{name}.3mf"
        scene.export(OUT / fn)
        files.append((fn, [lbl for (lbl, _), _ in plate]))
    return files


def hull2d(pts):
    """Convex hull (counter-clockwise) of 2D points, monotone chain."""
    pts = sorted(set(map(tuple, np.round(pts, 2))))
    def half(seq):
        out = []
        for p in seq:
            while len(out) >= 2 and (out[-1][0] - out[-2][0]) * (p[1] - out[-2][1]) - (out[-1][1] - out[-2][1]) * (p[0] - out[-2][0]) <= 0:
                out.pop()
            out.append(p)
        return out
    lo, hi = half(pts), half(pts[::-1])
    return np.array(lo[:-1] + hi[:-1])


def inside(h, pts, margin=0.5):
    """Which of pts lie inside convex polygon h by more than margin mm."""
    ok = np.ones(len(pts), bool)
    for a, b in zip(h, np.roll(h, -1, axis=0)):
        e = b - a
        n = np.array([-e[1], e[0]]) / (np.hypot(*e) or 1)
        ok &= (pts - a) @ n > margin
    return ok


def check_overlaps(fn):
    """Fail if two parts on a plate overlap in plan, or the plate is over the bed."""
    scene = trimesh.load(OUT / fn)
    geoms = list(scene.geometry.values()) if hasattr(scene, "geometry") else [scene]
    hulls = []
    for g in scene.graph.nodes_geometry if hasattr(scene, "graph") else []:
        tf, gname = scene.graph[g]
        v = trimesh.transform_points(scene.geometry[gname].vertices, tf)[:, :2]
        hulls.append((g, hull2d(v), v))
    for i in range(len(hulls)):
        for j in range(len(hulls)):
            if i != j and inside(hulls[i][1], hulls[j][2]).any():
                raise SystemExit(f"{fn}: {hulls[i][0]} and {hulls[j][0]} overlap")
    allv = np.vstack([h[2] for h in hulls])
    span = allv.max(0) - allv.min(0)
    if span.max() > 256:
        raise SystemExit(f"{fn}: {span} mm is over the bed")
    return span


def main():
    OUT.mkdir(exist_ok=True)
    o = R.layout("A")
    report = []

    base, recs, brackets = build_base(o)
    # 258 mm long: turn it to whichever angle near the bed diagonal fits best
    best = min(range(25, 66), key=lambda a: max(to_print(base, rot_z=a).extents[:2]))
    body = to_print(base, rot_z=best)
    if max(body.extents[:2]) > 255.5:
        raise SystemExit(f"base body {body.extents[:2]} does not fit a 256 mm bed")
    scene = trimesh.Scene()
    scene.add_geometry(body, node_name="base body", geom_name="base body")
    scene.export(OUT / "base-body.3mf")
    report.append(("base-body.3mf", [f"base body, turned {best} degrees ({body.extents[0]:.0f} x {body.extents[1]:.0f} mm)"]))
    rec_meshes = []
    for i, (r, m) in enumerate(zip(o["receivers"], recs), 1):
        m2 = m.rotate([0, 90, 0]) if r["kind"] == "lateral" else m.rotate([90, 0, 0])
        rec_meshes.append((f"receiver {i}", to_print(m2)))
    rec_meshes += [(f"post bracket {i} ({k})", to_print(m)) for i, (k, m) in enumerate(brackets, 1)]
    report += pack(rec_meshes, "base-receivers")

    for name, build in (("disc", C.build_por_disc), ("devo", C.build_devo)):
        pods, canopies = [], []
        for p in o["pods"]:
            pod, canopy = split_pod(p, build)
            pods.append((f"{name} pod {p['name']}", to_print(pod)))
            canopies.append((f"{name} canopy {p['name']}", to_print(canopy)))
        report += pack(pods, f"{name}-pods")
        report += pack_round(canopies, f"{name}-canopies")

    quarters, posts = build_roof_print(o)
    q = [(f"roof quarter {i}", to_print(m, flip=True)) for i, m in enumerate(quarters, 1)]
    q += [(f"roof post {i}", rod(L)) for i, L in enumerate(posts, 1)]
    report += pack(q, "roof")

    lines = []
    for fn, labels in report:
        w, h = check_overlaps(fn)
        lines.append(f"{fn} ({w:.0f} x {h:.0f} mm): {', '.join(labels)}")
    (OUT / "contents.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
