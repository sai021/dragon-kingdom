# Dragon Kingdom V2 - integrated controller

## Design brief revised 29 October 2026

- 100-board intended production batch; develop and validate a small pilot first.
- New printed enclosure behind a 115 x 115 mm, 256-pixel WS2812B matrix.
- Also support a compatible 8 x 8 WS2812B matrix with a lower current profile.
- ESP32-S3-WROOM-1-N16R8 soldered to the main PCB.
- One USB-C receptacle for USB 2.0 programming and USB-PD input power.
- Absolute final board maximum: 60 mm wide along the USB edge by 50 mm high;
  USB may be off-centre. Revisit the specification if it cannot fit; do not enlarge.
- Ambient light with a brighter morning mode. Total USB-C input budget: 45 W.
- Target adapter contract: 15 V / 3 A, subject to the chosen adapter's actual PDOs.
- Initial LED allocation: about 7 A at nominal 5 V (about 35 W; 33.6 W at
  the current 4.8 V setpoint), reserving input power for losses and peripherals.
  Exact limit requires the revised converter efficiency and thermal budget.
- The former 100 W input / 15 A LED design is superseded. Current A0-12 CAD
  uses a compact integrated 8 A converter and a 60 x 50 mm outline.
- Separate controller supply operates at ordinary 5 V USB input, matrix disabled.
- Ambient light sensor on the PCB. Plug-in TTP223 touch board at the side wall.
- Cable connectors for INMP441 microphone and PN532 reader.
- Factory-assembled PCB and supplier-assembled harnesses; minimise home soldering.
- All fitted purchased components must be easily available from LCSC. Record exact
  C-numbers and verify stock for 100 boards plus assembly allowance; prefer common
  active parts and avoid special-order/NRND selections. Assembly availability is
  checked separately from LCSC retail stock.

## Revision A0 status

**Resumed for the compact 45 W redesign, 29 October 2026.** Machine-readable
limits are in [requirements.json](requirements.json). The
[A0-10 paused checkpoint](PAUSED-CHECKPOINT-A0-10.md) is historical.
The compact circuit and component placement are now generated in `kicad/`.
Native connectivity, outline and placement checks are in `checks/`; routing
and pilot qualification are unfinished. See [the current compact checkpoint](COMPACT-CHECKPOINT-A0-12.md).

**7 November CAD routing & logic-buck completion:** the 3.3 V logic-buck
(`U2` AP63203) 15-part layout refinement, full-board signal/power routing, and
ground island stitching are complete and promoted to `kicad/Dragon-V2.kicad_pcb`
(protected by `checks/routed-candidate-promoted.json`). Native KiCad checks in
`checks/pre-route-results.json` report **0 ERC violations, 0 DRC violations
(0 errors, 0 warnings), and 0 unconnected items** (`cad_connectivity_gate_passed: true`).
See [pilot manufacturing notes](MANUFACTURING-NOTES-A0-12.md), including the
explicit filled/capped PGND via-in-pad requirement. No order is released.

The main changes are TPS56838 integrated conversion, compact input/output
eFuses, isolated ADC telemetry replacing INA226/shunt, and smaller locking
peripheral and matrix-power connectors. Seven amps is an initial engineering
target, subject to actual input power, matrix behavior and temperature.

## Historical A0-3 through A0-11 review context

The counts and circuits below are history, not the current compact design.

[A0-9 external-suggestion review](EXTERNAL-REVIEW-A0-9.md) independently checks
all seven supplied recommendations. D3's real pin-2/pin-3 swap is corrected.
R5/R6 retain 22 ohms per current Espressif S3 guidance. OVP leakage/latch,
PMOS gate bias and manufacturing-marking issues remain explicit holds.

User direction: defer enclosure design until the PCBs and other parts arrive.
Concentrate on the controller PCB. Missing enclosure dimensions are not a gate
for circuit review or provisional PCB placement. Keep accessible connectors,
mounting provisions, the edge LDR and antenna clearance; design the enclosure
around the received hardware later. The controller outline remains a proposal,
not a measured fit to the matrix holes. Matrix electrical ratings, connector
pinouts and fabrication/assembly constraints still require verification.

Module follow-up: [harness mapping](MODULE-HARNESSES.md) reviews the supplied
Elechouse PN532 V3 drawings and INMP441 manufacturer data. PN532 reset control
goes to auxiliary RSTPD_N, never main-header RSTO. [Assembly planning](ASSEMBLY-PLAN.md)
records PCBWay as preferred and JLCPCB as the alternative; stackup is unconfirmed.

Latest checkpoint: [A0-8 sourcing and rail review](REVIEW-REVISION-A0-8.md).
Twenty-one additional resistor positions have exact MPN/C-number selections;
the remaining BOM, assembly and lifecycle checks are still open. The new rail
screen records powered-off ADC, LED-buffer voltage margin and input TVS/MOSFET
coordination findings. Circuit topology and unrouted placement are unchanged.

Engineering development, NOT released for manufacture. Read `DESIGN-REVIEW.md`
and the generated native KiCad ERC/DRC reports before using any CAD exports.
The A0 checkpoint contains 151 component instances, 86 named nets, nine schematic
pages, a draft BOM and an unrouted four-layer board. Native ERC: zero violations.
Export comparison: 454 intended pin/net connections match. Native PCB DRC:
4 USB hole-clearance violations plus 371 missing connections. No routing or
physical validation is claimed. Native SVG previews are in `preview/`.
Electrical-rule success does not validate converter stability, thermals, USB
compliance, RF range, component availability or the supplied modules.
The current design includes a 20 A-class current-limiting eFuse, a 5.20 V
precision overvoltage supervisor and candidate one-time fuses. The buck
setpoint is about 4.80 V. A 15 A / 75 W continuous rating still requires
thermal, fault, connector and panel validation. See
`PROTECTION-REVISION-A0-5.md` and `checks/protection-screen.json`.

The existing lamp, its power restrictions, firmware and supplied CAD are unchanged.
This folder is a new hardware target. Existing S3/C3 firmware MUST NOT be flashed
as-is onto V2: GPIO assignments, flash configuration and power-enable policy differ.

## Files and reproducibility

Native project lives in `kicad/`. `tools/build_design.py` generates the initial
schematics and placement from explicit component/net definitions. Run with the
KiCad Python environment and `sexpdata` installed; specify `--kicad-root` if needed.
The project includes local symbol/footprint libraries so it does not depend on
absolute library paths on this computer. Preserve KiCad library licensing notices.

Generated construction files are a starting design. Do not rerun the generator over
manual routing or schematic edits without preserving those changes first.

## Source evidence

- Matrix seller: https://www.aliexpress.com/item/1005012748500750.html
- PN532 seller: https://www.aliexpress.com/item/1005008129054574.html
- INMP441 seller: https://www.aliexpress.com/item/1005009800788573.html
- User images show 115 x 115 mm, 16 x 16 matrix, 3 mm holes and DIN/DOUT pads.
  Hole centres, panel thickness, current and exact WS2812B revision remain unmeasured.
- User confirmed WS2812B and N16R8. Seller pages could not be read in this session.
- TTP223 photograph shows GND, I/O, VCC and A/B mode pads; dimensions/pitch are
  not established by that photograph. Socket proposal needs sample verification.
- INMP441 photograph shows SCK, WS, L/R, SD, VDD, GND. Cable assembly must map
  labels, not assume a straight-through pin sequence.

Manufacturer design references and calculations are recorded in DESIGN-REVIEW.md.

The consolidated circuit verification and pilot acceptance record is in
`CIRCUIT-VERIFICATION.md`. The latest checks include DC operating envelopes;
F2 is now a 25 A Littelfuse456; thermal operation at 15 A remains unapproved. C38 now has an explicit KEMET MPN.

`BOM-LCSC-REVIEW.csv` records exact matches, source URLs and outstanding selections.
It is a sourcing worklist, not a purchasing release. Run `tools/sourcing_report.py`
after updating `lcsc-sourcing.json`. The digital LTR-303ALS-01 has been replaced by the user-selected GL5528 LDR
(Senba C125627) at the board edge. Factory fitting and lead forming are intended;
verify the exact body, lead pitch and enclosure window. The remaining Coilcraft L1 and
unmatched parts must be resolved before committing placement/routing to them.

Ambient input: 3V3 -> GL5528 -> LIGHT_ADC -> 10k -> GND, with 100nF
from LIGHT_ADC to GND. LIGHT_ADC uses module pad 12 / GPIO8 / ADC1_CH7.
MIC_SD moves to module pad 32 / GPIO39. More light increases ADC voltage;
V2 firmware must use the new pin map and calibrate in the assembled enclosure.
The proposed 3mm-pitch footprint is for Senba C125627; other 5528 suppliers
can use different body dimensions or lead pitches.

Current power-stage selections and unresolved routing-release work are recorded
in `POWER-REVISION-A0-7.md`, which supersedes revision5 component values.

## Compact A0-12 CAD routing & logic-buck integration complete — 7 November 2026

The 60 × 50 mm A0-12 compact design, including the 15-part 3.3 V logic-buck (`U2` AP63203) layout refinement, full-board signal/power routing, and ground island stitching, is complete and promoted to `kicad/Dragon-V2.kicad_pcb` (protected by `checks/routed-candidate-promoted.json`). Native KiCad checks in `checks/pre-route-results.json` report **0 ERC violations, 0 DRC violations (0 errors, 0 warnings), and 0 unconnected items** (`cad_connectivity_gate_passed: true`). Pre-pilot manufacturing process confirmations (`U4` filled/capped PGND vias, `U9` PowerWCSP 75 µm stencil, `J1` USB slot process, `U2` assembly stock allocation) and physical pilot qualification tests remain open before ordering; see [COMPACT-CHECKPOINT-A0-12.md](COMPACT-CHECKPOINT-A0-12.md) and [PAUSED-CHECKPOINT-A0-12.md](PAUSED-CHECKPOINT-A0-12.md).

The PCBWay pilot quotation uploads were exported on 7 November 2026 to the
ignored local directory `output/local/pcbway/Dragon-V2-A0-12-pilot-quote/` at
the repository root. Its `UPLOAD-INSTRUCTIONS.txt` maps the Gerber ZIP, BOM CSV,
placement CSV and support ZIP to PCBWay's upload fields. The BOM has 54 lines
and 116 fitted parts per board, comprising 113 SMT and three THT parts.
`tools/export_pcbway.py --output <new-directory>` reproduces the core exports
using KiCad's Python and verifies the promoted source hash and native checks.
The support files retain the 163 schematic comparison warnings, configured DRC
exclusions, process requirements and procurement holds. The exports are for
quotation and factory engineering review. Final CAM/process acceptance,
procurement and physical pilot qualification remain open.

During export review, the J5 board silkscreen label was moved from beside LDR1
to beside the actual J5 connector. This changes one text coordinate pair.
`tools/compact_layout.py` and the promotion hash record the correction.
