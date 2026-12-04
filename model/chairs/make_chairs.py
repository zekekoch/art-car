#!/usr/bin/env python3
"""Two chair (pod) designs on the option A receivers.

    pip install manifold3d trimesh numpy
    python3 make_chairs.py

Takes the frame, receivers, arms and pod positions from ../receivers/make_receivers.py
(option A, decided 3 December 2026) and puts a chair on every pod:

  por    Plan of record (loveseat.md, plan/pods.html): U pod, faceted lit wall of
         light modules, padded fabric band at rim height (25 in over the pod floor),
         seat 17 in to the cushion and 20 in deep against the back, consoles at
         both ends of the arc, mirror skirt under the floor.
  disc   Chair 1 with chair 2's per-pod canopies, each one flat aluminium disc with a
         lit edge and flex panels on top instead of the stepped pyramid.
  devo   Selina's "devo hat" sketch (sketches/devo-hat.png): the same U footprint
         and seat, but the tub is stepped bands that widen toward the top with a lit
         gap between each, a chrome band at the foot, a dark padded rim, and a curved
         post from the back of the tub up to a round stepped canopy with a solar
         disc on top.

Writes, in real inches:
    por.js, disc.js, devo.js  data for the 3D viewer in index.html (../base-vehicle/viewer.js)
    assembled-por.stl, assembled-disc.stl, assembled-devo.stl
    summary.json            heights, canopy sizes and clearances quoted in README.md

Everything below is a first massing model: the seat, wall and canopy numbers are
taken from loveseat.md and the sketch, not engineered. The receivers inherit the
estimates in measurements.json.
"""
import base64
import json
import math
import sys
from pathlib import Path

import numpy as np
import trimesh
from manifold3d import CrossSection, Manifold, OpType

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE / "../receivers"))
sys.path.insert(0, str(HERE / "../base-vehicle"))
import make_receivers as R  # noqa: E402
import make_base_model as BM  # noqa: E402

box = BM.box
MITER = BM.JoinType.Miter
ROUND = BM.JoinType.Round
FT = R.DECK_TOP                     # pod floor top = deck top over the receivers

# ----------------------------------------------------------- shared seat numbers
SEAT_PAN = 13.0                     # top of the seat pan above the pod floor
SEAT = 17.0                         # uncompressed cushion
SEAT_DEPTH = 20.0                   # from the back face, along the pod's centre line
BACK_T = 2.0                        # back cushion
WALL_T = 2.0                        # light-module depth (por) / tub wall (devo)
RIM = R.RIM                         # 25 in over the pod floor
CONSOLE_D = 4.5                     # console depth, in from the back face
CONSOLE_DEG = 70.0                  # past this angle off the pod's centre line the arc is console

# --------------------------------------------------------------- devo-hat numbers
BANDS = 4                           # stepped bands from floor to rim
BAND_STEP = 1.25                    # each band this much wider than the one below
GAP = 0.75                          # lit groove between bands
CHROME_H = 4.0                      # chrome foot band below the pod floor
ROLL_W, ROLL_H = 3.0, 2.5           # dark padded rim
POST_D = 2.5                        # curved post (2.5 in OD tube)
# canopy: tiers of (radius, height) from the bottom up, then the solar disc
CANOPY_TIERS = [(30.0, 1.5), (30.0, 3.0), (25.0, 3.0), (20.0, 3.0), (14.5, 2.5)]
SOLAR_R, SOLAR_T = 13.5, 0.4
# canopy underside above the ground, per pod, staggered like the sketch so neighbours can overlap
# (the side pods sit on the outer rail only, so side canopies clear each other by 7 in; the
#  rear pod's canopy overlaps its neighbours by 4.5 in and sits 8 in under them)
CANOPY_Z = {"front left": 100.0, "front right": 100.0, "rear left": 100.0, "rear right": 100.0,
            "driver": 96.0, "rear end": 92.0}
CANOPY_SCALE = {"driver": 0.8, "rear end": 0.8}   # end pods get a 48 in canopy, sides 60 in

COL = {"seat": 0x3a3d46, "cushion": 0x4a4e5a, "fabric": 0x2f3340, "module": 0xf2e6c9,
       "console": 0xd9c7a3, "floor": 0x8a7a63, "aluminium": 0xc3cad2, "rim": 0xffb860, "mirror": 0xc9d2dc, "red": 0xd8321e, "glow": 0xffa040,
       "chrome": 0xd7dde4, "post": 0x22262e, "canopy_under": 0x2a2e36, "solar": 0x1d2c55}


# ======================================================================= helpers
def u_outline(p, n=40, grow=0.0):
    """U outline of a pod in local (u, v), grown outward by `grow` (arc and legs)."""
    hwp, leg = p["hw"] + grow, p["leg"]
    pts = [(-hwp, 0.0), (-hwp, leg)]
    for i in range(1, n):
        a = math.pi - math.pi * i / n
        pts.append((hwp * math.cos(a), leg + hwp * math.sin(a)))
    pts += [(hwp, leg), (hwp, 0.0)]
    return CrossSection([pts[::-1]])


def ring(cs_outer, t):
    return cs_outer - cs_outer.offset(-t, MITER)


def open_end_cut(p, z0, z1, grow=0.0, t=WALL_T):
    """Removes the straight run of a ring along the open end (v = 0), so the wall is a U.

    `grow` and `t` are the ring's: the cut spans between the inner faces of its two legs
    and reaches past the ring's thickness, so nothing crosses the riders' way in."""
    half = p["hw"] + grow - t + 0.01
    return box(-half, half, -20, t + 1.0, z0, z1)


def place(p, m):
    """Local pod coordinates (u, v, z above the pod floor) to world."""
    dx, dy = p["dir"] if p["name"] != "rear end" else (1, 0)
    ang = math.degrees(math.atan2(dy, dx)) - 90
    bx, by = p["base"]
    return m.rotate([0, 0, ang]).translate([bx, by, FT])


def world_xy(p, u, v):
    dx, dy = p["dir"] if p["name"] != "rear end" else (1, 0)
    ux, uy = dy, -dx
    bx, by = p["base"]
    return bx + u * ux + v * dx, by + u * uy + v * dy


def sector(p, deg_lo, deg_hi, r_out):
    """Pie slice of the arc between two angles off the pod's centre line (0 = straight out)."""
    pts = [(0.0, p["leg"])]
    for i in range(25):
        a = math.radians(deg_lo + (deg_hi - deg_lo) * i / 24)
        pts.append((r_out * math.sin(a), p["leg"] + r_out * math.cos(a)))
    signed = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1]))
    return CrossSection([pts if signed > 0 else pts[::-1]])


def tube_path(points, d, segs=16):
    """A round tube through a list of 3D points: hull of spheres pairwise."""
    r = d / 2
    parts = []
    for a, b in zip(points[:-1], points[1:]):
        sa = Manifold.sphere(r, segs).translate(list(a))
        sb = Manifold.sphere(r, segs).translate(list(b))
        parts.append(Manifold.batch_hull([sa, sb]))
    return Manifold.batch_boolean(parts, OpType.Add)


def bezier(p0, p1, p2, p3, n=24):
    out = []
    for i in range(n + 1):
        t = i / n
        a, b, c, d = (1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * t * t * (1 - t), t ** 3
        out.append(tuple(a * p0[k] + b * p1[k] + c * p2[k] + d * p3[k] for k in range(3)))
    return out


# ================================================================== the seat (both)
def build_seat(p, inset):
    """Seat pan and cushion against the back, plus the back cushion and the two consoles.

    `inset` is how far in from the pod outline the back face of the back cushion is."""
    back = u_outline(p, grow=-inset)                    # back face of the back cushion
    seat_back = back.offset(-BACK_T, MITER)             # where the seat cushion meets it
    v_front = p["leg"] + p["hw"] - inset - SEAT_DEPTH   # front chord of the seat
    keep = CrossSection.square([4 * p["hw"], 4 * p["hw"]]).translate([-2 * p["hw"], v_front])
    seat_cs = seat_back ^ keep
    cons = ((sector(p, CONSOLE_DEG, 100, p["hw"] + 1) + sector(p, -100, -CONSOLE_DEG, p["hw"] + 1))
            ^ (back - back.offset(-CONSOLE_D, MITER)))
    seat_cs = seat_cs - cons
    pan = seat_cs.extrude(SEAT_PAN)
    cushion = seat_cs.offset(-0.3, ROUND).extrude(SEAT - SEAT_PAN).translate([0, 0, SEAT_PAN])
    back_cs = (back - seat_back) - cons
    back_c = back_cs.extrude(RIM - SEAT_PAN - 1.0).translate([0, 0, SEAT_PAN])
    consoles = cons.extrude(RIM)
    return pan, cushion + back_c, consoles


# ================================================================= plan of record
def build_por(p):
    n_facets = 6
    outer = u_outline(p, n=n_facets)
    floor = outer.extrude(R.DECK_PLY).translate([0, 0, -R.DECK_PLY])
    wall = (ring(outer, WALL_T).extrude(RIM - 2.0) - open_end_cut(p, -1, RIM))
    band = (ring(outer.offset(0.25, MITER), WALL_T + 0.75).extrude(2.0).translate([0, 0, RIM - 2.0])
            - open_end_cut(p, RIM - 3, RIM + 1, 0.25, WALL_T + 0.75))
    skirt = (ring(outer.offset(0.25, MITER), 0.25).extrude(4.0).translate([0, 0, -R.DECK_PLY - 4.0])
             - open_end_cut(p, -10, 1, 0.25, 0.25))
    pan, cushions, consoles = build_seat(p, WALL_T)
    return {
        "floor": place(p, floor), "module": place(p, wall), "fabric": place(p, band + cushions),
        "seat": place(p, pan), "console": place(p, consoles), "mirror": place(p, skirt),
    }


# ======================================================================= devo hat
def build_devo(p):
    floor_cs = u_outline(p, grow=-(BANDS - 1) * BAND_STEP)   # inside the narrowest band
    floor = floor_cs.extrude(R.DECK_PLY).translate([0, 0, -R.DECK_PLY])
    band_h = (RIM - ROLL_H) / BANDS
    reds, glows = [], []
    for i in range(BANDS):
        grow = (i - (BANDS - 1)) * BAND_STEP          # top band = pod outline, lower ones step in
        cs = u_outline(p, grow=grow)
        z0 = i * band_h - (R.DECK_PLY if i == 0 else 0)
        h = band_h - GAP + (R.DECK_PLY if i == 0 else 0)
        reds.append(ring(cs, WALL_T).extrude(h).translate([0, 0, z0]) - open_end_cut(p, -5, RIM + 5, grow))
        g = ring(u_outline(p, grow=grow - 0.15), WALL_T - 0.3).extrude(GAP).translate([0, 0, z0 + h])
        glows.append(g - open_end_cut(p, -5, RIM + 5, grow - 0.15, WALL_T - 0.3))
    base_grow = -(BANDS - 1) * BAND_STEP - 1.0
    chrome = (ring(u_outline(p, grow=base_grow), WALL_T).extrude(CHROME_H)
              .translate([0, 0, -R.DECK_PLY - CHROME_H]) - open_end_cut(p, -20, 1, base_grow))
    roll_cs = ring(u_outline(p, grow=0.5), ROLL_W)
    roll = roll_cs.offset(-0.4, ROUND).offset(0.4, ROUND).extrude(ROLL_H).translate([0, 0, RIM - ROLL_H])
    roll = roll - open_end_cut(p, RIM - 5, RIM + 5, 0.5, ROLL_W)
    pan, cushions, consoles = build_seat(p, WALL_T + 0.5)

    # canopy, round, centred on the arc centre
    cz = CANOPY_Z[p["name"]] - FT                      # underside, above the pod floor
    c_parts, z = [], cz
    k = CANOPY_SCALE.get(p["name"], 1.0)
    for i, (r, h) in enumerate(CANOPY_TIERS):
        r *= k
        c_parts.append((i, Manifold.cylinder(h, r, r * (0.97 if i else 1.0), 96).translate([0, p["leg"], z])))
        z += h
    under = [m for i, m in c_parts if i == 0]
    tiers = [m for i, m in c_parts if i > 0]
    solar = Manifold.cylinder(SOLAR_T, SOLAR_R * k, SOLAR_R * k, 96).translate([0, p["leg"], z])
    canopy_top = z + SOLAR_T

    # curved post: up from the back of the tub, sweeping in to the canopy's underside
    rb = p["hw"] - WALL_T / 2
    side = math.radians(35.0)                           # off the centre line, so it misses the riders' heads
    bx, by = rb * math.sin(side), p["leg"] + rb * math.cos(side)
    ex, ey = 0.45 * bx, p["leg"] + 0.45 * (by - p["leg"])
    post = tube_path(bezier((bx, by, RIM - 6), (bx * 1.35, by + 0.35 * (by - p["leg"]), RIM + 30),
                            (ex * 1.6, ey + 0.4 * (by - p["leg"]), cz - 8), (ex, ey, cz + 0.5)), POST_D)
    return {
        "floor": place(p, floor), "red": place(p, Manifold.batch_boolean(reds + tiers, OpType.Add)),
        "glow": place(p, Manifold.batch_boolean(glows, OpType.Add)), "chrome": place(p, chrome),
        "fabric": place(p, roll + cushions), "seat": place(p, pan + consoles), "post": place(p, post),
        "canopy_under": place(p, Manifold.batch_boolean(under, OpType.Add)), "solar": place(p, solar),
    }, {"canopy_underside": CANOPY_Z[p["name"]], "canopy_top": round(canopy_top + FT, 2),
        "canopy_centre": [round(v, 2) for v in world_xy(p, 0, p["leg"])],
        "canopy_diameter": round(2 * CANOPY_TIERS[0][0] * k, 1),
        "solar_area_sqft": round(math.pi * (SOLAR_R * k) ** 2 / 144, 2)}


# ============================================= plan of record with disc canopies
# Zeke, 4 Dec 2026: chair 1 with chair 2's per-pod canopy, but one flat disc instead of
# the stepped pyramid. Same post, heights and sizes as the devo hat; the disc is aluminium
# with a lit edge like the cloverleaf's fascia, and carries rectangular flex panels
# (two 41 x 21 on a 60 in disc, one on a 48 in disc).
DISC_T = 3.0


def build_por_disc(p):
    parts = build_por(p)
    cz = CANOPY_Z[p["name"]] - FT
    k = CANOPY_SCALE.get(p["name"], 1.0)
    r = CANOPY_TIERS[0][0] * k
    c = (0.0, p["leg"])
    body = Manifold.cylinder(DISC_T - 0.4, r - 0.15, r - 0.15, 96).translate([c[0], c[1], cz + 0.2])
    skin = (Manifold.cylinder(0.2, r, r, 96).translate([c[0], c[1], cz])
            + Manifold.cylinder(0.2, r, r, 96).translate([c[0], c[1], cz + DISC_T - 0.2]))
    edge = (Manifold.cylinder(DISC_T - 0.4, r, r, 96) - Manifold.cylinder(DISC_T, r - 0.15, r - 0.15, 96)
            .translate([0, 0, -0.2])).translate([c[0], c[1], cz + 0.2])
    n = 2 if k == 1.0 else 1
    panels = []
    for i in range(n):
        y0 = c[1] - n * PANEL[1] / 2 - (n - 1) * 0.25 + i * (PANEL[1] + 0.5)
        panels.append(box(-PANEL[0] / 2, PANEL[0] / 2, y0, y0 + PANEL[1], cz + DISC_T, cz + DISC_T + 0.15))
    rb = p["hw"] - WALL_T / 2
    side = math.radians(35.0)
    bx, by = rb * math.sin(side), p["leg"] + rb * math.cos(side)
    ex, ey = 0.45 * bx, p["leg"] + 0.45 * (by - p["leg"])
    post = tube_path(bezier((bx, by, RIM - 6), (bx * 1.35, by + 0.35 * (by - p["leg"]), RIM + 30),
                            (ex * 1.6, ey + 0.4 * (by - p["leg"]), cz - 8), (ex, ey, cz + 0.5)), POST_D)
    parts.update({"aluminium": place(p, body), "canopy_under": place(p, skin), "rim": place(p, edge),
                  "solar": place(p, Manifold.batch_boolean(panels, OpType.Add)), "post": place(p, post)})
    return parts, {"canopy_underside": CANOPY_Z[p["name"]], "canopy_top": round(cz + DISC_T + FT, 2),
                   "canopy_centre": [round(v, 2) for v in world_xy(p, 0, p["leg"])],
                   "canopy_diameter": round(2 * r, 1), "panels": n}



# ===================================================== cloverleaf roof (chair 1)
# plan/roof.html (rev 13 Sep 2026): six leaves of r 32 over the pods, rim top 102 in,
# 3 in lit fascia, twelve 41 x 21 flex panels (two per leaf), eight posts, aluminium.
# Refitted here to the option A pods: leaves centred on each pod's arc centre, the middle
# filled between them so it stays one mass, and posts on the outer rail in the walkway
# gaps plus four just inside the front and rear rails, so nothing stands on a pod or over
# an interior bay.
LEAF_R = 32.0
ROOF_TOP, ROOF_RIM = 102.0, 3.0
ROOF_SKIN = 1.0
PANEL = (41.0, 21.0)
POST_OD = 2.0


POST_SOCKET = 1.5                    # post sits this deep in its socket
SOCKET_OD = 3.0


def roof_post_spots(o):
    """Where the eight roof posts stand, and how each is held.

    None stands on a pod or over an interior bay (Zeke, 4 Dec 2026):
      side   four at the walkway gaps, in sockets on brackets bolted to the outside of the rail
      front  two on the front face of the frame, between the driver pod's arc and its arms
      rear   two in sockets on top of the rear rail (the rear pod's floor covers the face)"""
    walk0, walk1 = o["pod_c"][0] + R.SIDE["hw"], o["pod_c"][1] - R.SIDE["hw"]
    out = []
    for x in (walk0 + 2.0, walk1 - 2.0):
        for s_ in (1, -1):
            out.append((x, s_ * (R.hw(x) + SOCKET_OD / 2), "side"))
    out += [(-SOCKET_OD / 2, s_ * 13.0, "front") for s_ in (1, -1)]
    out += [(R.L - 1.0, s_ * 13.0, "rear") for s_ in (1, -1)]
    return out


def post_foot(kind):
    """Bottom of a roof post: POST_SOCKET down inside its socket."""
    top = R.DECK + 3.0 if kind == "rear" else R.DECK
    return top - POST_SOCKET


def post_socket(x, y, kind):
    """The socket (a short tube on a bracket) a roof post drops into, as a solid block."""
    h = 3.0
    if kind == "rear":                  # on top of the rail
        return Manifold.cylinder(h, SOCKET_OD / 2, SOCKET_OD / 2, 24).translate([x, y, R.DECK])
    tube = Manifold.cylinder(h, SOCKET_OD / 2, SOCKET_OD / 2, 24).translate([x, y, R.DECK - h])
    if kind == "side":
        s_ = 1 if y > 0 else -1
        plate = box(x - 1.5, x + 1.5, s_ * (R.hw(x) - 0.01), y, R.DECK - h, R.DECK)
    else:
        plate = box(x, 0.01, y - 1.5, y + 1.5, R.DECK - h, R.DECK)
    return tube + plate


def leaf_centres(o):
    return [world_xy(p, 0, p["leg"]) for p in o["pods"]]


def build_roof(o):
    cs_ = leaf_centres(o)
    leaves = [CrossSection.circle(LEAF_R, 96).translate([x, y]) for x, y in cs_]
    outline = CrossSection.batch_boolean(leaves, OpType.Add) + CrossSection.hull_points([list(c) for c in cs_])
    z_under = ROOF_TOP - ROOF_RIM
    skin = outline.extrude(ROOF_SKIN).translate([0, 0, ROOF_TOP - ROOF_SKIN])
    frame = ring(outline, 1.0).extrude(ROOF_RIM - ROOF_SKIN).translate([0, 0, z_under])
    fascia = (outline.offset(0.15, ROUND) - outline).extrude(ROOF_RIM - 0.4).translate([0, 0, z_under + 0.2])
    panels = []
    for x, y in cs_:
        for k in (-1, 1):
            panels.append(box(x - PANEL[0] / 2, x + PANEL[0] / 2,
                              y + k * 0.5, y + k * (0.5 + PANEL[1]), ROOF_TOP, ROOF_TOP + 0.15))
    spots = roof_post_spots(o)
    posts = [Manifold.cylinder(z_under - post_foot(k), POST_OD / 2, POST_OD / 2, 24).translate([x, y, post_foot(k)])
             for x, y, k in spots]
    info = dict(leaf_centres=[[round(a, 2) for a in c] for c in cs_], posts=[[round(x, 2), round(y, 2), k] for x, y, k in spots],
                shade_sqft=round(outline.area() / 144, 1), panels=len(panels),
                underside=z_under, headroom_over_deck=round(z_under - R.DECK_TOP, 1))
    return {"roof": skin + frame, "rim": fascia, "solar": Manifold.batch_boolean(panels, OpType.Add),
            "post": Manifold.batch_boolean(posts, OpType.Add)}, info


# =========================================================================== main
def to_mesh(m):
    """Like BM.to_mesh at 1:1, without the watertight check (the viewer and the STL only look)."""
    g = m.to_mesh()
    return trimesh.Trimesh(vertices=np.asarray(g.vert_properties)[:, :3], faces=np.asarray(g.tri_verts), process=True)


def pack(ms):
    ms = [m for m in ms if not m.is_empty()]
    tris = np.concatenate([(t := to_mesh(m)).vertices[t.faces].reshape(-1, 3) for m in ms])
    return base64.b64encode(tris.astype("<f4").tobytes()).decode()


def frame_parts(o):
    body = BM.build_body(R.notch_boxes(o))
    steer = BM.build_steering()
    recs = [R.build_receiver(r) for r in o["receivers"]]
    arms = [R.build_arm_3d(p, a) for p in o["pods"] for a in p["arms"]]
    wheels, axles = R.wheels_and_axles()
    return body - steer, recs, arms, wheels, axles


def main():
    o = R.layout("A")
    body, recs, arms, wheels, axles = frame_parts(o)
    sockets = [post_socket(x, y, k) for x, y, k in roof_post_spots(o)]
    base = [("body", "frame", [body]), ("receivers", "receiver", recs), ("arms", "arm", arms),
            ("roof sockets", "receiver", sockets),
            ("wheels", "wheel", wheels), ("axles", "axle", axles)]
    summary = {"pod_floor": FT, "seat_cushion": FT + SEAT, "rim": FT + RIM,
               "notes": "inches above the ground; option A receivers; massing model"}
    for name, build, height in (("por", build_por, 100.0), ("disc", build_por_disc, 100.0),
                                ("devo", build_devo, 110.0)):
        groups, canopies = {}, {}
        for p in o["pods"]:
            res = build(p)
            parts, info = res if isinstance(res, tuple) else (res, None)
            if info:
                canopies[p["name"]] = info
            for k, m in parts.items():
                groups.setdefault(k, []).append(m)
        if name == "por":
            roof_parts, roof_info = build_roof(o)
            for k, m in roof_parts.items():
                groups.setdefault("roof-" + k, []).append(m)
            summary["por_roof"] = roof_info
        data = {"units": "in", "size": [R.L, BM.WF, height], "zoom": 1.75, "parts": []}
        for n, kind, ms in base:
            data["parts"].append({"name": n, "kind": kind, "positions": pack(ms)})
        for k, ms in groups.items():
            data["parts"].append({"name": "pod-" + k, "kind": "pod", "layer": "pods",
                                  "color": COL.get(k.replace("roof-", "") if k != "roof-roof" else "aluminium", 0xeadfc8), "positions": pack(ms)})
        var = "CHAIRS_" + name.upper()
        (HERE / f"{name}.js").write_text(f"window.{var} = " + json.dumps(data) + ";\n")
        allm = [m for _, _, ms in base for m in ms] + [m for ms in groups.values() for m in ms]
        trimesh.util.concatenate([to_mesh(m) for m in allm if not m.is_empty()]).export(
            HERE / f"assembled-{name}.stl")
        if canopies:
            # plan clearance between canopies of neighbouring pods (negative = overlap)
            items = list(canopies.items())
            clear = []
            for i in range(len(items)):
                for j in range(i + 1, len(items)):
                    (a, ia), (b, ib) = items[i], items[j]
                    d = math.dist(ia["canopy_centre"], ib["canopy_centre"]) - (ia["canopy_diameter"] + ib["canopy_diameter"]) / 2
                    if d < 12:
                        clear.append(dict(a=a, b=b, plan_gap=round(d, 1),
                                          height_step=abs(ia["canopy_underside"] - ib["canopy_underside"])))
            summary[name] = dict(canopies=canopies,
                                   neighbours=clear, overall_height=max(c["canopy_top"] for c in canopies.values()))
        print(name, "ok")
    (HERE / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
