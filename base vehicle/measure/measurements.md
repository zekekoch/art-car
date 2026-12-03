# Base vehicle measurements

Hand-measured 2 December 2026 on the printed sheet (`measurement-sheet.pdf`), then corrected by Zeke the same day. Inches throughout. Model-ready values are in [`measurements.json`](measurements.json). [`views.svg`](views.svg) is the four-view drawing (`make_views.py`), and the printable 1:12 model is in [`model/base-vehicle/`](../../model/base-vehicle/). The filled-in sheet pages and tape photos (IMG_3079 to IMG_3090) are kept locally in `photos/`, not in the repo.

Status: partial. Frame outline, axle positions, bays, wheel wells and wheel diameter are in. Track, tire width, cross members and attachment points are still blank; tire width is still the 28 Oct video estimate.

## Decisions for the model

- **Frame length is 119** (9' 11"). The 12' 11" written on the sheet was an error.
- **Axle positions were taken by eye** from above. Being off a bit in the model is fine.
- **The frame is raked; the model is level.** The underside runs from 9 off the floor at the front to 11 at the rear. Burden carriers are built this way and settle under load. Adjust after load testing.
- **Battery bay is a plain rectangle in the model.** The real opening has a lip and the interior is slightly larger.
- **The top outer frame is 1.5 tube steel.** The front is a little wider than the rear (the original owner's welding).
- **Every bay is a rectangular opening 13 deep in the model**, inset inside the perimeter tube.
- **The tower is being removed** and is not drawn or modelled.

## Frame and axles

| Key | Measure | Inches | Video est. | Note |
|---|---|---|---|---|
| A | Frame length, rear face to front face | 119 | 121 | |
| B1 | Width outside the rails, front | 46 | 45 | |
| B2 | Width, middle | 45 | 45 | |
| B3 | Width, rear | 45 | 45 | |
| C | Diagonal LF to RR | 127 | 129 | |
| D | Diagonal RF to LR | 127 | 129 | C = D, frame is square |
| E | Rear face to rear axle centre | 32.5 | 44 | By eye |
| F | Wheelbase | 54.5 | 55 | By eye |
| G | Front axle centre to front face | 29.5 | 22 | By eye |

E + F + G = 116.5, 2.5 short of 119. The model holds the wheelbase at 54.5 and splits the 2.5 between the overhangs: front axle 30.75 from the front face, rear axle 33.75 from the rear face.

Against the video model the wheelbase matches, but both axles sit about 8 to 11 further rearward. The differential in `photos/IMG_3081.jpeg` sits at roughly 87 to 91 on the tape from the front, which supports the measured E.

## Heights

| Key | Measure | Inches | Note |
|---|---|---|---|
| L1 | Ground to deck top, front left | 19.5 | |
| L1 | Ground to deck top, front right | 19 | |
| L2 | Ground to deck top, rear | 25.75 | Corners not given |
| | Ground to frame underside, front | 9 | Zeke, 2 Dec |
| | Ground to frame underside, rear | 11 | Zeke, 2 Dec |
| N | Lowest point under the frame | 3 | Bracket holding the rear axle |

**Open:** the underside rises 2 front to rear but the deck-top readings differ by 6.25. Rake explains 2. Either the rear top surface is about 4 higher than the front, or L2 was taken to something other than the rail top. The model uses 19.25 (the front reading) as its one deck height until this is settled.

## Bays

Length runs along the vehicle, width across it.

| What | Length | Width | Depth | Source |
|---|---|---|---|---|
| Front bay | 16.5 | 42.5 | 4.5 | Zeke, 2 Dec. Depth is the sheet's height figure, unconfirmed. Model uses 13. |
| Battery | 22.25 | 38 | 10 | Length is the opening, lip to lip. Assumes the 22.25 runs along the vehicle. Model uses 13 deep. |
| Electronics | 7 | 32 | | Sheet |
| Motor | 18 | 11.5 | | Sheet. Opening over the motor; which figure is length is not stated. |
| Back bay | 17 | 38 | 13 | Sheet |

No stations or offsets were written for the bays. Positions in the JSON are placed for the model: wheel wells centred on the axles, bays packed between them with a tube width between neighbours.

## Wheel wells and wheels

| What | Inches | Source |
|---|---|---|
| Front wheel wells | 21 × 9 | Zeke, 2 Dec, from above |
| Rear wheel wells | 20.5 × 9 | Zeke, 2 Dec, from above |
| Wheel diameter | about 17 | Replacement wheels from etrailer; receipt not found |
| Tire width | 5.7 | Video estimate |

## Reading the tape photos

The sheet defines station from the **rear** face. In the lengthwise photos (`IMG_3079` to `IMG_3082`) the tape is hooked at the **front**, at the tower. Sheet station = 119 − tape reading.

Layout off the photos, tape-from-front, ±1:

| From front | What |
|---|---|
| 0–20 | Tower base, steering gearbox, diamond-plate footwells |
| ~20 | Cross member |
| 20–40 | Plywood deck panels; brake master cylinder on the centreline |
| ~40–41 | Piano hinge and cross member at the front edge of the battery bay |
| 41–60 | Battery bay (16 cells, BMS) |
| 60–66.5 | Electronics bay |
| 67–98 | Motor and rear axle; differential at ~87–91 |
| 100–117 | Back bay (charger, inverter, DC-DC converter) |
| ~119 | Frame rear face |

The battery bay reads about 19 long on the tape against 22.25 measured at the opening, so treat photo positions as ±3.

Width photos (`IMG_3083` to `IMG_3087`): the tape reads about 46 to 47 to the outside of the separate outer side bar.

## Estimates added for the receiver layouts (3 December 2026)

None of these were measured. They are in measurements.json, marked as estimates, so the model and the receiver layouts in model/receivers/ can be drawn. Replace each with a tape reading.

- **Top rail.** A flat bar, about 1/4 thick, standing about 1.5 tall around the top of the frame with its outer face about 1.25 in from the edge, seen in the tape photos. The model draws it 1 mm thick at 1:12 so it prints, and notches it wherever a receiver crosses.
- **Cross members.** Drawn as 1.5 tube at 19.25, 42, 65.75, 74.25 and 98 from the front face, at the bay boundaries. The photos suggest roughly 20, 40 to 41, 60, 66.5 and 98 to 100, each give or take 3. Option A in model/receivers/ welds its receiver tubes onto these, so they matter.
- **Steering keep-out.** A box in the front bay, 8 to 20 from the front face, 3 to 13 right of centre, from the bay floor to 22 off the ground (above the deck). Drawn by eye to stand for the steering column, motor and gearbox.
- **Front tow pocket.** A 2 square stub with a 1.25 hole at the front left corner, sticking 3 past the front face, about 11 off the ground. By eye.

## Still to measure

- H, J, K: tire spans front and rear, and tire face against the rail at all four
- W: tire width, and the size printed on the sidewall
- U, V: front bumper and anything past the rear face
- Cross members and inner rails: where each one sits from the front face, its size, and its top height against the perimeter tube. Option A of the receiver layouts depends on these.
- Top rail: inset from the outer edge, height and thickness, and whether it runs all the way round
- Steering: how high the column, motor and gearbox come in the front bay, and how far from the front face and centre line
- Front tow pocket: size, height and how far it sticks out
- Existing attachment points on the perimeter
- Which surface the 25.75 rear height was taken to
