# USB connector review A0-10

28 October 2026. Independent engineering review. Recommendation: adopt JAE
DX07S016JA1R1500 / LCSC C3197885 as the new J1 candidate, subject to the explicit
fabrication/assembly checks below. This review does not edit the shared CAD.

## Electrical and lifecycle evidence

JAE's current public product data identifies the exact part as a current product
(finalSalesStatus = 現行品), 16 contacts, USB 2.0 Type-C, 5 A and 48 V rating.
Its linked JACS-30413 revision 3, dated 19 February 2026, specifies VBUS 5.0 A
collectively, GND return 5.5 A and 48 Vrms. The four VBUS contacts must all be
connected, as must the four return contacts. This supports the provisional
20-V / 5-A architecture without the voltage-rating ambiguity of the earlier
Amphenol candidate. Factory assembly acceptance remains unverified.

- [JAE product page](https://products.jae.com/gl/en/connectors/category/io/dx07-receptacle/dx07s016ja1r1500/)
- [JAE JACS-30413 revision 3](https://products.jae.com/content/dam/jae/connectors/sites/pim/product/specificationJacsArchive/jacs-30413_3_.pdf)
- [JAE reel drawing SJ121837 revision 5](https://products.jae.com/content/dam/jae/connectors/sites/pim/product/drawingSj/sj121837_5_.pdf)

The JAE page's client-side public product JSON was read through the same
`get-product-by-url` endpoint used by its published JavaScript. Downloads and
the product JSON are saved in ignored `.tools/v2-reference/usb-jae-test/`.
No account login, supplier messaging or purchasing occurred.

## LCSC quantity evidence

The current/indexed LCSC product-image page reports 4,679 pieces; the indexed
JAE brand page reports 4,694. Both exceed the intended 110-piece requirement
(100 boards plus 10%). An older listing reported only 355. These are public
listing observations, not allocated inventory; refresh before order and require
the assembler to reserve the exact JAE MPN. The bare product page obtained
today exposes MPN, 48-V attribute and datasheet link but omits a live quantity
from its extracted HTML. Record quantity as indexed evidence, not live stock.

- [Exact LCSC product](https://www.lcsc.com/product-detail/C3197885.html)
- [LCSC product-image quantity](https://www.lcsc.com/product-image/C3197885.html)
- [LCSC JAE listing](https://www.lcsc.com/brand/842-11350.html)

## Footprint and manufacturer comparison

Use the unmodified KiCad 10.0.7 footprint:

`Connector_USB:USB_C_Receptacle_JAE_DX07S016JA1R1500`

The manufacturer connector drawing is SJ121836, separate from packaging drawing
SJ121837. The latter's note 3 explicitly directs readers to SJ121836 for
connector dimensions. A manufacturer-authored SJ121836 revision 1 (2019) mirror
was downloaded and visually inspected. The current reel drawing and 2026
specification still identify this connector drawing; obtaining the latest
connector revision with the quote remains appropriate.

[Manufacturer drawing mirror](https://www.pcb-3d.com/wordpress/wp-content/uploads/JAE_DX07S016JA1_dwg_no_SJ121836_USB_C_Plug_RA_SM.pdf)

The recommended land and KiCad agree on these dimensions:

| Feature | Manufacturer land / KiCad |
| --- | --- |
| SMT contact land length | 1.00 mm |
| Four power/return land widths | 0.52 mm |
| Eight signal/SBU land widths | 0.27 mm |
| Ground-land centre separation | 6.20 mm |
| Shell-stake centre separation | 8.64 mm |
| Locator centre separation | 6.00 mm |
| Left NPTH locator | Diameter 0.60 mm |
| Right NPTH locator | Oval 0.85 x 0.60 mm |
| Rear plated shell slots | 0.60 x 1.60 mm |
| Front plated shell slots | 0.60 x 1.90 mm |

The KiCad footprint also supplies two unnumbered bottom-shell solder lands
(1 x 2 mm, separated by 2.8 mm), consistent with the drawing's note to solder
the shell bottom for mechanical strength. Those lands are physical shell
reinforcement; retain them and include them in paste/assembly review.

## Pin mapping

The existing USB2.0_16P schematic symbol already contains A8/B8 and marks them
unconnected, so no new symbol or new named net is needed. The JAE land has
twelve physical contact positions representing sixteen named pins:

| Left-to-right PCB land | JAE contact numbers | Intended controller net |
| --- | --- | --- |
| 1 | A1 / B12 | GND |
| 2 | A4 / B9 | VBUS_RAW |
| 3 | A5 | CC1 |
| 4 | B8 | Unconnected SBU2 |
| 5 | B7 | USB_DM_CONN |
| 6 | A6 | USB_DP_CONN |
| 7 | B6 | USB_DP_CONN |
| 8 | A7 | USB_DM_CONN |
| 9 | B5 | CC2 |
| 10 | A8 | Unconnected SBU1 |
| 11 | A9 / B4 | VBUS_RAW |
| 12 | A12 / B1 | GND |

All SH stakes remain GND. The paired GND/VBUS contacts share physical lands,
as represented by overlapping numbered pads in the KiCad library. Do not assign
different nets to a paired land. Keep both D+ and both D- contacts connected.

## Clearance findings and proposed native rule

The native geometry has minimum copper-to-right-NPTH-slot spacing of about
0.2660 mm; the closest ground-land spacing is 0.3000 mm. This exceeds the
existing 0.25-mm copper-to-hole target. Neither the holes nor lands are changed.

KiCad treats the oval NPTH as a routed edge and applies its default 0.50-mm
edge-clearance rule. Consequently replacing the footprint without a scoped
rule produces five `copper_edge_clearance` findings. Do not confuse a pass of
the circular-hole rule with a complete DRC pass.

PCBWay's own engineering guidance specifies at least 0.20 mm between an
unplated slot and copper. A local 0.25-mm process rule for J1's internal
locator is thus more conservative than that published spacing. A native rule
was tested only in an ignored candidate copy:

```scheme
(version 1)
(rule "J1 internal locator to own copper"
  (condition "A.memberOfFootprint('J1') && B.memberOfFootprint('J1')")
  (constraint edge_clearance (min 0.25mm)))
```

This applies only where both compared objects belong to J1; a real board
perimeter segment does not belong to J1, so the ordinary 0.50-mm board-outline
rule remains in force. It is a documented distinction between internal locator
and perimeter geometry, not an exclusion or global rule weakening. Add a
footprint identity assertion if integrating it, so swapping J1 cannot silently
reuse this special case.

[PCBWay unplated-slot spacing](https://www.pcbway.com/helpcenter/Engineering_Questions/the_spacing_requirement_from_slot_to_copper_trace.html)

On the unchanged 110-mm outline, positioning J1 at (95, 161.9) mm aligns the
manufacturer's recommended PCB-edge datum with the board's y=165-mm edge.
The closest front shell copper reaches y=164.35 mm: 0.65-mm copper-to-outline
clearance, exceeding 0.50 mm. The scoped rule does not waive outer-edge space.

The ignored copied-board experiment reports no hole-clearance or edge-clearance
violations after the scoped rule. It still reports 371 unconnected items and
150 library warnings because the copied project's DragonV2 library table was
not installed. These are not suppressed or described as a complete design pass.
The integrated design must run its normal full checks.

## Manufacturing hold to carry into quote

PCBWay's quick-turn help states minimum non-plated slot width 0.8 mm, while
this manufacturer's locator slot is 0.6 mm wide. Thus **the 0.85 x 0.60-mm
locator requires explicit process acceptance**, such as a suitably controlled
drill-slot process. Its short length is not by itself evidence of acceptance.
Do not enlarge the slot, plate it or replace it with a circular hole without
reviewing manufacturer fit tolerances. If PCBWay cannot accept it, evaluate
the stated JLCPCB alternative or a different connector.

[PCBWay quick-turn slot widths](https://www.pcbway.com/helpcenter/drill_hole_or_via_issues/Slots_standard_size___Limited_to_Quick_turn_PCB.html)

The four 0.6-mm plated shell slots, paste apertures, reinforcement lands,
connector retention and finished locator dimensions must be included in the
assembly/fabrication quote. This review supports integrating a definite CAD
candidate now, while keeping that specific manufacturing hold visible until
the chosen supplier accepts it. It does not approve an order or claim measured
connector temperature rise.
