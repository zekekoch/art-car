# Parts labels

Labels for the DYMO LabelWriter Duo, built by `scripts/make_part_labels.py` from [label-names.csv](label-names.csv).

- **Through-hole and off-board parts** (Stanley case cups): design A on 30347 labels (1" x 1-1/2"). Name at the top, capped at the size "SL header 5-pin" prints at so every label matches, then kind and spec, then `dk:` and the DigiKey part number. Print file: [print/labels-TH.pdf](print/labels-TH.pdf), review sheet: [print/review-labels-TH.png](print/review-labels-TH.png).
- **SMD parts** (WENTAI boxes): design T on 1/2" D1 tape. Three centred lines (name, package and rating, `dk:` number), 22 mm of text per label; a few run longer when the DigiKey number won't fit. Labels are laid end to end in long strips (8 a strip at most, one strip per PDF page) with cut ticks between them, so the tape leader is spent once per strip. Print file: [print/tape-SMD.pdf](print/tape-SMD.pdf), review sheet: [print/review-tape-SMD.png](print/review-tape-SMD.png).
- **November 2026 orders only:** [print/labels-TH-2026-11.pdf](print/labels-TH-2026-11.pdf) (72 labels) and [print/tape-SMD-2026-11.pdf](print/tape-SMD-2026-11.pdf) (28 labels on 4 strips), with review sheets beside them.
- **Rotation tests:** [print/test-TH-rotate.pdf](print/test-TH-rotate.pdf) and [print/test-SMD-rotate.pdf](print/test-SMD-rotate.pdf), one label each turned a quarter turn both ways on a portrait page (page 1 = `--rotate 90`, page 2 = `--rotate 270`). Print both pages at actual size, then rerun with the `--rotate` that came out upright.
- **Samples:** [preview/compare.png](preview/compare.png).

Each PDF page is one label at its real size, in print order: through-hole first, then off-board parts (crimps, housings, cables, tools), sorted by category and value.

## label-names.csv

One row per DigiKey part number in `../digikey-parts-owned.csv`. Edit the **Label Name**, **Kind** and **Spec** columns to change what prints; **Mount** is `TH`, `SMD` or `other` (off-board, printed with TH). Category and Description are copied from the parts list for reference.

For 39 parts (IO Audio, some Molex Nano-Fit, two cables) DigiKey's invoice shows the maker's number in place of a DigiKey number, so their `dk:` line shows that.

```
python3 scripts/make_part_labels.py            # every part: print/*.pdf + review sheets
python3 scripts/make_part_labels.py --sample   # the sample parts: preview/
python3 scripts/make_part_labels.py --month 2026-11 --test   # one month's orders + test labels
python3 scripts/make_part_labels.py --per-strip 5            # shorter SMD strips
```
