# Pod receivers on the Taylor-Dunn frame: two layouts

Drawn 3 December 2026; side pods moved out to sit on the outer rail only on 4 December (moments below are for that). Both layouts weld the 2½ × 3½ × 0.188 receiver tubes on top of the frame, on edge, and build the deck over them. Every pod keeps two 2 × 3 × 0.188 arms (no side wiggle), 13 in engaged, hitch pin 2 in from the mouth. Inches throughout unless marked mm.

Open `index.html` in this folder for both plans and both 3D models side by side.

**Decided 4 December 2026: option A.** Two chair designs on it are in `../chairs/`. It is the only one that crosses no bay: battery, electronics and motor stay open from the top, and the front and back bays only lose a strip along each edge to the end-pod receivers. What it costs is off-centre arms and a dependence on where the cross members really are, which is one afternoon with a tape.

## The two layouts

|  | A: tubes on the cross members | B: tubes centred under each pod |
|---|---|---|
| Plan | `plan-A.svg` | `plan-B.svg` |
| Through tubes at (from front face) | 19.25, 42, 74.25, 98 | 14.75, 30.75, 88.25, 104.25 |
| Side pod centres | 23.25 and 95.25 | 22.75 and 96.25 |
| Walkway between pods, each side | **24.0** | **25.5** |
| Arms from pod centre, front pods | −4 and +18.75 | −8 and +8 |
| Arms from pod centre, rear pods | −21 and +2.75 | −8 and +8 |
| Bays crossed by a tube | none | front, motor opening, back |
| Steering keep-out | tube at 19.25 over its back 2 in | tube at 14.75 over 2.5 in of it |
| Worst arm moment, static (in-lb) | 10,486 (rear pods) | 7,170 (rear pods) |
| Stress at ×3 in 2×3×3/16 | 23.0 ksi; 18.5 in ¼ wall | 15.7 ksi |
| Pod patterns | two (front and rear arms differ) | one (all four side pods identical) |

The September design for scale: 6,220 in-lb, 13.6 ksi.

### Bay access

- **Battery and electronics** sit under the walkway in both options, so the walkway deck is where their hatches go. The side pods sit on the outer 1½ in rail only (their open end 21.5 in off the centreline, moved out from 15 on 4 December 2026), so they cover none of the interior bays.
- **Motor opening**: open in A. In B the 88.25 tube runs straight across it.
- **Front and back bays**: the end-pod receivers run lengthwise just inside the top rail on both sides (y ±19.7 front, ±19.3 rear), which puts each one about 2½ in over the front bay's edge and 1 in over the back bay's. The middle of both bays stays open in A. In B a through tube also crosses each of them.
- **"Pods act as lids over the bays"** only holds for the outer strips of the front and back bays (about 29 % and 21 % of their area). The bays that matter are under the walkway, so they need deck hatches, not a lifted pod.
- **"Receivers over the bay walls keep the bays clear"** holds for A if the cross members are where they are drawn: the 42 tube hangs ½ in into the battery bay, and the 74.25 tube sits on the 1½ in strip between electronics and motor and hangs ½ in into each.

### Deck over the receivers

The receivers stand 3½ in on top of the frame, so the deck goes on 2×4 joists on edge (3½ in, the same height as the tubes) running across between them, with ¾ ply on top. Deck and pod floor both end up at about 23½ in, 4¼ in above today's frame top. Each joist needs a notch where it crosses the top rail, the same way each receiver does.

### Structure

Both layouts use tubes that run the full width, so a pod's moment is balanced through the tube from one side of the car to the other and the frame only carries the vertical load. The receivers sit on the perimeter tube at each edge, through the notch in the top rail, and on a cross member under them where there is one.

- **A** puts every tube on a cross member, so each one is welded at both edges and in the middle. The price is off-centre arms: the far arm takes most of the load (the rear pods' inner arm carries 10,486 in-lb against 3,251 on the other, and the front pods' far arm 9,643), so those arms should be 2 × 3 × ¼ wall at least; at 18.5 ksi (40 % of yield) a 2 × 4 arm is worth pricing, and the front and rear pods need different arm spacings.
- **B** centres the arms on every pod (16 in apart), which splits the load evenly and makes all four side pods the same. But its tubes land between cross members, so they only touch the frame at the two edges, and three of them cross bays. To get into the motor opening or the front and back bays you would have to make the middle of those tubes removable, which turns them into bolted or pinned moment joints; loveseat.md explains why we moved away from those.
- **End pods**, both options: two lengthwise receivers each, just inside the rail, 18 in long at the front and about 20 in at the rear in A (13½ in in B, because the first and last through tubes are closer to the ends). The rear end pod's arms are 38.6 in apart. The driver pod uses the same pair; its load is not computed here and should be checked once the driver pod is drawn on this frame.
- **Full-size stop collar.** Weld a collar on each real arm where it should bottom on the receiver mouth, so the pin holes line up without anyone measuring. The 1:12 tongues have the same collar.

## What still needs a tape

1. **Cross members**: where each one is from the front face, its size, and its top against the perimeter tube. A only works where they are.
2. **Steering**: how high the column, motor and gearbox come up in the front bay, and where. Both options' first tube runs over the estimated keep-out box; A only clips its back 2 in, and moving A's first tube back an inch or two fixes it if the cross member allows.
3. **Top rail**: inset, height, thickness, and whether it runs all the way round.
4. **Rear deck height**: the 25.75 reading at the rear is still unexplained, and every tube height depends on it.
5. **Front tow pocket**: size and height (it sits under A's and B's front-left end receiver).

All of these are in `base vehicle/measure/measurements.json` marked as estimates, and listed in `measurements.md`.

## Printing at 1:12

`print-A.3mf` and `print-B.3mf` each hold one plate: the body with the top rail notched for that option's receivers, its eight receivers, and 12 tongues. The same parts are in `body-A.stl`, `receivers-A.stl` (and B) and `tongue.stl`. `assembled-A.stl` and `assembled-B.stl` show everything in place, pods included.

- **Receivers** print lying on a tall face so the pin holes come out vertical, then glue into the rail notches. Wall 0.9 mm, outside 5.3 × 7.4 mm.
- **Tongues** are 2.99 × 5.11 mm, 0.25 mm per side smaller than the receiver bore, with a 1 mm stop collar on the three faces off the bed. When the collar bottoms on the receiver mouth, the tongue's 2.0 mm hole lines up with the receiver's.
- **Pins** are 1.75 mm filament. The receiver holes are 2.0 mm slotted 0.5 mm along the tube, so a small print error still lets the pin through.
- The body is 258 mm long with the tow pocket, so on a 256 mm bed turn it to the diagonal.

## Files

- `make_receivers.py` rebuilds everything here from `measurements.json` (needs manifold3d, trimesh, numpy, networkx, lxml).
- `plan-A.svg`, `plan-B.svg`: plan views over the measured base.
- `option-A.js`, `option-B.js`: data for the 3D viewer in `index.html` (it reuses `../base-vehicle/viewer.js`).
- `summary.json`: every number in this file, per option.
- The base model itself (`../base-vehicle/make_base_model.py`) now also draws the top rail, the steering keep-out and the front tow pocket. The estimated cross members sit in the solid deck between the bays of that simplified body, so they show in the plans (hatched) and in measurements.json rather than as a separate printed part.
