# Input protection lands — A0-11

`tools/make_input_footprints.py` generates exactly two files in
`source-footprints/`. It does not change the shared generator, other footprint
scripts, sourcing, schematic or PCB. Run it with the bundled KiCad Python:

```powershell
& '.tools/KiCad/10.0/bin/python.exe' dragon-firmware/hardware/v2/tools/make_input_footprints.py
```

The lands are independently transcribed from Texas Instruments dimensional
drawings. TI retains its document copyright and notices; this transcription does
not relicense TI documents or claim TI approval. Sources were visually checked:

- [TPS2663 SLVSE94G](https://www.ti.com/lit/ds/symlink/tps2663.pdf), PWP0020T drawing 4224598/A, October 2018: package outline, board layout and stencil example.
- [CSD18540Q5B SLPS488B](https://www.ti.com/lit/ds/symlink/csd18540q5b.pdf), page 1 top view, page 8 package dimensions, page 9 sections 7.2 and 7.3 copper and stencil.

## TI_PWP0020T_TPS26631

Top view: pins 1–10 run down the left, 20–11 down the right. The twenty
1.50 × 0.45 mm signal lands have 0.65 mm pitch, centers X ±2.90 mm and
Y −2.925 through +2.925 mm. Adjacent copper clearance is exactly 0.20 mm.

Pad 21 is GND: **3.4 × 6.5 mm copper**, an independent **2.96 × 2.96 mm mask
opening**, and **2.96 × 2.96 mm paste aperture**. Copper has no automatic mask
or paste layer. The mask opening is a filled F.Mask graphical rectangle so the
long copper thermal spreader remains masked. This implements the drawing's
solder-mask-defined thermal land rather than exposing the entire copper.

The paste example assumes a 0.125 mm stencil. No optional thermal vias are
created; their connection, filling/plugging/tenting and stencil process need
factory approval. Pin mapping is recorded in pad functions and below:

| Pads | Function |
| --- | --- |
| 1, 2, 3 | IN |
| 4 / 5 / 6 | B_GATE / DRV / IN_SYS |
| 7 / 8 / 9 / 10 | UVLO / OVP / GND / dVdT |
| 11 / 12 / 13 / 14 | ILIM / MODE / SHDN / IMON |
| 15 / 16 / 17 | FLT / PGTH / PGOOD |
| 18, 19, 20 | OUT |
| 21 | GND thermal copper |

## TI_CSD18540Q5B_ManufacturerLand

The page 9 board/stencil drawing is rotated 180 degrees relative to the page 1
top view. The generated footprint follows page 1: sources 1/2/3 down the upper
left, gate 4 lower left, drains 8/7/6/5 down the right. **Pad 9 is the central
drain metal and must receive the same drain net as pads 5–8.** The custom symbol
must expose this additional CAD pad number; do not leave it unassigned.

Copper is one connected drain rectangle with four numbered tabs, plus separate
source/gate lands. The 16 independent paste apertures reproduce the eight main
drain windows, four drain-tab windows and four source/gate windows. The printed
vertical CL is the origin datum; after rotation it crosses the X=0 drain-window
column. The generator derives locations from the dimension chain and rotates
both copper and paste together.

The stencil's rounded dimensions sum to 6.587 mm versus its 6.586 mm overall
callout, a 0.001 mm rounding difference. The generator preserves chained
dimensions and documents that difference; it does not rescale the drawing.
Its geometry check confirms every paste rectangle lies within the copper union,
including across the drain-tab/main-land joins. No unresolved pin orientation or
copper-outline ambiguity remains. Actual stencil acceptance still belongs to
the assembly process review.

## Verification performed

Both generated files load through native KiCad 10 `pcbnew.FootprintLoad`.
Numbered pad sets are exactly 1–21 and 1–9. Native checks confirm the PWP
independent 2.96 mm mask rectangle, absence of automatic thermal mask/paste,
21 paste apertures for PWP and 16 for Q5B. Q5B top-view pin orientation and
paste containment checks pass. These checks verify transcription and parsing;
board DRC, thermal copper, via design and physical assembly remain separate.
