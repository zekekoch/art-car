# Parts-bin labels

Label designs for the DYMO LabelWriter Duo, built by `scripts/make_part_labels.py`.

- **Compare the designs:** [preview/compare.png](preview/compare.png). Each `preview/design-X.pdf` is sized to the label, one page per part, so it prints 1:1 from the DYMO driver.
- **Names:** [label-names.csv](label-names.csv) holds the short, human name for each part (Label Name, Kind, Spec, Mount, Prefix, Bin), keyed by manufacturer part number. The script joins it with `../digikey-parts-owned.csv`. Right now it holds 6 sample parts.
- **Stock:** designs A to D default to 30347 (1" x 1-1/2"), sized for the cup lids in the Stanley organizers; `--size 30336`, `30330` or `11355` for other stock. Design E is for the 1/2" (12 mm) D1 tape side, the same tape as the case handles.

```
python3 scripts/make_part_labels.py --preview          # all designs
python3 scripts/make_part_labels.py --design D --mount TH
```
