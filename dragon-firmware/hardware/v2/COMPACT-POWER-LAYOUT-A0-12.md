# Compact power placement review A0-12

30 October 2026. Independent review of the 60 × 50 mm, 45 W USB-input / 7 A LED draft. This is a placement and resistance calculation review, not routed-board, temperature, EMC or physical validation. No shared CAD was edited for this review.

## Decision

Fix the input high-frequency capacitor, bootstrap capacitor and feedback island before routing. The current generic small-part packing is electrically unsuitable for these components even though the footprints fit. Retain L2 at 270 degrees: its upper lead is SW and lower lead is RAW. Reserve two output capacitors immediately below the lower lead and let other automatically placed components yield to the power island.

Evidence: the generated PCB dated 30 October 2026 19:23 and intended `tools/compact_layout.py` coordinates agree. An isolated native KiCad reconstruction is cached in `.tools/v2-reference/compact-buck/placement-review/intended.kicad_pcb`; `intended-positions.json` records pad centres. The candidate placement envelope check and coordinates are cached in `check_proposed.py` and `proposed-critical.json` in that ignored directory. They can be rerun with `.tools/KiCad/10.0/bin/python.exe`.

TI's [TPS5683x datasheet, revision B](https://www.ti.com/lit/ds/symlink/tps56837.pdf), sections 7.4.1/7.4.2, is the placement authority: compact capacitor returns and switch connection, separate output sensing, a small feedback node, one analogue/power ground join and thermal copper/vias. The manufacturer example is a 76 × 76 mm board with 2/1/1/2 oz copper; its thermal result cannot be transferred to this 60 × 50 mm board.

## Findings in the reviewed draft

U4 is at (78,70). Its VIN8 comb is on the right/top, PGND9 is the adjacent centre rail, SW6 is on the bottom and BOOT7 is bottom-right. Pins 1–4 on the left are EN, FB, AGND and PG; MODE10 is top-left and SS5 bottom-left. The unusual pin-8 custom land must remain intact.

| Part | Reviewed centre / angle | Concrete issue |
|---|---|---|
| C21 | (73,70), 0° | HF input bypass on the wrong side; several millimetres of return path to VIN8/PGND9. |
| C18 | (73,68.25), 0° | BOOT/SW connections run roughly 7–8 mm to the wrong side of U4. |
| R23 | (72.5,75.25), 0° | Feedback pin-to-divider path is approximately 7 mm and approaches the switch/inductor region. |
| C20 | (81.5,65), 0° | Feedforward element above/right of U4, separated from the feedback divider. |
| NT1 | (70.5,68.75), 0° | Ground star about 6 mm from U4, without a defined quiet island. |
| L2 | (78.4,78), 270° | Correct polarity; shortest practical switch connection still requires deliberate routing. |
| C31–36 | scattered around (73.5–88.4,78–87.3) | First RAW reservoir/return is not defined as a local pair; lower capacitors are remote. |

The old C15 angle 270° places its two input-current terminals vertically to the right of the IC. A horizontal first bulk capacitor permits the left VIN pad to face VIN8 and the right GND pad to return through adjacent vias/ground copper. This does not replace C21 across the top rails.

## Concrete candidate for the routing owner

All positions below use existing board coordinates, on F.Cu. Angles are KiCad degrees. This proposal moves U4 down 0.5 mm to create a dedicated bypass row below U3. The checked native envelope for U3 ends at y=66.65; the nearest proposed row starts at y=66.845, giving only 0.195 mm envelope separation. Keep that narrow row reserved.

| Part | X mm | Y mm | Angle | Purpose |
|---|---:|---:|---:|---|
| U4 | 78.00 | 70.50 | 0° | Core IC, no land rotation |
| L2 | 78.40 | 78.25 | 270° | SW top / RAW bottom |
| C21 | 78.35 | 67.60 | 180° | VIN right, GND left, directly above VIN8/PGND9 |
| C15 | 82.70 | 70.50 | 0° | First 10 µF input, VIN left / GND right |
| C16 | 82.70 | 67.10 | 0° | Second input capacitor, outside U3 right edge |
| C17 | 87.90 | 69.00 | 0° | Third input capacitor; local input pour |
| C18 | 78.10 | 73.30 | 180° | BOOT right / SW left, between IC and coil |
| R21 | 74.20 | 67.60 | 180° | MODE right, AGND left |
| C20 | 74.20 | 69.25 | 0° | Sense left / FB right |
| R26 | 74.20 | 70.95 | 0° | Divider intermediate left / FB right |
| R23 | 74.20 | 72.60 | 180° | FB right / AGND left |
| R22 | 70.80 | 69.25 | 0° | Sense left / intermediate right |
| NT1 | 75.75 | 73.70 | 0° | AGND left / GND right at quiet-island boundary |
| C19 | 72.00 | 74.50 | 180° | SS right / AGND left, away from SW |
| C31 | 78.40 | 84.20 | 0° | First RAW output cap below coil |
| C32 | 83.50 | 84.20 | 0° | Second RAW output cap below/right of coil |

U4/L2/C15–21/R21–23/R26/NT1 proposed footprint envelopes were checked with native KiCad and do not overlap one another or U3. The check includes silkscreen/body envelopes via `GetBoundingBox(False,False)`, rather than just component centres. C31/C32 have 0.20 mm or more envelope clearance below the inductor and do not overlap one another. This is an island proposal, not an assertion that unchanged automatic placements elsewhere remain legal: C35 currently overlaps the proposed C31 position and must move; R20, R24, R30 and other auto-packed parts must be repacked around the reserved island. Retain test-point access separately. Full regenerated courtyard, silk and copper DRC remains required.

C18's proposed BOOT pad centre is (78.875,73.3), directly below BOOT7 (78.87,71.9); its SW pad is (77.325,73.3). Route BOOT directly from pin 7. Connect the capacitor SW terminal to pin 6 locally; do not take its return from the far inductor lead. The SW copper must pass around this component with a short broad shape; validate this channel before freezing placement. The remaining U4-SW-to-L2 pad-edge span is approximately 2.7 mm. If that channel cannot be routed without a long narrow neck, shift the bootstrap capacitor and coil together rather than returning C18 to the automatic packer.

C21's VIN/GND centres become (79.125,67.6)/(77.575,67.6), facing the top ends of the corresponding U4 rails at y=68.8. Join with short top copper. Put multiple GND vias close to its return and C15–17 returns. PGND9 needs at least two thermal vias per TI; use adjacent copper unless the assembly process explicitly supports filled/capped via-in-pad. Do not drill unfilled vias through the custom solder lands by assumption.

Route the FB net only inside the quiet left island: pin2 to R26/R23/C20 right terminals; use an AGND reference below it. The R22-to-R26 intermediate node is not the sensitive FB node but should remain local. Bring FB_SENSE from the first RAW output-cap positive terminal through R30 on a separate Kelvin trace, away from SW, coil and the 7 A path. C20 is across the complete upper divider (FB_SENSE to FB), not only R22. Do not sense after the eFuse or use the eFuse drop as part of regulation. Place R30 on that Kelvin path, not in the power pour. Join the island's AGND to GND only at NT1; inspect zones to ensure no accidental second join. C19 can tolerate a longer low-frequency SS route on the quiet side; keep it away from SW.

Keep inner layer 1 substantially continuous GND outside the deliberate small AGND island and antenna keepout. Allocate ground heat-spreading area on the other inner layer where feasible, as TI's example does. Do not turn an entire inner layer into a broad SW plane. Avoid switching copper under FB/SS/AGND; the local return topology must not force load current through analogue ground. A layer transition is acceptable for the Kelvin sense, not a reason to enlarge SW.

## 7 A copper and via budget

These are calculated DC resistances, not IPC ampacity, temperature-rise qualification or a fabrication stackup commitment. Assumptions: copper resistivity 1.724e-8 ohm·m at 25°C; 35 µm finished outer copper; 20 mm one-way route. At 85°C multiply resistance by 1.236 (0.00393/K temperature coefficient).

| Outer width | R at 25°C | Drop at 7 A | I²R at 7 A | Drop at 85°C |
|---|---:|---:|---:|---:|
| 2 mm | 4.926 mΩ | 34.5 mV | 0.241 W | 42.6 mV |
| 3 mm | 3.284 mΩ | 23.0 mV | 0.161 W | 28.4 mV |
| 5 mm | 1.970 mΩ | 13.8 mV | 0.0965 W | 17.0 mV |

A similar return doubles loop loss/drop; a broad ground plane normally has a different resistance and must be extracted independently. Two identical 3 mm, 35 µm paths in parallel ideally halve route resistance, before vias and current imbalance. A 17 µm inner layer has approximately 2.06 times the same-width resistance. Therefore reserve roughly 3–5 mm equivalent outer-copper width for sustained RAW and protected-output paths, use both outer layers where necessary, and widen immediately after component pads. Keep unavoidable IC/pad necks short. Avoid thermal-relief spokes in the 7 A path unless their summed section and temperature are checked.

For a 1.6 mm long, 0.30 mm finished-hole via with 25 µm copper barrel, R=rho*l/(pi*d*t)=1.17 mΩ. At 20 µm plating it is 1.46 mΩ. Six such vias in parallel at the thinner assumption give 0.244 mΩ, 1.71 mV and 12.0 mW total at 7 A; eight at 25 µm give 0.146 mΩ, 1.03 mV and 7.2 mW. Reserve six to eight 0.30 mm finished-hole / approximately 0.60 mm pad vias at each full-7 A layer transfer, spread along the pour edge. This corresponds to about 0.9–1.2 A average per via under ideal sharing. Barrel DC loss alone does not establish allowed via current or temperature; require the chosen fabricator's minimum plating and measure pilot temperatures/current crowding. Input's average 15 V current is smaller, but input-cap ripple return is not a low-current logic route.

At 15 V / 4.7874 V / 7 A with 3.3 µH and 500 kHz, nominal inductor ripple is 1.98 A peak-to-peak and peak SW/inductor current is 7.99 A. At 15.75 V with 2.64 µH it is about 2.53 A peak-to-peak / 8.26 A peak, before switching-frequency tolerance. Nominal input-cap ripple is approximately 3.3 A RMS total; do not assume all three capacitors share equally. Switching loops require inductance control in addition to adequate copper section. Output MLCC return and GND plane join need short broad paths to PGND9.

## Remaining physical gates

Actual panel capacitance still gates D-CAP3 compatibility. Test the selected panel plus harness at 0–7 A transitions, startup/shutdown and brightness PWM; inspect RAW/protected voltages and SW ringing with appropriate short probe grounds. Measure input power and component/connector/trace temperatures at minimum negotiated input, full load and realistic enclosure ambient. The existing 45 W screen is analytical; none of these measurements has been made. Routing, all CAD checks and manufacturing review remain required before order release.

## ECO1 external PGND revision —7 November 2026

The user authorized removal of premium filled/capped construction. The current
ECO1 source uses the two external0.30/0.60 mm vias at(77.65,68.4)/(78.25,68.5),
with 0.40 mm top copper branches from PGND9 at(77.79,68.8). The C21 return is retained.
Native full-severity DRC and connectivity pass after local low-current rerouting.
The earlier three in-pad vias are removed. See ECONOMY-MANUFACTURING-REVIEW.md
for invariants, paste checks and the still-unmeasured thermal/loop behavior.

## Historical PGND rail decision before ECO1

The routing owner selected three **filled and copper-capped via-in-pad** vias in U4 PGND9, with manufacturing process and pilot quotation acceptance required before ordering. This supersedes the earlier default preference for avoiding via-in-pad at this particular rail. It does not authorize unfilled open holes in the solder land.

Primary evidence: [TI TPS56837EVM guide SLVUCE1A](https://www.ti.com/lit/ug/slvuce1a/slvuce1a.pdf), page 8 Figure 5-4, visibly places three small via centres within the PGND strip. The datasheet's Figure 7-18 independently shows the same three-via topology. The guide shows extensive external stitching near capacitor ground terminals as well. Confidence is high in the count and location topology; neither illustration establishes the exact EVM drill, plating, filling, capping or stencil manufacturing process. No publicly linked production Gerber/fabrication package was found on the TI EVM page during this review. Do not present a filled/capped EVM process as a TI statement.

The downloaded primary guide is cached at `.tools/v2-reference/compact-buck/tps56837evm.pdf`; page 8 rendering is `evm-p8.png`, and its PGND-strip detail is `evm-pgnd-close.png`. The full figure rather than the enlargement establishes the component orientation and the identity of the three circles. These are visual CAD evidence, not evidence from a manufactured sample.

For the adopted U4 centre (78,70.5), the proposed three plated through vias are:

| Net | Centre X mm | Centre Y mm | Finished drill mm | Copper diameter mm |
|---|---:|---:|---:|---:|
| GND / PGND9 | 77.79 | 69.15 | 0.20 | 0.45 |
| GND / PGND9 | 77.79 | 69.85 | 0.20 | 0.45 |
| GND / PGND9 | 77.79 | 70.55 | 0.20 | 0.45 |

Independent nominal geometry: annular ring is 0.125 mm. Consecutive holes have 0.50 mm hole-edge separation and copper rings have 0.25 mm separation (same GND net). The 0.45 mm rings extend 0.025 mm beyond either side of the 0.40 mm PGND land and should merge with its copper. The closest SW6 copper edge is x=78.245; via-ring right edge is x=78.015, leaving **0.230 mm** electrical clearance. This passes the currently specified 0.20 mm electrical clearance, with only 0.030 mm nominal excess. SW copper to via-hole edge is 0.355 mm. MODE10 right edge is x=77.195, versus via left edge77.565, leaving 0.370 mm. Do not lower board rules to force this topology; run native DRC after adding the vias and final pours. Fabrication tolerances and filled-via capability must still be accepted by the chosen manufacturer.

Retain the TI-recommended split paste apertures over PGND; cap and planarize the holes as part of the specified via-in-pad process. The first and last via centres are within paste apertures; the middle hole nominally spans the 0.20 mm gap between the two paste apertures. Ordinary tenting alone must not be substituted silently. Stencil/assembly review must explicitly see the selected construction. Keep additional broad ground copper and external stitching near C21/C15–17 and output capacitor returns: the three rail vias do not replace the larger current-return and heat-spreading structure. The earlier six-to-eight-via budget applies to full 7 A layer transfers, not to fitting six-to-eight holes in this package strip.

If the assembler rejects filled/capped via-in-pad, an outside-fanout alternative is possible but must be separately routed and thermally qualified. One preliminary, unbuilt two-via escape candidate is (77.65,68.4) and (78.25,68.5), each 0.30 mm drill / 0.60 mm copper, with a short top connection to the rail and C21 GND. Approximate closest electrical gaps to MODE/VIN are 0.28–0.31 mm for the present lands. This is not the selected construction and does not inherit the EVM thermal result. No physical 7 A temperature or transient qualification has been performed for either construction.

