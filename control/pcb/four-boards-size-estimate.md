# How much board M1 to M4 need together

Estimate of 5 December 2026, asked by Zeke: would all four drive boards fit one Othermill blank, or two? Two. Nothing here is laid out; the figures are `tools/board_fill.py` readings of the four board files.

## What the parts take

| Board | Outline today | Pad area of its parts | Parts' share |
|---|---|---|---|
| M1 Core rev A | 110 x 92 mm | 1,895 mm² | 19 % |
| M2 Safety, surface-mount (`drive-safety-m2-smd`, routed, not built) | 58 x 47 mm | 429 mm² | 16 % |
| M3 Sevcon rev B | 65 x 80 mm | 907 mm² | 17 % |
| M4 Steering rev A | 70 x 58 mm | 347 mm² | 9 % |
| Total | 22,106 mm² | 3,578 mm² | |

A blank is 4 x 5 in, 101.6 x 127 mm, 12,903 mm² (`docs/bench.md`). Taking 2 mm off each edge for the bracket and the outline cut leaves about 97.6 x 123 mm, 12,005 mm². The 2 mm is a guess; measure what Bantam and the bracket need.

## One blank

All four on one blank would put the parts on 30 % of it. The densest board built so far is M1 at 19 %, and M2's surface-mount layout would not route at 20 % (50 x 42 mm). One board in place of four also drops the connectors between them: M1's Safety, Sevcon and Steering connectors and their mates on M2, M3 and M4, about 46 pins, roughly 330 mm² of pads. That brings the parts to about 3,250 mm², still 27 % of a blank, before M3's 4 mm isolation gap. Not on one blank at the densities these boards have routed at.

## Two blanks

At 17 to 19 %, the 3,578 mm² of parts need 18,800 to 21,000 mm²: more than one blank, less than two (24,010 mm² usable).

- **Four separate boards** fit two blanks as they are, if M4 is redrawn at its sized outline (its README's Next rev): M1 fills most of one blank (110 x 92 mm, turned so its 110 mm runs along the 127 mm side); M3 (65 x 80 mm) and the surface-mount M2 (58 x 47 mm) go side by side on the other, 123 mm of its 123 mm length, so that pair needs checking against the real margin; M4 then needs a third blank or the strip left beside M3.
- **Two combined boards** is the split that fits with room: M1 with M2 on one (2,324 mm² of parts, 19 % of a blank, the same share M1 has today), M3 with M4 on the other (1,254 mm², 10 % of a blank, so that board can be about 75 x 100 mm). M1 and M2 are both logic-side boards; M3 keeps its isolation gap and gains M4, which is also logic-side, on its logic half.

## What this does not cover

- M5 Brake is not laid out and is not counted.
- Combining boards moves connectors and undoes the decision of 3 December 2026 to keep M4 and M5 separate boards only if M5 joins; M4 with M3 does not touch it.
- A combined M1 and M2 puts the safety chip on the board it supervises. The loop still cuts +5V_SAFE in hardware; whether one board is acceptable there is Zeke's call.
