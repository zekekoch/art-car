# Parts-bin labels

Label designs for the DYMO LabelWriter Duo, built by `scripts/make_part_labels.py`.

- **Compare the designs:** [preview/compare.png](preview/compare.png). Each `preview/design-X.pdf` is sized to the label, one page per part, so it prints 1:1 from the DYMO driver.
- **Names:** [label-names.csv](label-names.csv) holds the short, human name for each part (Label Name, Kind, Spec, Mount, Prefix, Bin), keyed by manufacturer part number. The script joins it with `../digikey-parts-owned.csv`. Right now it holds 6 sample parts.
- **Stock:** designs A to D default to 30336 (1" x 2-1/8") on the label side; `--size 30330` or `11355` for other stock. Design E is for the D1 12 mm tape side.

```
python3 scripts/make_part_labels.py --preview          # all designs
python3 scripts/make_part_labels.py --design D --mount TH
```
