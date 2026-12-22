# Assembly selection and placement review — 12 November 2026

Current package: `../manufacturing/assembly-reviewed-2026-11-12/`.
Earlier manufacturing outputs are retained. Backup before this revision:
`../../output/local/assembly-review-2026-11-12/before-assembly-review.zip`.

## Selected parts

- C1: **ROQANG VT1A102M0810 / C311227**, 1000 uF, 10 V, 8 x 10.2 mm.
  Manufacturer VT-series drawing page 5 recommends lands 3.5 x 2.5 mm with
  a 3.0 mm gap, matching the saved PCB exactly. Its body base is 8.3 x 8.3 mm.
  Negative stripe goes RIGHT, to pad 2 GND; pad 1 LEFT is +5V.
  C5246577 is a compatible land-pattern alternate, not an automatic BOM swap.
  Price and available quantity were not verified at checkout.
- J3: **XFCN PZ254R-11-03P / C492411**, right-angle, 2.54 mm pitch.
  Three pads retain 1.00 mm holes and 1.65 mm copper lands. Drawing recommends
  1.02 +/-0.05 mm holes for 0.64 mm square pins; nominal 1.00 mm is within
  that range. Factory finished-hole tolerance still needs to accommodate it.
  Fit mating pins toward the left edge. Pin 1=3V3, 2=TOUCH_OUT, 3=GND.
  The footprint fabrication rectangle is a pad-field guide, not a complete
  right-angle connector body/enclosure clearance model.
- U1: module accepted based on user confirmation. Marked **5V/GND/3.3V** at
  pins 1/2/3. Old BOM C492406 is actually a **seven-pin male** header, despite
  its former eight-pin/female description. Removed it from purchasing data.
  User confirmed male pins and personal hand-soldering of ESP32 modules for the first batch. Module and matching pins are customer-supplied parts. Recommended
  final construction uses both rows soldered, after confirming case clearance.
  The user reports a prior one-row test with case pressure; that does not verify
  a flat, stress-free installed fit. No replacement socket part was guessed.

Sources:
[ROQANG manufacturer drawing](https://datasheet.lcsc.com/datasheet/pdf/eb7aebdc886b89930b4ac2295e89f746.pdf?productCode=C311227),
[KNSCHA manufacturer drawing](https://datasheet.lcsc.com/datasheet/pdf/07bbbf906a00fe9cf8f13636e36ed571.pdf?productCode=C5246577),
[XFCN manufacturer drawing](https://datasheet.lcsc.com/datasheet/pdf/418fb7dbe1bfff0e78d149a4b979b328.pdf?productCode=C492411),
[C492406 listing](https://www.lcsc.com/product-detail/C492406.html).
Downloaded datasheets and rendered inspection pages are retained in the local backup directory.

## CPL audit

All 23 placement anchors were independently compared between the native KiCad
CSV export and the reopened PCB API: X, Y, rotation and side agree. Old CPL
had positive/downward Y, whereas native placement and Gerbers use upward Y.
New output uses native coordinates, mm, absolute origin, with negative Y.
PCBWay documents use of native KiCad position files:
[PCBWay instructions](https://www.pcbway.com/helpcenter/design_instruction/Generate_Position_File_in_Kicad.html).

| Part | X (mm) | Y (mm, Gerber convention) | Native rotation | Orientation reference |
|---|---:|---:|---:|---|
| C1 | 118.20 | -87.20 | 0 | Negative stripe right; pad 1 at 114.95,-87.20 |
| J1 | 106.50 | -98.00 | 0 | USB opening toward bottom board edge |
| J3 | 86.80 | -62.50 | 0 | THT pin-1 anchor; mating pins left |
| J4 | 88.25 | -86.00 | -90 (=270) | Cable opening left; pad 1 at 90.10,-84.125 |
| J5 | 88.25 | -75.50 | -90 (=270) | Cable opening left; pad 1 at 90.10,-72.375 |
| U1 | 101.62 | -73.39 | 0 | Hand-fitted module; power row right |

`CPL-PCBWay-SMD.csv` contains the 18 SMD parts. `CPL-KiCad-all.csv` also
contains THT reference anchors; a pin-1 anchor is not a component body centre.
`placement-pad-audit.json` lists every pad's net and physical coordinates.
JST library origins are placement anchors; body/pickup offsets must be matched
to the assembler's library. No guessed assembler-specific rotation offsets
were applied. The assembler preview/library mapping has **not** been verified;
check C1 polarity and J1/J4/J5 direction using this table and the pad audit.

## Checks and scope

- Native KiCad 10.0.8 DRC with refill, all-track-errors, schematic parity and all
  severities: **0 violations, 0 unconnected, 0 parity differences**.
- Native ERC all severities: **0 violations**. Existing ignored checks retained;
  no checks suppressed for this change.
- Antenna geometry and all 26 GND pad connections pass independently.
- Compared with backup: all copper tracks/vias, placement coordinates, pad
  geometry/net assignments and board outline unchanged.
- Assembly SVG rendered and visually inspected; power labels are legible.
- Corrected generator's stale capacitor lands to match the already saved PCB,
  updated C1/J3 selection sources and provided fresh native-placement export.
- No physical hardware was operated. Power isolation, matrix signal thresholds,
  high-current thermal performance and factory assembly acceptance remain open.

Evidence: [DRC](assembly-2026-11-12-drc.json), [ERC](assembly-2026-11-12-erc.json),
[geometry](assembly-2026-11-12-geometry.json),
[assembly image](assembly-2026-11-12-top.png).
