# L2 cost review — 7 November 2026

The later A0-12-ECO1 manufacturing revision retains this Coilank selection and
land pattern. Its source/exports supersede L2R1. The hashes and local routing
changes below describe the earlier L2R1 promotion; see the economy review for
the current source and ordinary external U4 via construction.

The current Coilcraft XAL7070-332MEC is electrically suitable for the 7 A target.
Its current JLC sourcing price is approximately US$10.7254 at quantities 1–9.
It is the largest individual component cost in the pilot BOM.

Coilank APS0770M3R3F / C49261228 is the closest lower-cost candidate examined.
The fresh public JLC snapshot reported US$1.0893 at quantities 1–9 and 735
available pieces before allocation. For two inductors the indicative saving
is US$19.2722, excluding purchase allowances, fees, shipping and taxes.

The Coilank manufacturer APS-F datasheet lists 3.3 µH ±20%, 9.42 mΩ maximum
25°C DCR, 15.1 A typical heat-rating current at approximately 40°C rise, and
19.4 A typical saturation current defined at approximately 40% inductance loss.
Coilcraft defines its listed saturation current at 30% inductance loss.
The numerical saturation ratings therefore use different criteria.
The existing screen calculates approximately 8.23 A normal peak current at
15 V input, 500 kHz, 7 A output and minus-20% initial inductance. Nominal RMS
current is approximately 7.04 A. Equal stated DCR gives approximately equal
25°C winding-loss estimates, about 0.47 W before AC and temperature effects.
These screens do not establish hot bias inductance, core loss, fault behavior
or assembled-board temperature for the replacement.

The manufacturer-recommended Coilank land has 2.50 × 7.20 mm pads, 2.80 mm
between pads and 7.80 mm overall length across the pair. Pad centres are
5.30 mm apart. The current Coilcraft land uses 1.93 × 6.50 mm pads with centres
4.82 mm apart. Coilank maximum body dimensions are 8.05 × 7.85 × 7.0 mm.
Physical body dimensions alone do not establish solder-land compatibility.

A local trial on a copy of the routed PCB confirms that simply applying the
Coilank land at L2's current position intersects AGND and GND copper/vias.
Local placement, copper and paste review is required before releasing revised
Gerbers. The trial files in `.tools/routing/l2-cost-review/` are rejected
geometry experiments. Their DRC reports include stale-zone and library/context
warnings as well as real new pad conflicts. They are not manufacturing exports.

Sunlord MWSA0804S-3R3MT / C17700166 is cheaper again, approximately US$0.2781.
Its different 2.75 × 5.50 mm lands at 6.75 mm centres cause larger local
conflicts. Its 15 mΩ DCR gives about 0.74 W estimated 25°C winding loss.
The Sunlord document shows 11.0/12.5 A saturation and 10.0/12.0 A heat-rating
figures under its stated conditions. It requires its own electrical and layout
review and is not the preferred candidate for a minimal revision.

The user authorized the Coilank replacement. The A0-12-L2R1 candidate was
promoted after fresh native DRC returned zero violations and zero unconnected
items. The final native source hash is
`9d6b8c5c9584449debff5e520f880f5e9da56d203a37e787b127cf704f8d4e73`.
All non-L2 footprint definitions, placements and schematic associations are
preserved. Of 2,935 original route objects, 2,914 are unchanged. The 21 local
edits preserve net, layer, width, drill, fill/cap flags and locked status:
NT1 AGND/GND fanout, eight 0.60/0.30 mm RAW vias moved from y82.20 to y82.55,
their attached copper, and three adjacent 0.50 mm In2 3V3 segments moved clear
at y83.35. One ordinary GND stitch was added. The new RAW drills are outside
L2 and C31/C32 paste lands. Existing U4 filled/capped vias are unchanged.
Exact object changes are recorded in `checks/L2R1-promotion.json`.

The reviewed manufacturer footprint, design intent, schematic, source generator,
BOM and dated identity record now select APS0770M3R3F / C49261228. The original
Coilcraft library and historical sourcing records remain for provenance.
Earlier uploaded Gerbers/BOM/CPL are superseded together by the L2R1 package.
The rejected exploratory trial files are retained only in ignored local output.
Physical pilot qualification and factory assembly acceptance remain required.

## Evidence

- [Current Coilcraft specifications](https://www.coilcraft.com/en-us/products/power/shielded-inductors/molded-inductor/xal/xal7070/xal7070-332/)
- [Coilank catalogue identity](https://www.lcsc.com/product-detail/C49261228.html)
- [JLC Coilank price and inventory API](https://jlcpcb.com/api/overseas-pcb-order/v1/smtComponentShopCart/getComponentDetail?componentCode=C49261228)
- [JLC Sunlord catalogue](https://jlcpcb.com/partdetail/Sunlord-MWSA0804S3R3MT/C17700166)
- [TI TPS5683x selection requirements](https://www.ti.com/lit/ds/symlink/tps56837.pdf)

The actual Coilank and Sunlord manufacturer PDFs, inspected page PNGs and a
sanitized supplier snapshot are preserved in ignored
`output/local/jlcpcb/l2-review/`. The earlier uploaded PCB hash was
`6e8d5858c986ef5d7919c2c15a497bb44a7aa46ca6f24efa4299936352621a19`.
