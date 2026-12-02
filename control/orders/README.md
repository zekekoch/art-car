# DigiKey orders

Every DigiKey order found in Zeke's mail: 15 orders from 2019-08-05 to 2026-11-24, $3,264.61 in total.

- **Parts list:** [digikey-parts-owned.md](digikey-parts-owned.md), grouped by category, and [digikey-parts-owned.csv](digikey-parts-owned.csv) to sort or filter. One row per DigiKey part number, with total quantity bought and which orders it came from.
- **Orders:** one file per order below, named `date_SO<sales order>.md` so they sort by date.

Before ordering, search the CSV for the manufacturer part number, not just the DigiKey number. The same chip often has several DigiKey numbers (cut tape, reel, tube).

## Orders

| Date | Order | Lines | Parts | Total | Source |
|---|---|---:|---:|---:|---|
| 2019-08-05 | [SO60652816](2019-08-05_SO60652816.md) | 5 | $87.96 | $104.43 | invoice |
| 2019-08-07 | [SO60681325](2019-08-07_SO60681325.md) | 2 | $50.14 | $59.39 | invoice |
| 2020-04-04 | [SO63712611](2020-04-04_SO63712611.md) | 4 | $57.55 | $67.43 | invoice |
| 2021-09-07 | [SO71633106](2021-09-07_SO71633106.md) | 29 | $644.68 | $758.74 | invoice |
| 2022-02-13 | [SO74259718](2022-02-13_SO74259718.md) | 4 | $94.55 | $107.69 | invoice |
| 2022-04-03 | [SO75148313](2022-04-03_SO75148313.md) | 1 | $31.07 | $40.74 | invoice |
| 2024-10-06 | [SO89048416](2024-10-06_SO89048416.md) | 5 | $51.95 | $63.20 | order acknowledgement |
| 2024-10-07 | [SO89055531](2024-10-07_SO89055531.md) | 8 | $52.07 | $68.57 | order acknowledgement |
| 2024-10-07 | [SO89062920](2024-10-07_SO89062920.md) | 10 | $85.18 | $106.23 | order acknowledgement |
| 2025-08-10 | [SO94113002](2025-08-10_SO94113002.md) | 21 | $201.02 | $237.97 | order acknowledgement |
| 2025-09-04 | [SO94546909](2025-09-04_SO94546909.md) | 4 | $154.52 | $183.56 | order acknowledgement |
| 2026-10-26 | [SO102496128](2026-10-26_SO102496128.md) | 4 | $53.16 | $75.49 | order acknowledgement |
| 2026-11-13 | [SO102904594](2026-11-13_SO102904594.md) | 54 | $859.24 | $993.46 | order acknowledgement |
| 2026-11-23 | [SO103115386](2026-11-23_SO103115386.md) | 13 | $80.07 | $107.40 | order acknowledgement |
| 2026-11-24 | [SO103140617](2026-11-24_SO103140617.md) | 38 | $235.42 | $290.31 | order acknowledgement |

## How this was built

- Line items come from the PDF that DigiKey attached to each email. 2019 to 2022 orders use the invoice. 2024 to 2026 orders use the order acknowledgement, because their invoices aren't in the mail. Quantities on an acknowledgement are what was ordered, not necessarily what shipped.
- No line in any document shows a backorder or a cancellation. SO102904594 and SO103140617 were delayed and later shipped in full, per DigiKey's shipping emails.
- A few 2021 invoice lines show the Molex part number in the DigiKey part column. They're kept as DigiKey printed them.
- Parts bought from other sellers (Adafruit, Amazon, Mouser, LCSC) aren't here.
- The original PDFs aren't in this repo because they show a shipping address. They're kept privately in the project files.

## Checked against the next-rev to-buy list

- **ATtiny1614:** 25 already bought on 2020-04-04 (ATTINY1614-SSN, tube instead of reel). The list asks for 5.
- **Micro-Fit 3.0 crimp terminals 0430300007:** 75 bought on 2026-11-13. The list asks for 100.
- **SL 3-pin header:** 25 right-angle headers (0705550037) bought in 2021. The list asks for the vertical 70543-0002, which hasn't been bought.
- Everything else on the list hasn't been bought from DigiKey: SN74HCT08DR, UPDI Friend 5879, Micro-Fit 10-pos and 3-pos headers and housings (only 6- and 8-pos are owned), SL 6-pos header and housing, SL 3-pos housing, Pololu 2992, Molex crimper 63819 and the Mill-Max socket.
