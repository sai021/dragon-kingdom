# A0 revision 8: sourcing and rail review

28 October 2026. Development checkpoint, not a routing or manufacturing release.
Circuit topology, footprints and placement are unchanged from A0-7.

## Implemented and checked

Exact 0603, 1%, 100 mW resistor selections now cover 21 additional references:
R2, R3, R5, R6, R7, R8, R21, R24, R25, R26, R27, R28, R30, R31, R34,
R35, R38, R46, R48, R51 and R53. Values are unchanged. R24's identified
part has zero stock in the inspected indexed domestic listing; it remains a
sourcing hold, not an approved purchase. R22's 866-ohm and R20's 2.2-ohm
UNI-ROYAL candidates also reported no stock and were not selected.

Q1/Q2 now match AOS AO4407A / C16072; D1 matches ST ESDA25P35-1U1M /
C1974707; D3 matches TI TPD2EUSB30DRTR / C97502. Same-marked parts from other
manufacturers are not accepted as these selections. Their stock and assembly
availability remain unverified.

`lcsc-sourcing.json` holds reference-specific selections with expected value and
footprint guards. The generator refuses to apply these selections if a later
circuit edit changes either. Native schematic properties and both BOMs carry
the selected MPN/C-number. The sourcing CSV now distinguishes numeric reported
stock, required quantity, lifecycle, assembly status and evidence URLs/dates.
Indexed quantities are not current allocated inventory. Unknown quantities
stay unknown; historical prose-only stock notes are not converted into numbers.

Current sourcing rows: 82 stock-reported, 18 listing-found, 27 unselected,
11 not-yet-matched, one stock-conflict, one out-of-stock, one not-fitted and
10 PCB features. Twelve rows have numeric stock evidence, including the
zero-stock row. Lifecycle and factory acceptance are still incomplete.

Native KiCad ERC: zero violations. Export comparison: 454 intended connections.
Physical mapping: 151 design footprints / 491 pads. DRC: four USB locating-hole
clearance violations and 371 unconnected items. All analytical scripts execute;
that is not approval of the findings they report. The new `rail_review.py`
records its unresolved findings in `checks/rail-review.json` and is included in
`pre_route_check.py`. Clean CAD connectivity is now explicitly separate from
the routing gate; it cannot override the open circuit and sourcing reviews.

## Rail findings

1. **VBUS ADC powered-off tolerance remains unestablished.** R16/R17 connect
   raw USB VBUS to the MCU independently of 3V3. The divider can present
   approximately 0.424–1.944 V during startup or supply loss. The ordinary
   below-3.3-V check does not establish allowable injection with MCU power
   absent. A hypothetical 0.3-V clamp would receive up to about 179 microamps
   at 21 V; this calculation is not a permitted ESP32 injection rating.
   Resolve with isolation or manufacturer-supported powered-off limits and
   sequence measurements. LIGHT_ADC and NTC_ADC are supplied from 3V3 and
   do not have the same independent-source path.
2. **U7 input and output cases must be distinguished.** TI specifies input
   leakage of at most 1 microamp over VCC=0–5.5 V with input at 5.5 V or GND
   (SN74AHCT1G125 Rev P, section 5.5). This supports powered-off *input*
   tolerance; it does not establish powered-off output isolation or valid
   logic during a partial rail. Its recommended operating supply starts at
   4.5 V. At the raw low static corner, 15 A, maximum hot eFuse resistance,
   +1% shunt and nominal cold fuse, U7 sees about 4.562 V before copper loss.
   Only about 4.14 milliohms of additional series resistance would use that
   62 mV margin. Hot fuse resistance, ripple and load transients remain open.
3. **Input TVS and MOSFET ratings are not coordinated.** ST specifies D1
   maximum clamp voltages of 31 V at 10 A and 41 V at 35 A, both 8/20-us
   pulses. AOS rates AO4407A at 30 V drain-to-source. Actual differential
   stress depends on switch state and parasitics, so these figures do not
   prove a particular fault will destroy the switch, but they do not establish
   protection either. Define the surge target, evaluate all downstream
   absolute limits, and select a coordinated clamp/switch arrangement. A USB
   source's normal 5-A contract is not a bound on transient surge current.

## USB connector investigation

The GCT B4 drawing and the existing library use 0.65-mm locating holes. The
reported 0.1944-mm clearance is real. No hole, pad or rule has been changed.

Amphenol 12401610E4#2A / C5119948 is a potential alternative with a KiCad
24-contact footprint. The manufacturer product page identifies it as active
and 5 A. It also lists a 1.0-mm PCB and 100-V voltage rating, while the linked
SUSB013 Rev C family specification gives 20 V maximum and its title uses a
different ordering-code pattern. Resolve applicability and the 21-V input
corner, shell-stake assembly on the proposed 1.6-mm board, manufacturer land
dimensions and current LCSC quantity before adopting it. An old 1,670-piece
indexed listing is insufficient stock confirmation. USB4110-GF-A / C5143397
also appeared, but an old listing reports no stock. Neither is substituted
merely to clear DRC.

## Evidence and next decisions

- [TI buffer data, Rev P](https://www.ti.com/lit/ds/symlink/sn74ahct1g125.pdf)
- [Espressif S3 electrical characteristics](https://www.espressif.com/sites/default/files/documentation/esp32-s3_datasheet_en.pdf)
- [ST input TVS data](https://www.st.com/resource/en/datasheet/esda25p35-1u1m.pdf)
- [AOS input switch data](https://www.aosmd.com/sites/default/files/res/datasheets/AO4407A.pdf)
- [GCT USB4105 drawing](https://gct.co/files/drawings/usb4105.pdf)
- [Amphenol candidate and lifecycle](https://www.amphenol-cs.com/product/12401610e42a.html)
- [Amphenol candidate drawing](https://cdn.amphenol-cs.com/media/wysiwyg/files/drawing/c12401610_c.pdf)
- [Amphenol linked family specification](https://cdn.amphenol-cs.com/media/wysiwyg/files/documentation/ps-susb013.pdf)
- Exact LCSC evidence links and quantities are in `lcsc-sourcing.json` and
  `BOM-LCSC-REVIEW.csv`.

Remaining pre-routing work includes these rail findings, USB geometry/process,
remaining BOM and harness selection, capacitor effective values, protection
response, input-switch SOA/inrush and the exact modules/mechanical dimensions.
The assembly service and exact matrix/module models or drawings have been
requested; missing dimensions are not inferred. Measurements, factory quote,
routing, manufacturing files and physical pilot remain outstanding.

No hardware was ordered, fabricated, powered or flashed. No Gerbers released.
A pre-regeneration CAD snapshot is ignored under
`.tools/v2-reference/a0-7-before-sourcing-review/`.
