# Economy manufacturing review — 7 November 2026

The user reports approximately $20 for ENIG, $20 for filled/capped vias and
$50 for the selected fine-via option. Currency and live cart totals were not
independently verified. Avoid adding paid depaneling for this two-board pilot.
The finished 60 x 50 mm outline, 45 W input and initial 7 A target remain fixed.
The initial probes below are followed by the completed ECO1 CAD revision.
Factory acceptance, live cart repricing and physical pilot qualification remain open.

## ECO1 completed CAD revision

The user authorized the lower-cost layout. The clean ECO1 candidate is promoted
with PCB SHA256
`250b647492b96f3f715864ef210470b8be057d2d50dd5077c09fccea610f2cc3`.
Native full-severity geometry DRC is zero with zero unconnected items. It has
3,010 tracks/vias, including 305 routing vias, all with >=0.45 mm copper lands.
All original component/pad definitions and placements, zone/keepout definitions,
and USB/CC routing geometry are preserved. Board dimensions remain60x50 mm.
The back silkscreen now identifies A0-12-ECO1.

Twenty 0.40 mm lands become0.45 mm. Ten local fanout vias and their attached
endpoints move by small amounts to restore clearance. U4's three filled/capped
vias are replaced by two ordinary0.30/0.60 mm vias at(77.65,68.4)/(78.25,68.5),
with 0.40 mm top copper connections to PGND9 at(77.79,68.8). The C21 return remains.
INPUT_IMON_FILTERED, BUCK_EN and NTC_ADC are rerouted around those drills.

The all-routing-via paste audit found four older holes under C48/C49/F1 paste.
C48/C49 bypass vias move fromy73.90 toy74.05. The two F1 input-current vias
move fromy76.0 toy75.6, retaining both0.60/0.30 mm vias, their 0.70 mm spacing,
and existing0.8/1.2 mm input copper widths. I2C_SCL and BOOT_N are locally
reconnected and unused stubs removed. All routing drills now clear F.Paste,
including a 25 um nominal allowance. U3's original footprint-ground drilled pads
and separated paste windows are unchanged and remain a distinct assembly review.

The five rerouted signal nets retain their original functions. I2C_SCL grows
from 95.38 mm to 123.96 mm routed copper and adds four vias while retiring one old
dangling via. The other changed signal lengths remain close to baseline.
The extra I2C length is an electrical review item for pilot rise-time checks;
no bus-frequency, pull-up or firmware policy change is made. No In1 signal
tracks are added and the protected power polygons are unchanged.

Two0.30 mm barrels have the same aggregate circumference as three 0.20 mm
barrels, under equal thickness/plating assumptions. At 25 um plating and 1.6 mm
length their ideal parallel copper resistance is approximately 0.59 mOhm in
either arrangement. This does not establish equal thermal performance:
external vias add lateral copper paths and change local heat spreading.
Switching-loop/load-step and enclosed 7 A temperature checks remain physical
pilot work. The TI example's in-pad thermal result is not transferred to ECO1.

Independent promotion checks preserve all footprint text/geometry tokens,
positions/pad nets, zone/keepout geometry and USB/CC route signatures. Of 2,936
baseline route objects, 2,872 are unchanged; 40 are edited, 24 retired and 98 added.
The native via-diameter rule increases from 0.40 to 0.45 mm. No electrical
clearance rule is relaxed. All route edits are recorded in checks/ECO1-promotion.json.
The candidate probes below remain rejected; only the promoted source and new
ECO1 export set are current. No paid premium option, order or external message
was submitted.

## Findings

OSP is a supported flat-finish alternative to ENIG. TI AN-1112 section 4.3
prefers OSP or ENIG and does not recommend HASL for WCSP. This application note
includes PowerWCSP; section 3.2 still requires process optimization to avoid
tilting. JLC's current OSP guidance supports fine-pitch/BGA assembly. Prefer
an OSP quote for this pilot, with U9's exact process reviewed by the assembler.
No copper change is needed merely to specify OSP. This is not confirmation
that a particular JLC order or U9 stencil process has been accepted.

JLC's quote-page tooltip explicitly states that multilayer boards with via
diameter >=0.45 mm can use 0.20 mm drills without the small-via surcharge.
This is a better target than changing every hole to 0.30 mm. The current PCB
has 303 routing vias: 181 at 0.20/0.45 mm, 20 at 0.20/0.40 mm, and 102 at
0.30/0.60 mm (drill/land). U3 also has twelve 0.20 mm drilled pads with 0.60 mm
copper lands. Only 20 routing vias are below the 0.45 mm copper diameter target.
The exact revised cart quotation must still confirm the fee treatment.

An isolated probe expanding those 20 lands to 0.45 mm, keeping all drills and
positions, produces 16 clearance violations and zero unconnected items after
native zone refill. It is not manufacturable. The violations involve local
signal/ground fanout and must be repaired before exporting revised Gerbers.
A separate all-0.30-mm drill probe, with >=0.50 mm lands, produces 501 geometry
violations plus one library mismatch. It is rejected, not a source revision.

The three U4 vias lie inside the solder land. The present approved layout and
manufacturing notes explicitly require filling/capping. This is a selected
construction, not a verified TI requirement that all valid TPS56838 designs
must use filled/capped vias. Do not silently substitute open/tented holes.
An outside-pad fanout previously screened at (77.65,68.4)/(78.25,68.5), using
ordinary 0.30/0.60 mm vias and 0.40 mm top copper connections to PGND9, now
conflicts with routed INPUT_IMON_FILTERED, BUCK_EN and NTC_ADC. A native probe
shows five shorts, zero unconnected items. Those nets need local rerouting;
the proposed external ground path needs switching-loop and thermal review.
Removing all three in-pad vias and retaining the two external vias in that
probe does not demonstrate physical 7 A performance.

Paid depaneling is optional for this pilot. Temporary processing rails can
remain on the test assemblies. No manual cutting method has been approved;
safe removal depends on the factory panel/tab drawing and nearby components.

## Initial revision target, now implemented above

Keep four layers and the 60 x 50 mm finished outline. Prefer OSP, no paid
depaneling, >=0.45 mm routing-via lands with 0.20 mm drills where needed, and
external U4 ground vias if the power-layout review supports them. Complete local
rerouting, native refill/DRC, invariant and paste checks before promotion.
Do not lower electrical clearance rules or merely relabel current Gerbers.
The earlier A0-12-L2R1 upload set retains its old requirements and is superseded
by the ECO1 export set. Never mix its Gerbers with the current ECO1 package.

## Evidence

- [TI AN-1112 WCSP assembly, sections 3.2 and 4.3](https://www.ti.com/lit/an/snva009ai/snva009ai.pdf)
- [TI TPS5683x layout and land pattern](https://www.ti.com/lit/ds/symlink/tps56837.pdf)
- [JLC OSP guidance](https://jlcpcb.com/help/article/pcb-surface-finish-why-osp)
- [JLC quote-page minimum-via pricing tooltip](https://cart.jlcpcb.com/quote?plateType=1)
- Native candidate probes/reports retained in ignored `.tools/routing/economy-review/`.

Prior L2R1 PCB SHA256 was
`9d6b8c5c9584449debff5e520f880f5e9da56d203a37e787b127cf704f8d4e73`.
No order, payment, external message or factory approval was submitted.
