#!/usr/bin/env python3
"""Build the 1:12 printable model of the base vehicle (Taylor-Dunn B 2-48).

    pip install manifold3d trimesh
    python3 make_base_model.py

Reads ../../base vehicle/measure/measurements.json (real-world inches) and
writes, in millimetres at 1:12:

    base-body.stl        the frame with its bays and wheel wells; print as is, deck up
    base-wheel.stl       one wheel, lying flat; print 4
    base-axle.stl        one axle with a flat to lie on; print 2 (or use a 3 mm rod)
    base-plate.3mf       all seven parts laid out for one plate
    base-assembled.stl   wheels on, for looking at and for fitting pods later
    base-model.js        the same assembly in real inches, for viewer.js on the site

What is modelled, and how simply:
  - The body is one solid block: deck top down to 0.75 in below the bay floors.
  - Plan outline is the measured trapezoid (front a little wider than the rear).
  - Every bay is a rectangular pocket 13 in deep, inside the 1.5 in perimeter tube.
  - Wheel wells are cut right through; the perimeter tube bridges over each wheel.
  - The frame is level. The tower is gone.
  - The top rail (a flat bar standing on the perimeter tube, 1 mm thick in the
    print), the steering keep-out block in the front bay and the old tow pocket
    under the front-left corner are all estimates; see measurements.json.
  - Cross members are not drawn separately: the solid between the pockets
    stands in for them. Their estimated stations are in measurements.json.

build_body(notches=...) is also used by ../receivers/make_receivers.py, which
cuts the rail where each receiver crosses it.
"""
import base64
import json
from pathlib import Path

import numpy as np
import trimesh
from manifold3d import CrossSection, JoinType, Manifold, OpType

HERE = Path(__file__).parent
M = json.loads((HERE / "../../base vehicle/measure/measurements.json").read_text())

SCALE = 25.4 / 12.0            # mm of model per inch of car
AXLE_D_MM = 3.0                # printed axle, or a 3 mm rod / bamboo skewer
BODY_HOLE_MM = 3.5             # axle turns freely in the body
WHEEL_HOLE_MM = 3.15           # wheel is a light press on the axle
SEG = 72


def inch(mm):
    return mm / SCALE


F = M["frame"]
L, WF, WR, TUBE = F["length"], F["width_front"], F["width_rear"], F["rail_tube"]
DECK = M["heights"]["model_deck_top"]
FLOOR = M["model_assumptions"]["pocket_floor"]
AXLES = {"front": M["axles"]["model"]["front_axle_x"], "rear": M["axles"]["model"]["rear_axle_x"]}
WHEEL_D, WHEEL_W = M["wheels"]["diameter"], M["wheels"]["width"]
BAY_DEPTH = max(b["depth"] for b in M["bays"])
Z_BOT = DECK - BAY_DEPTH - FLOOR


def width_at(x):
    return WF + (WR - WF) * x / L


def box(x0, x1, y0, y1, z0, z1):
    y0, y1 = sorted((y0, y1))
    return Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])


def y_cylinder(x, z, d, length):
    """Cylinder along Y, centred on the centreline."""
    c = Manifold.cylinder(length, d / 2, d / 2, SEG, True)
    return c.rotate([90, 0, 0]).translate([x, 0, z])


def wheel_centre_y(ax):
    """Wheel sits in the middle of its well."""
    well_w = M["wheel_wells"]["front"]["width"]
    return width_at(ax) / 2 - TUBE - well_w / 2


RAIL = M["top_rail"]
RAIL_T = RAIL["model_thickness_mm"] / SCALE     # printable wall, thicker than the real flat bar
STEER = next(k for k in M["keep_out"] if k["name"] == "steering")
TOW = M["tow_pocket"]


def outline():
    return CrossSection([[(0, -WF / 2), (L, -WR / 2), (L, WR / 2), (0, WF / 2)]])


def build_rail(notches=()):
    """Flat bar on top of the perimeter tube, outer face RAIL['inset'] in from the edge.

    notches: boxes (x0, x1, y0, y1) in plan where a receiver crosses; the rail is cut there."""
    o = outline()
    ring = o.offset(-RAIL["inset"], JoinType.Miter) - o.offset(-RAIL["inset"] - RAIL_T, JoinType.Miter)
    rail = ring.extrude(RAIL["height"]).translate([0, 0, DECK - 0.01])
    if notches:
        rail = rail - Manifold.batch_boolean([box(x0, x1, y0, y1, DECK - 1, DECK + RAIL["height"] + 1)
                                              for x0, x1, y0, y1 in notches], OpType.Add)
    return rail


def build_steering():
    k = STEER
    return box(k["x0"], k["x1"], k["y0"], k["y1"], DECK - BAY_DEPTH, k["z1"])


def build_tow_pocket():
    """Square stub under the front-left corner, mouth forward. Its underside is a
    45 degree wedge back into the body so it prints without support."""
    t, h, y, z = TOW, TOW["size"] / 2, TOW["y"], TOW["z"]
    stub = box(t["x0"], t["x1"], y - h, y + h, z - h, z + h)
    run = t["x1"] - t["x0"]
    wedge = (CrossSection([[(0, 0), (run, -run), (run, 0)]]).extrude(2 * h)
             .rotate([90, 0, 0]).translate([t["x0"], y + h, z - h]))
    bore = box(t["x0"] - 1, t["x1"] - 0.3, y - t["bore"] / 2, y + t["bore"] / 2, z - t["bore"] / 2, z + t["bore"] / 2)
    return (stub + wedge) - bore


def build_body(notches=()):
    body = outline().extrude(DECK - Z_BOT).translate([0, 0, Z_BOT])
    cuts = []
    for b in M["bays"]:
        x0, hw = b["x0"], b["width"] / 2
        cuts.append(box(x0, x0 + b["length"], -hw, hw, DECK - b["depth"], DECK + 1))
    for end, ax in AXLES.items():
        well = M["wheel_wells"][end]
        x0, x1 = ax - well["length"] / 2, ax + well["length"] / 2
        rail_in = width_at(ax) / 2 - TUBE
        for s in (-1, 1):
            # open from above, inside the tube
            cuts.append(box(x0, x1, s * (rail_in - well["width"]), s * rail_in, Z_BOT - 1, DECK + 1))
            # open to the side, under the tube
            cuts.append(box(x0, x1, s * (rail_in - 0.01), s * (WF / 2 + 1), Z_BOT - 1, DECK - TUBE))
        cuts.append(y_cylinder(ax, WHEEL_D / 2, inch(BODY_HOLE_MM), WF + 2))
    body = body - Manifold.batch_boolean(cuts, OpType.Add)
    return body + build_rail(notches) + build_steering() + build_tow_pocket()


def build_wheel():
    """Axis along Z, sitting on z = 0."""
    tyre = Manifold.cylinder(WHEEL_W, WHEEL_D / 2, WHEEL_D / 2, SEG)
    hole = Manifold.cylinder(WHEEL_W + 2, inch(WHEEL_HOLE_MM) / 2, inch(WHEEL_HOLE_MM) / 2, 48).translate([0, 0, -1])
    # shallow dish on each face so it reads as a wheel, not a puck
    dish_r, dish_d = WHEEL_D / 2 - 3.2, 0.35
    dish = Manifold.cylinder(dish_d + 1, dish_r, dish_r, SEG)
    hub = Manifold.cylinder(WHEEL_W, 1.6, 1.6, 48)
    wheel = tyre - dish.translate([0, 0, WHEEL_W - dish_d]) - dish.translate([0, 0, -1])
    return (wheel + hub) - hole


def axle_length():
    y = wheel_centre_y(AXLES["front"]) + WHEEL_W / 2
    return 2 * y + 0.6


def build_axle():
    """Along X, flat on z = 0."""
    r = inch(AXLE_D_MM) / 2
    n = axle_length()
    rod = Manifold.cylinder(n, r, r, 48, True).rotate([0, 90, 0])
    flat = 0.72 * r
    rod = rod - box(-n, n, -1, 1, -1, -flat)
    return rod.translate([0, 0, flat])


def to_mesh(m, scale=SCALE):
    mesh = m.scale([scale] * 3).to_mesh()
    t = trimesh.Trimesh(vertices=np.asarray(mesh.vert_properties)[:, :3], faces=np.asarray(mesh.tri_verts), process=True)
    assert t.is_watertight, "mesh is not watertight"
    return t


def main():
    body, wheel, axle = build_body(), build_wheel(), build_axle()

    # --- print parts -------------------------------------------------------
    body_p = to_mesh(body.translate([0, 0, -Z_BOT]))
    wheel_p, axle_p = to_mesh(wheel), to_mesh(axle)
    body_p.export(HERE / "base-body.stl")
    wheel_p.export(HERE / "base-wheel.stl")
    axle_p.export(HERE / "base-axle.stl")

    scene = trimesh.Scene()
    scene.add_geometry(body_p, node_name="body", geom_name="body")
    wd = WHEEL_D * SCALE
    row_y = WF * SCALE / 2 + wd / 2 + 6
    for i in range(4):
        w = wheel_p.copy()
        w.apply_translation([wd / 2 + i * (wd + 5), row_y, 0])
        scene.add_geometry(w, node_name=f"wheel{i + 1}", geom_name=f"wheel{i + 1}")
    for i in range(2):
        a = axle_p.copy()
        a.apply_translation([4 * (wd + 5) + axle_length() * SCALE / 2, row_y - 8 + i * 12, 0])
        scene.add_geometry(a, node_name=f"axle{i + 1}", geom_name=f"axle{i + 1}")
    scene.export(HERE / "base-plate.3mf")

    # --- assembled, for viewing ---------------------------------------------
    parts = [body]
    for ax in AXLES.values():
        cy = wheel_centre_y(ax)
        for s in (-1, 1):
            w = wheel.translate([0, 0, -WHEEL_W / 2]).rotate([90, 0, 0]).translate([ax, s * cy, WHEEL_D / 2])
            parts.append(w)
        parts.append(y_cylinder(ax, WHEEL_D / 2, inch(AXLE_D_MM), axle_length()))
    assembled = trimesh.util.concatenate([to_mesh(p) for p in parts])
    assembled.export(HERE / "base-assembled.stl")

    # --- data for the web viewer (real inches, no fetch needed) --------------
    def pack(ms):
        tris = np.concatenate([(t := to_mesh(m, 1.0)).vertices[t.faces].reshape(-1, 3) for m in ms])
        return base64.b64encode(tris.astype("<f4").tobytes()).decode()

    data = {
        "units": "in",
        "size": [L, WF, DECK],
        "parts": [
            {"name": "body", "kind": "frame", "positions": pack([parts[0] - build_steering()])},
            {"name": "steering", "kind": "keepout", "positions": pack([build_steering()])},
            {"name": "wheels", "kind": "wheel", "positions": pack([p for i, p in enumerate(parts[1:]) if i % 3 != 2])},
            {"name": "axles", "kind": "axle", "positions": pack(parts[3::3])},
        ],
    }
    (HERE / "base-model.js").write_text("window.BASE_MODEL = " + json.dumps(data) + ";\n")

    e = body_p.extents
    print(f"body  {e[0]:.1f} x {e[1]:.1f} x {e[2]:.1f} mm, {body_p.volume / 1000:.0f} cm3 solid")
    print(f"wheel {wheel_p.extents[0]:.1f} dia x {wheel_p.extents[2]:.1f} mm")
    print(f"axle  {axle_p.extents[0]:.1f} mm long")
    print(f"body underside sits {Z_BOT:.2f} in off the ground ({Z_BOT * SCALE:.1f} mm in the model)")
    return assembled


if __name__ == "__main__":
    main()
