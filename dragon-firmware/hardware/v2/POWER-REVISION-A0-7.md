# A0 revision 7: LCSC sourcing and power-stage revision

28 October 2026. Engineering revision; routing and manufacture are not released.

## Implemented

- F2 is now Littelfuse 0456025.ER, LCSC C315877, 25 A backup fuse, replacing
  the 20 A part. A new local land uses the manufacturer drawing. Its nominal
  cold loss at 15 A is 0.432 W. The manufacturer's thermal copper recommendation
  or a measured alternative is required; the proposed ordinary 1 oz stackup
  does not automatically meet that recommendation.
- L2 is SHOU HAN CYA1265-3.3UH, C19268665, replacing the unmatched Coilcraft
  part. Manufacturer table: 3.3 uH +/-20%, 6.5 milliohm maximum DCR at 25 C,
  25 A at approximately 40 C temperature rise, 45 A at approximately 30%
  inductance drop. Keep part temperature within 125 C. The local footprint is
  an engineering land derived from terminal dimensions, requiring assembly
  and stencil review. No full hot inductance or switching-loss curve is supplied.
- R29 is now standard 19.1k, UNI-ROYAL 0603WAF1912T5E / C22897. Nominal raw
  output is 4.800 V; static reference/resistor corners are 4.674–4.930 V.
  Nominal 15 A output is below 75 W; 75 W remains an upper design budget.
- C15–C20 select Murata GRM32ER71H475KA88L / C86052. C31–C37 select Murata
  GRM32ER71A476KE15L / C84494. DC-bias/ripple validation is still open.
- Common 0603 10k, 100k and 4.7k resistors, 100nF capacitors, and 0805 10uF
  and 22uF capacitors have exact LCSC selections. The 0805 supply capacitors
  now use 25 V parts. Effective capacitance remains a separate requirement.
- Native schematic properties and draft BOM now carry LCSC identifiers.

## Verification

The 32-case ideal averaged loop screen includes a low inductance endpoint of
1.848 uH: nominal 3.3 uH, minus20% initial tolerance, then an assumed additional
30% DC-bias reduction. This is sensitivity analysis, not a measured operating
inductance or a guaranteed manufacturer limit. Minimum screened phase margin
is approximately 63.2 degrees; crossover spans approximately 6.2–22.6 kHz.
The full switching model still has no completed transient result.

The current-limit analytical screen now spans approximately 16.7–25.8 A average.
This is separate from the output eFuse's limit. The high corner requires fault
energy, switch/shunt/inductor heating and fuse coordination review.

Native ERC, exported net mapping and PCB pad mapping are rerun by
`tools/pre_route_check.py`. Remaining board violations are reported without
suppression. The complete board is still unrouted.

## Remaining work before routing release

Complete every row in `BOM-LCSC-REVIEW.csv`; unresolved L1, connectors, protection
diodes, precision resistors and other passives must receive suitable stocked
parts. A stock listing is not factory assembly acceptance or allocated stock.
Refresh quantities and confirm factory through-hole assembly, including the
GL5528 lead forming and power connectors.

USB J1 follows the GCT recommended drawing, including its 0.65 mm locating
holes. Its approximately 0.194 mm pad-to-hole clearance is below the current
0.25 mm rule and the proposed fabricator's 0.20 mm minimum. Neither holes nor
clearance rules have been weakened. Resolve by a reviewed land/connector change
or explicit fabrication capability evidence before release.

Resolve supervisor clamp/response, power sequencing and ADC/buffer behaviour
with rails absent. Confirm panel/module electrical and mechanical details.
Finish the input/output capacitor effective-capacitance and thermal review.
Physical thermal/fault/stability validation follows a routed pilot.

## Evidence

- [Littelfuse 456 manufacturer data](https://www.littelfuse.com/assetdocs/littelfuse_fuse_456_datasheet.pdf?assetguid=d86b18f9-14fa-4764-87ff-8aec12e9a89d)
- [F2 at LCSC](https://www.lcsc.com/product-detail/C315877.html)
- [L2 at LCSC](https://www.lcsc.com/product-detail/C19268665.html)
- [L2 manufacturer specification supplied by LCSC](https://datasheet.lcsc.com/datasheet/pdf/d32d85374a83e6fdec7d9cbdf285129d.pdf)
- [GCT USB4105 manufacturer drawing](https://gct.co/files/drawings/usb4105.pdf)
