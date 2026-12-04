#!/usr/bin/env python3
"""Two ways to put the pod receivers on top of the Taylor-Dunn frame.

    pip install manifold3d trimesh networkx lxml
    python3 make_receivers.py

Reads ../../base vehicle/measure/measurements.json through
../base-vehicle/make_base_model.py and writes, for each option (A and B):

    plan-A.svg / plan-B.svg      plan view over the measured base: receivers, pods,
                                 walkways, bays, what each bay is crossed by
    option-A.js / option-B.js    the assembly in real inches for the 3D viewer
    print-A.3mf / print-B.3mf    1:12 plate: body (rail notched), receivers, 12 tongues
    body-A.stl, receivers-A.stl  the same parts one by one (and -B)
    tongue.stl                   one pod tongue with its stop collar; print 12
    assembled-A.stl / -B.stl     everything in place, for looking at
    summary.json                 the numbers quoted in README.md

The two options (both: receivers welded on top of the frame, a deck built over
them, pods 48 x 36 U with their open end 15 in off the centreline, end pods on
lengthwise receivers just inside the top rail):

  A  Cross tubes on the cross members. Four full-width receiver tubes, each
     sitting on an (estimated) cross member between bays, each shared by a left
     and a right pod. Nothing crosses a bay. The pods hang off-centre on their
     arms, because the cross members are where the frame puts them.
  B  Tubes centred under each pod. Four full-width tubes placed where the pods
     want them, arms symmetric under each pod, so all four side pods are the
     same part. The tubes cross the front bay, the motor opening and the back
     bay.

Everything here inherits the estimates in measurements.json: bay positions,
cross members, rail and steering block are placed by eye, not taped.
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
sys.path.insert(0, str(HERE / "../base-vehicle"))
import make_base_model as BM  # noqa: E402

M = BM.M
L, DECK, SCALE = BM.L, BM.DECK, BM.SCALE
box = BM.box
mm = BM.inch                       # mm of model -> inches of car


def hw(x):
    """Half width of the frame at station x (front face = 0)."""
    return BM.width_at(min(max(x, 0), L)) / 2


# ------------------------------------------------------------------ real parts
REC_W, REC_H, REC_T = 2.5, 3.5, 0.188       # receiver tube, on edge
ARM_W, ARM_H, ARM_T = 2.0, 3.0, 0.188       # pod arm, on edge
ENGAGE = 13.0                               # arm inside the receiver
PIN_IN = 2.0                                # pin centre, in from the mouth
DECK_PLY = 0.75
DECK_TOP = DECK + REC_H + DECK_PLY          # new deck surface over the receivers

# ----------------------------------------------------------- printed (1:12) fit
P_WALL_MM = 0.9                             # receiver wall in the print
P_CLEAR_MM = 0.25                           # tongue clearance each side
P_PIN_MM = 2.0                              # hole for a 1.75 mm filament pin
P_SLOT_MM = 0.5                             # receiver hole stretched along the tube
P_COLLAR_MM = 1.0                           # stop collar proud of the tongue
P_COLLAR_LEN_MM = 2.0
P_TAIL_IN = 6.0                             # tongue beyond the collar, to glue into a pod

# ----------------------------------------------------------------------- pods
SIDE = dict(hw=24.0, leg=12.0)              # 48 x 36 U
DRIVER = dict(hw=26.0, leg=16.0)            # 52 x 42, legs forward
END = dict(hw=24.0, leg=12.0)
RAIL_LAP = 1.5                              # side pods sit on the outer rail only (Zeke, 4 Dec 2026)
OPEN_Y = round(hw(0) - RAIL_LAP, 2)         # side pods' open end off the centreline (21.5): the
                                            # bays under the walkway stay open from the top
WALK_MIN = 24.0
ARM_EDGE = 21.0                             # an arm stays this far in from the pod edge
RIM = 25.0                                  # wall height above the pod floor

# loads, from loveseat.md (2 riders at 200 lb, 12.7 in outboard of the pod centre
# line and about 12.2 in either side of the pod's middle; pod 128 lb 8 in outboard)
RIDER, RIDER_OUT, RIDER_U, POD_LB, POD_OUT, DESIGN = 200.0, 12.7, 12.2, 128.0, 8.0, 3.0

RAIL = M["top_rail"]
RAIL_T_MODEL = BM.RAIL_T
XM = M["cross_members"]["x"]
STEER = BM.STEER


def tube_section(w, h, t):
    """Section modulus of a rectangular tube bent about its horizontal axis (on edge)."""
    i = (w * h ** 3 - (w - 2 * t) * (h - 2 * t) ** 3) / 12
    return i / (h / 2)


S_ARM = tube_section(ARM_W, ARM_H, ARM_T)
S_ARM_250 = tube_section(ARM_W, ARM_H, 0.25)


# ======================================================================= layout
def end_receiver_y(x):
    """Lengthwise end-pod receivers sit just inside the (printed) top rail."""
    return hw(x) - RAIL["inset"] - RAIL_T_MODEL - 0.25 - REC_W / 2


def layout(name):
    o = {"name": name}
    yf, yr = end_receiver_y(8), end_receiver_y(L - 8)
    if name == "A":
        t1, t2, t3, t4 = XM[0], XM[1], XM[3], XM[4]
        c2 = t3 + ARM_EDGE                       # rear pods as far forward as their front arm allows
        c1 = c2 - 2 * SIDE["hw"] - WALK_MIN      # front pods exactly one walkway ahead
        tubes = [t1, t2, t3, t4]
        o["title"] = "A: cross tubes on the cross members"
    else:
        span = 16.0                              # arm spacing, centred under each pod
        t1 = ENGAGE + 0.5 + REC_W / 2            # leaves room for the driver pod's receivers
        t4 = L - ENGAGE - 0.5 - REC_W / 2
        c1, c2 = t1 + span / 2, t4 - span / 2
        tubes = [c1 - span / 2, c1 + span / 2, c2 - span / 2, c2 + span / 2]
        o["title"] = "B: tubes centred under each pod"
    o["tubes"] = tubes
    o["pod_c"] = [c1, c2]
    o["walk"] = (c2 - SIDE["hw"]) - (c1 + SIDE["hw"])
    # receivers: kind, axis line, extent
    rec = [dict(kind="lateral", x=t, y0=-hw(t), y1=hw(t)) for t in tubes]
    rec += [dict(kind="long", y=s * yf, x0=0.0, x1=tubes[0] - REC_W / 2, mouth="front") for s in (1, -1)]
    rec += [dict(kind="long", y=s * yr, x0=tubes[-1] + REC_W / 2, x1=L, mouth="rear") for s in (1, -1)]
    o["receivers"] = rec
    # pods: base point of the open end, outward direction, size
    pods = []
    for c, tag in ((c1, "front"), (c2, "rear")):
        for s, side in ((1, "left"), (-1, "right")):
            ts = [t for t in tubes if abs(t - c) <= ARM_EDGE + 0.01]
            pods.append(dict(name=f"{tag} {side}", base=(c, s * OPEN_Y), dir=(0, s), **SIDE,
                             arms=[dict(kind="lateral", x=t, side=s, u=(t - c) * s) for t in ts]))
    x_open_front = -(DRIVER["leg"] + DRIVER["hw"]) - 0.5
    pods.append(dict(name="driver", base=(x_open_front, 0.0), dir=(1, 0), **DRIVER,
                     arms=[dict(kind="long", y=s * yf, mouth="front", u=-s * yf) for s in (1, -1)]))
    x_open_rear = max(L, c2 + SIDE["hw"]) + 0.5
    pods.append(dict(name="rear end", base=(x_open_rear, 0.0), dir=(-1, 0), **END, outward=True,
                     arms=[dict(kind="long", y=s * yr, mouth="rear", u=s * yr) for s in (1, -1)]))
    o["pods"] = pods
    return o


def to_world(p, u, v):
    """Pod local (u across the pod, v from the open end toward the arc) to plan x, y."""
    bx, by = p["base"]
    dx, dy = p["dir"]
    if p["name"] == "rear end":           # open end faces the car, arc goes rearward
        dx, dy = 1, 0
    # u axis = dir rotated -90 degrees
    ux, uy = dy, -dx
    return bx + u * ux + v * dx, by + u * uy + v * dy


def u_outline(p, n=40):
    hwp, leg = p["hw"], p["leg"]
    pts = [(-hwp, 0.0), (-hwp, leg)]
    for i in range(1, n):
        a = math.pi - math.pi * i / n
        pts.append((hwp * math.cos(a), leg + hwp * math.sin(a)))
    pts += [(hwp, leg), (hwp, 0.0)]
    return pts[::-1]   # counter-clockwise for CrossSection


def arc_v(p, u):
    return p["leg"] + math.sqrt(max(p["hw"] ** 2 - u ** 2, 0))


# ================================================================ bay checks
def footprint(r):
    if r["kind"] == "lateral":
        return r["x"] - REC_W / 2, r["x"] + REC_W / 2, r["y0"], r["y1"]
    return r["x0"], r["x1"], r["y"] - REC_W / 2, r["y"] + REC_W / 2


def overlap(a0, a1, b0, b1):
    return max(0.0, min(a1, b1) - max(a0, b0))


def bay_report(o):
    out = []
    for b in M["bays"]:
        bx0, bx1, by0, by1 = b["x0"], b["x0"] + b["length"], -b["width"] / 2, b["width"] / 2
        cross = []
        for r in o["receivers"]:
            x0, x1, y0, y1 = footprint(r)
            ox, oy = overlap(bx0, bx1, x0, x1), overlap(by0, by1, y0, y1)
            if ox > 0.75 and oy > 0.75:
                if r["kind"] == "lateral":
                    cross.append(f"tube across it at {r['x']:.1f}")
                else:
                    cross.append(f"end receiver along its {'left' if r['y'] > 0 else 'right'} edge ({oy:.1f} in over)")
        under_walk = []
        c1, c2 = o["pod_c"]
        w0, w1 = c1 + SIDE["hw"], c2 - SIDE["hw"]
        if overlap(bx0, bx1, w0, w1) > 0.5 * (bx1 - bx0):
            under_walk.append("under the walkway")
        pod_over = 0.0
        for c in (c1, c2):
            pod_over += 2 * overlap(bx0, bx1, c - SIDE["hw"], c + SIDE["hw"]) * overlap(by0, by1, OPEN_Y, 99)
        frac = pod_over / ((bx1 - bx0) * (by1 - by0))
        out.append(dict(bay=b["name"], x0=bx0, x1=bx1, crossed=cross, walkway=bool(under_walk),
                        pod_cover=round(frac, 2),
                        clear=not any(c.startswith("tube") for c in cross)))
    return out


def steering_clash(o):
    k = STEER
    hits = []
    for r in o["receivers"]:
        x0, x1, y0, y1 = footprint(r)
        if overlap(k["x0"], k["x1"], x0, x1) > 0 and overlap(k["y0"], k["y1"], y0, y1) > 0 and k["z1"] > DECK:
            hits.append(f"{'tube at ' + format(r['x'], '.1f') if r['kind'] == 'lateral' else 'end receiver'}"
                        f" over {overlap(k['x0'], k['x1'], x0, x1):.1f} in of it")
    return hits


# ===================================================================== loads
def pod_arm_moments(p, support_to_centre, rider_lever_extra=RIDER_OUT, pod_extra=POD_OUT):
    """Static moment on each arm (in-lb), worst of: both riders, one rider either end.

    The vertical load is split between the two arms by the lever rule along the
    support line (a rigid pod on two equal cantilevers), which is what makes
    off-centre arms work harder."""
    us = sorted(a["u"] for a in p["arms"])
    d1, d2 = us
    rider_lever = support_to_centre + rider_lever_extra
    pod_lever = support_to_centre + pod_extra

    def split(u):
        return (d2 - u) / (d2 - d1), (u - d1) / (d2 - d1)

    cases = {"both riders": [-RIDER_U, RIDER_U], "one rider, low side": [-RIDER_U], "one rider, high side": [RIDER_U]}
    worst = [0.0, 0.0]
    detail = {}
    for name, riders in cases.items():
        m = [0.0, 0.0]
        f = split(0.0)
        for i in range(2):
            m[i] += f[i] * POD_LB * pod_lever
        for u in riders:
            f = split(u)
            for i in range(2):
                m[i] += f[i] * RIDER * rider_lever
        detail[name] = [round(v) for v in m]
        worst = [max(worst[i], m[i]) for i in range(2)]
    return dict(arms_u=[round(d1, 2), round(d2, 2)], worst=[round(v) for v in worst], cases=detail,
                ksi=[round(v * DESIGN / S_ARM / 1000, 1) for v in worst],
                ksi_250=[round(v * DESIGN / S_ARM_250 / 1000, 1) for v in worst])


def loads(o):
    out = {}
    for p in o["pods"]:
        if p["name"] in ("front left", "rear left"):
            sup = (OPEN_Y + SIDE["leg"]) - hw(p["base"][0])   # pod centre line beyond the frame edge
            out[p["name"].split()[0] + " side pods"] = pod_arm_moments(p, sup)
        if p["name"] == "rear end":
            sup = (p["base"][0] + END["leg"]) - L
            out["rear end pod"] = pod_arm_moments(p, sup)
    # the September design, for comparison: arms +-14, pod centre line 12 in past the support
    ref = dict(arms=[dict(u=-14.0), dict(u=14.0)])
    out["September design (reference)"] = pod_arm_moments(ref, 12.0)
    return out


# ================================================================= 3D geometry
def rect_tube_along(axis, a0, a1, c, z0, w, h, wall):
    """Hollow rectangular tube; axis 'x' or 'y'; c = centre on the other plan axis."""
    if axis == "y":
        outer = box(c - w / 2, c + w / 2, a0, a1, z0, z0 + h)
        bore = box(c - w / 2 + wall, c + w / 2 - wall, a0 - 1, a1 + 1, z0 + wall, z0 + h - wall)
    else:
        outer = box(a0, a1, c - w / 2, c + w / 2, z0, z0 + h)
        bore = box(a0 - 1, a1 + 1, c - w / 2 + wall, c + w / 2 - wall, z0 + wall, z0 + h - wall)
    return outer - bore


def pin_slot(axis, at, c, zc, length):
    """Horizontal pin hole across a tube whose axis is `axis`, stretched along it."""
    r = mm(P_PIN_MM) / 2
    s = mm(P_SLOT_MM) / 2
    cyl = Manifold.cylinder(length, r, r, 32, True)
    if axis == "y":                  # pin runs along x
        cyl = cyl.rotate([0, 90, 0])
        return Manifold.hull(Manifold.batch_boolean([cyl.translate([c, at - s, zc]), cyl.translate([c, at + s, zc])], OpType.Add))
    cyl = cyl.rotate([90, 0, 0])
    return Manifold.hull(Manifold.batch_boolean([cyl.translate([at - s, c, zc]), cyl.translate([at + s, c, zc])], OpType.Add))


def build_receiver(r, z0=DECK):
    wall = mm(P_WALL_MM)
    zc = z0 + REC_H / 2
    if r["kind"] == "lateral":
        t = rect_tube_along("y", r["y0"], r["y1"], r["x"], z0, REC_W, REC_H, wall)
        holes = [pin_slot("y", r["y1"] - PIN_IN, r["x"], zc, REC_W + 1), pin_slot("y", r["y0"] + PIN_IN, r["x"], zc, REC_W + 1)]
    else:
        t = rect_tube_along("x", r["x0"], r["x1"], r["y"], z0, REC_W, REC_H, wall)
        # closed at the inner end, where it butts the cross tube
        cap = box(r["x1"] - wall, r["x1"], r["y"] - REC_W / 2, r["y"] + REC_W / 2, z0, z0 + REC_H) if r["mouth"] == "front" \
            else box(r["x0"], r["x0"] + wall, r["y"] - REC_W / 2, r["y"] + REC_W / 2, z0, z0 + REC_H)
        t = t + cap
        at = r["x0"] + PIN_IN if r["mouth"] == "front" else r["x1"] - PIN_IN
        holes = [pin_slot("x", at, r["y"], zc, REC_W + 1)]
    return t - Manifold.batch_boolean(holes, OpType.Add)


def notch_boxes(o, clear=0.125):
    out = []
    for r in o["receivers"]:
        x0, x1, y0, y1 = footprint(r)
        if r["kind"] == "lateral":
            out.append((x0 - clear, x1 + clear, y0 - 1, y1 + 1))
        else:                              # only where it crosses the end rail
            e0, e1 = (x0 - 1, x0 + 4) if r["mouth"] == "front" else (x1 - 4, x1 + 1)
            out.append((e0, e1, y0 - clear, y1 + clear))
    return out


def tongue_section_in():
    bore_w = REC_W - 2 * mm(P_WALL_MM)
    bore_h = REC_H - 2 * mm(P_WALL_MM)
    return bore_w - 2 * mm(P_CLEAR_MM), bore_h - 2 * mm(P_CLEAR_MM)


def build_tongue_print():
    """One printed tongue in mm, lying on a tall face (pin hole vertical).

    Collar on the three faces off the bed; it bottoms on the receiver mouth with
    the pin hole PIN_IN inside, so the holes line up without hunting."""
    tw, th = (v * SCALE for v in tongue_section_in())
    eng, tail = ENGAGE * SCALE, P_TAIL_IN * SCALE
    c, cl = P_COLLAR_MM, P_COLLAR_LEN_MM
    # lying: x = along the tongue (tip at 0), y = tall dimension, z = narrow dimension (on the bed)
    bar = box(0, eng + cl + tail, 0, th, 0, tw)
    collar = box(eng, eng + cl, -c, th + c, 0, tw + c)
    hole = Manifold.cylinder(tw * 3, P_PIN_MM / 2, P_PIN_MM / 2, 32, True).translate([eng - PIN_IN * SCALE, th / 2, tw / 2])
    lead = 0.4                         # small lead-in on the tip
    chamf = (CrossSection([[(0, 0), (lead, 0), (0, lead)]]).extrude(tw + 2).translate([0, 0, -1]))
    tip = chamf + chamf.mirror([0, 1, 0]).translate([0, th, 0])
    return (bar + collar) - hole - tip


def build_arm_3d(p, a):
    """The real arm (solid bar) from inside its receiver out under the pod floor."""
    zc = DECK + REC_H / 2
    if a["kind"] == "lateral":
        s = a["side"]
        y_in = s * (hw(a["x"]) - ENGAGE)
        y_out = s * (OPEN_Y + arc_v(p, a["u"]) - 1)
        y0, y1 = sorted((y_in, y_out))
        return box(a["x"] - ARM_W / 2, a["x"] + ARM_W / 2, y0, y1, zc - ARM_H / 2, zc + ARM_H / 2)
    y = a["y"]
    if a["mouth"] == "front":
        x_in, x_out = ENGAGE, p["base"][0] + 1
    else:
        x_in, x_out = L - ENGAGE, p["base"][0] + arc_v(p, a["u"]) - 1
    x0, x1 = sorted((x_in, x_out))
    return box(x0, x1, y - ARM_W / 2, y + ARM_W / 2, zc - ARM_H / 2, zc + ARM_H / 2)


def build_pod_3d(p):
    pts = u_outline(p)
    cs = CrossSection([pts])
    floor_z = DECK_TOP - DECK_PLY
    floor = cs.extrude(DECK_PLY)
    ring = (cs - cs.offset(-1.0, BM.JoinType.Miter)).extrude(RIM)
    ring = ring - box(-p["hw"] - 2, p["hw"] + 2, -1, 1.0, -1, RIM + 1).scale([1, 1, 1])
    pod = floor + ring.translate([0, 0, DECK_PLY])
    # local (u, v) -> world: rotate so +v points along the pod's outward direction
    dx, dy = p["dir"] if p["name"] != "rear end" else (1, 0)
    ang = math.degrees(math.atan2(dy, dx)) - 90
    bx, by = p["base"]
    return pod.rotate([0, 0, ang]).translate([bx, by, floor_z])


# ====================================================================== SVG
INK, SOFT, EST = "#1b2a41", "#8a96a5", "#6c7a89"
C_REC, C_ARM, C_POD, C_WALK, C_BAD, C_OK = "#46566b", "#c98b2b", "#f3ead6", "#d8ecd5", "#d9534f", "#3c8d4f"


def svg_plan(o, bays, clash, ld):
    X0, X1, Y0, Y1 = -50, 162, -58, 58
    pad_top, pad_bot = 22, 64
    W, H = X1 - X0, (Y1 - Y0) + pad_top + pad_bot
    sc = 6.0
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{X0} {Y0 - pad_top} {W} {H}" width="{W * sc:.0f}" height="{H * sc:.0f}" '
           f'font-family="Helvetica, Arial, sans-serif">',
           f'<rect x="{X0}" y="{Y0 - pad_top}" width="{W}" height="{H}" fill="#fff"/>']

    def P(x, y):            # plan: front on the left, vehicle's left side at the bottom
        return x, y

    def poly(pts, fill, stroke, sw=.35, dash=None, op=1):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        s = " ".join(f"{x:.2f},{y:.2f}" for x, y in pts)
        out.append(f'<polygon points="{s}" fill="{fill}" fill-opacity="{op}" stroke="{stroke}" stroke-width="{sw}"{d}/>')

    def rect(x0, x1, y0, y1, fill="none", stroke=INK, sw=.3, dash=None, op=1):
        poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], fill, stroke, sw, dash, op)

    def text(x, y, s, size=2.6, anchor="middle", c=INK, weight="400"):
        a = f'x="{x:.2f}" y="{y:.2f}" font-size="{size}" text-anchor="{anchor}" font-weight="{weight}"'
        out.append(f'<text {a} fill="#fff" stroke="#fff" stroke-opacity=".85" stroke-width="{size * .28:.2f}" stroke-linejoin="round">{s}</text>')
        out.append(f'<text {a} fill="{c}">{s}</text>')

    def line(x1, y1, x2, y2, c=INK, w=.3, dash=None):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        out.append(f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" stroke="{c}" stroke-width="{w}"{d}/>')

    text(X0 + 2, Y0 - pad_top + 7, f"Option {o['title']}", 4.2, "start", INK, "700")
    text(X0 + 2, Y0 - pad_top + 12.5,
         "Plan, front on the left, vehicle's left side at the bottom. Inches. Receivers on top of the frame; deck built over them.",
         2.4, "start", EST)

    c1, c2 = o["pod_c"]
    # walkways
    for s in (1, -1):
        y0, y1 = sorted((s * OPEN_Y, s * (OPEN_Y + 36)))
        rect(c1 + SIDE["hw"], c2 - SIDE["hw"], y0, y1, C_WALK, "none", 0)
    # pods
    for p in o["pods"]:
        pts = [to_world(p, u, v) for u, v in u_outline(p)]
        poly(pts, C_POD, INK, .35, None, .9)
    # frame
    poly([(0, -BM.WF / 2), (L, -BM.WR / 2), (L, BM.WR / 2), (0, BM.WF / 2)], "#eef1f5", INK, .5, None, .85)
    # bays and wells
    for b in M["bays"]:
        rect(b["x0"], b["x0"] + b["length"], -b["width"] / 2, b["width"] / 2, "#fff", SOFT, .25, "1 .8", .7)
        text(b["x0"] + b["length"] / 2, -b["width"] / 2 + 3.2 if b["name"] != "motor" else 0.9, b["name"], 2.2, "middle", EST)
    for end, ax in BM.AXLES.items():
        wl = M["wheel_wells"][end]
        for s in (1, -1):
            yi = hw(ax) - BM.TUBE
            rect(ax - wl["length"] / 2, ax + wl["length"] / 2, s * (yi - wl["width"]), s * yi, "#f6f6f6", SOFT, .2)
        line(ax, -hw(ax) - 2, ax, hw(ax) + 2, SOFT, .2, "2 1 .5 1")
    # cross members (estimated)
    for x in XM:
        rect(x - .75, x + .75, -hw(x) + BM.TUBE, hw(x) - BM.TUBE, "url(#hatch)", SOFT, .15)
    # steering keep-out
    k = STEER
    rect(k["x0"], k["x1"], k["y0"], k["y1"], C_BAD, C_BAD, .25, None, .25)
    text((k["x0"] + k["x1"]) / 2, (k["y0"] + k["y1"]) / 2 + .9, "steering", 2.1, "middle", C_BAD)
    # tow pocket
    t = M["tow_pocket"]
    rect(t["x0"], t["x1"], t["y"] - 1, t["y"] + 1, "none", EST, .25)
    # top rail, with notches
    notches = notch_boxes(o)
    rail_in = RAIL["inset"] + .125

    def rail_segments(a0, a1, fixed, axis):
        cuts = []
        for x0, x1, y0, y1 in notches:
            lo, hi = (x0, x1) if axis == "x" else (y0, y1)
            olo, ohi = (y0, y1) if axis == "x" else (x0, x1)
            if olo <= fixed <= ohi:
                cuts.append((lo, hi))
        cuts.sort()
        segs, cur = [], a0
        for lo, hi in cuts:
            if hi < a0 or lo > a1:
                continue
            if lo > cur:
                segs.append((cur, lo))
            cur = max(cur, hi)
        if cur < a1:
            segs.append((cur, a1))
        return segs

    for s in (1, -1):
        yy = s * (hw(L / 2) - rail_in)
        for a, b in rail_segments(rail_in, L - rail_in, yy, "x"):
            line(a, s * (hw(a) - rail_in), b, s * (hw(b) - rail_in), "#9a6b2f", .45)
    for xx in (rail_in, L - rail_in):
        for a, b in rail_segments(-hw(xx) + rail_in, hw(xx) - rail_in, xx, "y"):
            line(xx, a, xx, b, "#9a6b2f", .45)
    # receivers and arms
    for p in o["pods"]:
        for a in p["arms"]:
            if a["kind"] == "lateral":
                s = a["side"]
                y_out = s * (OPEN_Y + arc_v(p, a["u"]) - 1)
                y_in = s * (hw(a["x"]) - ENGAGE)
                line(a["x"], y_in, a["x"], y_out, C_ARM, ARM_W * .9)
            else:
                if a["mouth"] == "front":
                    line(ENGAGE, a["y"], p["base"][0] + 1, a["y"], C_ARM, ARM_W * .9)
                else:
                    line(L - ENGAGE, a["y"], p["base"][0] + arc_v(p, a["u"]) - 1, a["y"], C_ARM, ARM_W * .9)
    for r in o["receivers"]:
        x0, x1, y0, y1 = footprint(r)
        rect(x0, x1, y0, y1, C_REC, INK, .2, None, .55)
    # pod labels and arm offsets
    for p in o["pods"]:
        cx, cy = to_world(p, 0, p["leg"] + p["hw"] * .45)
        text(cx, cy, p["name"] + (" pod" if "pod" not in p["name"] else ""), 2.6, "middle", INK, "700")
        if p["name"].startswith(("front", "rear")) and "end" not in p["name"]:
            us = sorted(round(a["u"] * (1 if p["dir"][1] > 0 else -1), 2) for a in p["arms"])
            cx, cy = to_world(p, 0, p["leg"] + p["hw"] * .45 + 3.6)
            off = ", ".join(f"{u:+.1f}" for u in sorted((a["x"] - p["base"][0]) for a in p["arms"]))
            text(cx, cy, f"arms {off} from pod centre", 2.1, "middle", EST)
    # walkway dimensions
    for s in (1, -1):
        y = s * (OPEN_Y + 30)
        a, b = c1 + SIDE["hw"], c2 - SIDE["hw"]
        line(a, y, b, y, C_OK, .3)
        line(a, y - 1.2, a, y + 1.2, C_OK, .3)
        line(b, y - 1.2, b, y + 1.2, C_OK, .3)
        text((a + b) / 2, y - 1.2 if s > 0 else y + 3.2, f"{o['walk']:.1f} walkway", 2.6, "middle", C_OK, "700")
    # station dimensions along the bottom
    yb = Y1 + 5
    stops = [0.0] + [round(t, 2) for t in o["tubes"]] + [L]
    for v in stops:
        line(v, hw(v) + 1, v, yb + 1.5, SOFT, .15)
    for a, b in zip(stops, stops[1:]):
        line(a, yb, b, yb, INK, .25)
        text((a + b) / 2, yb - .8, f"{b - a:.2f}".rstrip("0").rstrip("."), 2.3)
    text(X0 + 2, yb + .8, "tube stations from the front face:", 2.3, "start", EST)
    text(L + 2, yb + .8, ", ".join(f"{t:.2f}".rstrip("0").rstrip(".") for t in o["tubes"]), 2.3, "start", INK)
    # bay table
    ty = yb + 7
    text(X0 + 2, ty, "Bays", 2.8, "start", INK, "700")
    for i, b in enumerate(bays):
        state = "open" if b["clear"] else "tube across it"
        col = C_OK if b["clear"] else C_BAD
        extra = []
        if b["walkway"]:
            extra.append("under the walkway")
        ends = [c for c in b["crossed"] if c.startswith("end receiver")]
        if ends:
            over = max(float(c.split("(")[1].split()[0]) for c in ends)
            extra.append(f"end-pod receivers along both edges, {over:.1f} in over it")
        if b["pod_cover"] > 0.02:
            extra.append(f"pods overhang {b['pod_cover'] * 100:.0f}% of it")
        text(X0 + 2, ty + 4 + i * 3.4, f"{b['bay']}:", 2.4, "start", INK, "700")
        text(X0 + 19, ty + 4 + i * 3.4, state, 2.4, "start", col, "700")
        text(X0 + 40, ty + 4 + i * 3.4, "; ".join(extra), 2.3, "start", EST)
    cx = X0 + 142
    text(cx, ty, "Steering keep-out (by eye)", 2.8, "start", INK, "700")
    text(cx, ty + 4, ("crossed by: " + "; ".join(clash)) if clash else "clear", 2.4, "start", C_BAD if clash else C_OK)
    text(cx, ty + 9, "Worst static moment per arm, in-lb", 2.8, "start", INK, "700")
    j = 0
    for k2, v in ld.items():
        if "reference" in k2:
            continue
        text(cx, ty + 13 + j * 3.4, f"{k2}: {max(v['worst']):,} ({max(v['ksi'])} ksi at x3 in 2x3x3/16)", 2.3, "start", INK)
        j += 1
    ref = ld["September design (reference)"]
    text(cx, ty + 13 + j * 3.4, f"September design, for scale: {max(ref['worst']):,} ({max(ref['ksi'])} ksi)", 2.3, "start", EST)
    # legend
    ly = Y1 + pad_bot - 4
    items = [(C_REC, "receiver 2½ × 3½ on top of the frame"), (C_ARM, "pod arm 2 × 3"), ("#9a6b2f", "top rail, notched at receivers"),
             (C_WALK, "walkway"), (C_BAD, "steering keep-out"), (SOFT, "cross member (estimated)")]
    lx = X0 + 2
    for col, lab in items:
        rect(lx, lx + 3, ly - 2, ly, col, "none", 0, None, .8)
        text(lx + 4, ly - .3, lab, 2.2, "start", INK)
        lx += 4 + len(lab) * 1.15 + 4
    out.insert(2, '<defs><pattern id="hatch" width="1.2" height="1.2" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
                  f'<line x1="0" y1="0" x2="0" y2="1.2" stroke="{SOFT}" stroke-width=".35"/></pattern></defs>')
    out.append("</svg>")
    return "\n".join(out)


# ===================================================================== output
def pack(ms):
    tris = np.concatenate([(t := BM.to_mesh(m, 1.0)).vertices[t.faces].reshape(-1, 3) for m in ms])
    return base64.b64encode(tris.astype("<f4").tobytes()).decode()


def wheels_and_axles():
    w, ax = [], []
    wheel = BM.build_wheel()
    for x in BM.AXLES.values():
        cy = BM.wheel_centre_y(x)
        for s in (-1, 1):
            w.append(wheel.translate([0, 0, -BM.WHEEL_W / 2]).rotate([90, 0, 0]).translate([x, s * cy, BM.WHEEL_D / 2]))
        ax.append(BM.y_cylinder(x, BM.WHEEL_D / 2, mm(BM.AXLE_D_MM), BM.axle_length()))
    return w, ax


def main():
    summary = {"deck_top": DECK_TOP, "notes": "inches; estimates inherited from measurements.json"}
    tongue = build_tongue_print()
    tongue_mesh = BM.to_mesh(tongue, 1.0)
    tongue_mesh.export(HERE / "tongue.stl")
    wheels, axles = wheels_and_axles()
    for name in ("A", "B"):
        o = layout(name)
        bays = bay_report(o)
        clash = steering_clash(o)
        ld = loads(o)
        (HERE / f"plan-{name}.svg").write_text(svg_plan(o, bays, clash, ld))

        body = BM.build_body(notch_boxes(o))
        recs = [build_receiver(r) for r in o["receivers"]]
        rec_all = Manifold.batch_boolean(recs, OpType.Add)
        arms = [build_arm_3d(p, a) for p in o["pods"] for a in p["arms"]]
        pods = [build_pod_3d(p) for p in o["pods"]]

        # --- print parts (mm, 1:12) ------------------------------------------------
        body_p = BM.to_mesh(body.translate([0, 0, -BM.Z_BOT]))
        body_p.export(HERE / f"body-{name}.stl")
        rec_meshes = []
        for r, m in zip(o["receivers"], recs):
            # lay each receiver on a tall face so its pin holes print vertical
            if r["kind"] == "lateral":
                m2 = m.rotate([0, 90, 0])
            else:
                m2 = m.rotate([90, 0, 0])
            bb = m2.bounding_box()
            rec_meshes.append(BM.to_mesh(m2.translate([-bb[0], -bb[1], -bb[2]])))
        trimesh.util.concatenate(rec_meshes).export(HERE / f"receivers-{name}.stl")
        scene = trimesh.Scene()
        scene.add_geometry(body_p, node_name="body", geom_name="body")
        y = body_p.bounds[1][1] + 6
        x = 0.0
        for i, rm in enumerate(rec_meshes):
            rm = rm.copy()
            e = rm.extents
            if e[1] > e[0]:     # long side along x on the plate
                rm.apply_transform(trimesh.transformations.rotation_matrix(math.pi / 2, [0, 0, 1]))
                rm.apply_translation(-rm.bounds[0])
            if x + rm.extents[0] > 250:
                x, y = 0.0, y + 12
            rm.apply_translation([x, y, 0])
            x += rm.extents[0] + 4
            scene.add_geometry(rm, node_name=f"receiver{i + 1}", geom_name=f"receiver{i + 1}")
        y += 14
        for i in range(12):
            t = tongue_mesh.copy()
            t.apply_translation([(i % 6) * (t.extents[0] + 4), y + (i // 6) * (t.extents[1] + 4) + 1, 0])
            scene.add_geometry(t, node_name=f"tongue{i + 1}", geom_name=f"tongue{i + 1}")
        scene.export(HERE / f"print-{name}.3mf")
        trimesh.util.concatenate([BM.to_mesh(m) for m in [body, rec_all] + arms + pods + wheels + axles]).export(HERE / f"assembled-{name}.stl")

        # --- viewer data (real inches) -------------------------------------------------
        steer = BM.build_steering()
        data = {
            "units": "in", "size": [L, BM.WF, DECK], "zoom": 1.45,
            "parts": [
                {"name": "body", "kind": "frame", "positions": pack([body - steer])},
                {"name": "steering", "kind": "keepout", "positions": pack([steer])},
                {"name": "receivers", "kind": "receiver", "positions": pack(recs)},
                {"name": "arms", "kind": "arm", "positions": pack(arms)},
                {"name": "pods", "kind": "pod", "positions": pack(pods)},
                {"name": "wheels", "kind": "wheel", "positions": pack(wheels)},
                {"name": "axles", "kind": "axle", "positions": pack(axles)},
            ],
        }
        (HERE / f"option-{name}.js").write_text(f"window.OPTION_{name} = " + json.dumps(data) + ";\n")

        summary[name] = dict(
            title=o["title"], tubes=[round(t, 2) for t in o["tubes"]], walkway=round(o["walk"], 2),
            pod_centres=[round(c, 2) for c in o["pod_c"]],
            side_pod_x=[[round(c - 24, 2), round(c + 24, 2)] for c in o["pod_c"]],
            end_receivers=[dict(y=round(r["y"], 2), x0=round(r["x0"], 2), x1=round(r["x1"], 2))
                           for r in o["receivers"] if r["kind"] == "long"],
            arm_offsets={p["name"]: sorted(round(a["x"] - p["base"][0], 2) for a in p["arms"])
                         for p in o["pods"] if p["arms"] and p["arms"][0]["kind"] == "lateral"},
            bays=bays, steering=clash, loads=ld)
        print(f"{name}: tubes {summary[name]['tubes']}, walkway {o['walk']:.2f}, steering {clash or 'clear'}")
        for b in bays:
            print(f"   {b['bay']:12s} {'open' if b['clear'] else 'CROSSED'} {b['crossed']} walk={b['walkway']} pods={b['pod_cover']}")
        for k, v in ld.items():
            print(f"   {k:32s} arms {v['arms_u']} worst {v['worst']} ksi {v['ksi']} (1/4 wall {v['ksi_250']})")
    tw, th = tongue_section_in()
    summary["print"] = dict(scale="1:12", receiver_outer_mm=[round(REC_W * SCALE, 2), round(REC_H * SCALE, 2)],
                            receiver_wall_mm=P_WALL_MM,
                            tongue_mm=[round(tw * SCALE, 2), round(th * SCALE, 2)], clearance_mm=P_CLEAR_MM,
                            pin_hole_mm=P_PIN_MM, slot_mm=P_SLOT_MM, collar_mm=P_COLLAR_MM,
                            pin_from_mouth_mm=round(PIN_IN * SCALE, 2),
                            tongue_length_mm=round(tongue_mesh.extents[0], 1))
    (HERE / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print("tongue", summary["print"])


if __name__ == "__main__":
    main()
