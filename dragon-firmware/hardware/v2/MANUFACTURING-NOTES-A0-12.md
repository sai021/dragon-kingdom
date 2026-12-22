# A0-12-ECO1 pilot manufacturing notes — development draft

Current native outline: 60 mm across the USB edge × 50 mm. Four copper layers.
These notes describe the present CAD and quotation requirements. They are not
a manufacturing release, a factory capability confirmation or a placed order.

## Copper construction and fine geometry

The engineering resistance screens assume 35 µm finished outer copper and
approximately 17 µm inner copper. The actual stackup, finished hole plating,
controlled impedance proposal and thermal performance remain unconfirmed.
In1 is reserved for continuous GND outside the antenna keepout. The short
bottom USB pair has a deliberate In2 ground-reference corridor; it must remain
free of crossing traces and copper voids after routing and refill.

Current CAD minimum track is 0.15 mm, default electrical clearance 0.20 mm,
minimum ordinary via land 0.45 mm and finished drill 0.20 mm. These are design
inputs, not a statement of the assembler's accepted production tolerances.
The JAE USB locator-slot geometry and local rule require review against the
exact DX07S016JA1R1500 footprint. Do not replace the connector land by scaling.

## Economy finish and via process

Prefer OSP for this assembled pilot. TI AN-1112 section 4.3 prefers OSP or ENIG
for WCSP and does not recommend HASL. JLC documents OSP for fine-pitch/BGA
assembly. Obtain acceptance of the exact U9 process; do not add ENIG solely
because it was suggested in the earlier ordering discussion.

JLC's current quote-page tooltip states that multilayer boards with >=0.45 mm
via lands can use 0.20 mm drills without the fine-via surcharge. Quote against
the actual Gerbers: minimum drill 0.20 / land 0.45 mm. Do not claim a 0.30 mm
minimum drill just to obtain a lower screen price. If the UI still adds the
fine-via fee, obtain repricing against the actual drill/land combination.
No live revised cart total or factory price allocation is claimed here.

ECO1 removes the three earlier filled/capped U4 in-pad vias. PGND9 now reaches
two ordinary plated vias at (77.65,68.4) and (78.25,68.5), each 0.30 mm drill /
0.60 mm land, through short 0.40 mm top copper branches. Keep the existing
C21-to-PGND connection and TI split paste apertures. These holes are outside
the solder paste. No routing via has a filled/capped requirement flag.
Ordinary tented/solder-mask-plugged processing is the quote target, with U3's
separate native module-ground pattern reviewed below. Epoxy-filled/copper-capped
processing is no longer specified for U4 in ECO1.

The reference EVM's distributed in-pad topology is not retained. The two new
0.30 mm barrels have the same aggregate nominal circumference as three 0.20 mm
barrels, assuming equal plating/thickness. This does not establish equal thermal
performance: heat now travels laterally through the PGND copper. Switching-loop,
startup/load-step and enclosed 7 A temperature testing remain pilot requirements.
See ECONOMY-MANUFACTURING-REVIEW.md for provenance and native invariant checks.

Main power-transfer arrays use ordinary 0.30 mm drill / 0.60 mm land vias
outside paste. U9 has two compact 2×3 banks with broad top flares and bottom
power copper. Their current sharing is unequal and must not be advertised as
six independently qualified equal-current vias. The short 0.28 mm U9 escapes
and approximately 0.69 mm constrained SW corridor require pilot thermal review.

U3 also retains the native KiCad module-ground pattern: a 3.9 mm ground land,
twelve 0.20 mm drilled ground connections, and nine separate paste windows.
Those footprint drill pads are tented on B.Mask and do not have paste openings;
the earlier U4 in-pad construction is now removed. Have the
assembler review the retained module land, paste windows and backside tenting.
New routing-repair vias are checked against solder lands before acceptance.
All routing-via drills clear top paste apertures, including a 25 um nominal margin.
ECO1 also moves two older C48/C49 bypass vias and the two F1 input vias clear
of their paste lands, retaining existing power-via diameters/drills and widths.

## Assembly and inspection

TPS259480 uses the reviewed YWP0012A PowerWCSP land. Obtain explicit
acceptance of its package, 75 µm stencil proposal and inspection/rework process.
Let the assembler assess its included stencil process against these apertures;
do not automatically add a paid special/step stencil without a specific need.
Mechanical JST GH anchors are intentionally unnumbered floating copper pads;
they remain soldered mechanical anchors. Inspect pin 1, polarity and the
actual mating harness orientation from the assembly drawing and net map.

Probe pads are 1.5 mm exposed copper without paste. Fixture planning assumes
a 1.0 mm tip and ±0.15 mm alignment; the factory must confirm accessibility.
The six-pad UART fixture is unfitted, not a purchased connector.
Pilot intent is five fabricated boards and two assembled, all SMT on top plus
THT J3/J5/LDR1. Keep any temporary assembly rails for pilot testing if this avoids
a depaneling fee. Finished PCB outline remains60x50 mm. Do not cut rails until
the actual panel/tab drawing and nearby component clearance are understood.

## Pilot versus production

Before ordering a pilot, finish routing, obtain clean native CAD checks,
inspect final fabrication and assembly exports, and settle the above factory
processes and exact procurement. Existing matrix electrical specifications and
approved module/harness maps remain part of the electrical review.

The built pilot then establishes converter stability with the actual matrix
capacitance, startup/downshift and input budget, overshoot/cutoff behavior and
component/connector temperatures. A 7 A target is not an already-qualified
continuous product rating. Production of the intended 100 boards follows
successful pilot qualification. Existing lamp firmware is incompatible with
this new pin map and power policy.
