# Two chairs on the option A receivers

Drawn 4 December 2026 on the receiver layout decided that day (`../receivers/`, option A). Inches throughout. Open `index.html` for both 3D models.

Both chairs keep the same six pods, the same U footprint (48 × 36, driver 52 × 42) and the same seat: 17 in to the cushion, 20 in deep against the back, consoles past 70° at each end of the arc, rim 25 in over the pod floor (pod floor 23.5 in off the ground). These are massing models to compare the look and the envelope, not built designs.

- **Plan of record** (`por.js`): the loveseat pod from `../../loveseat.md`: six flat light-module facets on the arc, fabric band at the rim, mirror skirt under the floor. No shade per pod.
- **Plan of record roof**: `por.js` also carries the cloverleaf from `plan/roof.html`, refitted to these pods: six r 32 leaves centred on the pods, middle filled, rim top 102 in, 3 in lit fascia, twelve 41 x 21 flex panels, ~140 sq ft of shade. Its eight posts drop into sockets that are part of the car whichever top it wears: four on brackets bolted to the outside of the rail at the walkway gaps, two on the front face of the frame (between the driver pod's arc and its arms), two on top of the rear rail. None lands on a pod or over an interior bay; 75½ in headroom over the deck. The sockets show in all three models.
- **Plan of record with disc canopies** (`disc.js`, Zeke 4 Dec 2026): chair 1 with the devo hat's per-pod canopy and post, but one flat 3 in aluminium disc with a lit edge instead of the stepped pyramid. Same heights and sizes as the devo hat; two flex panels on each 60 in disc, one on each 48 in disc (ten in all, ~1 kW). Tallest point 103 in.
- **Devo hat** (`devo.js`), from Selina's sketch (`../../sketches/devo-hat.png`): four red bands stepping 1¼ in wider toward the top with a lit groove between each, a chrome foot band, a dark padded rim roll, and a 2½ in curved post from the back of the tub (35° off the centre line) to a round stepped canopy with a solar disc on top.

## Devo hat canopies

- 60 in across on the four side pods, 48 in on the driver and rear pods. Solar discs ~4 sq ft each on the sides, ~2.5 on the ends, ~21 sq ft in all.
- Side pods sit on the outer 1½ in rail only, so left and right canopies clear by 7 in; all four at 100 in to the underside. Driver 96. Rear pod overlaps its neighbours by 4½ in and sits under them at 92. Highest point 113 in.
- Lowest headroom: rear pod, 68½ in over its pod floor (about 15 in over a seated head).
- Open: post section and base joint, canopy weight and wind load, how the canopy and post come off for the trailer.

## Print at 1:12 (`print/`)

One base, two sets of pods (chair 1 with discs, and the devo hat) and the cloverleaf roof, as 3MF plates for a 256 mm Bambu bed. `print/contents.txt` lists what is on each plate; `make_chairs_print.py` rebuilds them.

- **Base**: `base-body.3mf` (the frame, turned to the bed diagonal, with the two rear roof-post sockets) and `base-receivers.3mf` (its eight receivers to glue into the rail notches, plus the six roof-post brackets that glue to the outside of the rail and the front face).
- **Pods**: the arms are printed on as tongues sized to the printed receivers (0.25 mm a side), with a 1 mm stop collar and a 2.0 mm cross hole for a 1.75 mm filament pin. Slide in until the collar stops, push the pin. Pods stand on their arms with the floor 1–2 mm up and the curved post leaning out: tree supports on.
- **Canopies**: print flat, no supports; a socket underneath takes the peg on top of the post.
- **Roof**: four quarters, printed top face down (panels are engraved, not raised), with bosses underneath for the posts; eight 4.2 mm posts lying flat. Glue the quarters edge to edge.
- Checked in the script: no pod clashes with the base or receivers when plugged in, and no two parts overlap on a plate. The first receiver tube clips the estimated steering block (as above), so the printed base lets the tube through.

## Files

- `make_chairs_print.py` builds the `print/` plates from the same geometry.
- `make_chairs.py` rebuilds everything here (needs manifold3d, trimesh, numpy; imports `../receivers/make_receivers.py`).
- `por.js`, `devo.js`: viewer data; `../base-vehicle/viewer.js` now takes a per-part colour and a `layer` for the Pods checkbox.
- `assembled-por.stl`, `assembled-devo.stl`: everything in place, for looking at (not watertight, not for printing).
- `preview-por.png`, `preview-devo.png`, `summary.json`.
