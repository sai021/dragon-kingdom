# Fast LED isolation proposal A0-11

29 October 2026. Implement the companion `OVP-FAST-PROPOSAL-A0-11.json`:
TLV3201 precision detector, existing independent latch, and a separate LTC7001
static NMOS driver plus60V disconnect FET after U9. This removes dependence
on the unspecified complete U9 EN-to-isolation delay. It is a concrete circuit
improvement with an explicit timing qualification target; it is not evidence
that actual matrix voltage stays below5.5V.

## Circuit and exact mapping

U10 becomes **TLV3201AIDBVR / C105188**: OUT1=OV_GOOD, GND2,
IN+3=OVP_REF_1V25, IN-4=OVP_SENSE, VCC5=3V3. R55 becomes
31.2k0.1%25ppm **Yageo RT0805BRD0731K2L / C865399**,0805;
R57 remains10k0.1%25ppm. Nominal trip is
1.25*(1+31.2/10)=5.15V. Use the specified precision resistor; its exact
31.2k selection's primary tolerance/TCR confirmation belongs to the BOM review;
root reports4281 JLC available. No additional filtering capacitor is proposed.

U15 **REF3312AIDBZR / C183104**, SOT23: **IN1=3V3, OUT2=1.25V,
GND3**. C61=100n input bypass; C62=1u50V0805 output bypass, reusing
the existing C3 SKU. REF33 specifies
0.1-10uF capacitive load; a nominal100n capacitor could fall below that minimum.
REF3312 is1.25V, not1.2V. It can both source and **sink5mA**.

D8 **Nexperia BAV199,215 / C40919** uses one junction from sense to
reference: **pin1=A1=OVP_SENSE, pin3=K1/A2=REF1V25, pin2=K2=NC**.
Nexperia Table2 and symbol explicitly confirm that1->3 is ONE junction;
1->2 would traverse two. At26V, the31.2k resistor limits total available
current below0.84mA, safely within reference sinking range. The published
per-junction VF maximum is0.9V at1mA/25C; even the more conservative1.25V
at150mA screen gives a clamp below2.52V. This keeps the powered comparator
inside its common-mode range during a persistent fault. Forward recovery and
cold corner response still require validation; do not infer a universal dynamic
clamp voltage from the DC table.

U16 **SN74LVC1G07DBVR / C7829**: NC1, A2=OV_GOOD, GND3,
Y4=POWER_CLEAR_N, VCC5=3V3; C63=100n. It converts push-pull comparator
output to the existing wired active-low clear. Do not connect the push-pull
comparator directly to the POR output. Existing U11 clear-to-Q, U13 AND,
LED_RUN, and brownout reset remain. LED_RUN drives driver INP; no additional
AND gate is needed. Thus a fault clears the latch, disables the buck, disables
U9 and independently opens the new series switch. A persistent request cannot
automatically re-arm after the fault disappears.

U17 **LTC7001IMSE#PBF / C581062**: VCC1=CUTOFF_12V,
VCCUV2=NC, GND3, INP4=LED_RUN, OVLO5=GND, TGDN6=CUTOFF_GATE,
TGUP7=CUTOFF_PULLUP, TS8=LED_5V, BST9=CUTOFF_BST, NC10,
EP11=GND. Existing **R60=100k LED_RUN-to-GND** supplements the
driver's internal1M pulldown; do not add duplicate R66.
R68=10k from TGUP to gate slows turn-on; **TGDN connects directly to gate**.
R67=2.2M gate-to-source provides passive discharge without consuming most
of the charge pump's15uA minimum specified current. At14V it draws6.4uA.
C64=1u25V local supply bypass; C65=1u50V0805 BST-to-TS, reusing the
existing C3 SKU, with an effective
capacitance target at least80nF at14V. Confirm the selected capacitor's curve.

Q7 **CSD18540Q5B / C86513** reuses Q1's60V part and reviewed manufacturer
land: source1/2/3=LED_5V, gate4=CUTOFF_GATE,
drain5/6/7/8/**EP9**=LED_5V_PRECUT. U9 OUT17-24 and its local C49
move to LED_5V_PRECUT. The matrix, INA226 VBUS monitoring and U7 VCCB
remain on LED_5V. This orientation's body diode blocks forward raw-fault
current when Q7 is off. It is not a complete bidirectional disconnect by itself.

U18 **TLV76012DBZR / C2872732**, SOT23: **OUT1=CUTOFF_12V,
IN2=VIN_PD, GND3**. C66=1u50V input, C67=1u25V output.
R69=10k output-to-GND supplies at least1.14mA at the12V-5% corner,
above the regulator accuracy table's1mA minimum load. Driver current is
additional. Fixed12V makes normal bias closer to LTC7001 gate-resistance
test conditions than a5V supply; it does not erase test-condition differences.
TLV760 is rated30V operating/35V absolute, so input surge coordination remains.

D7 is another BAV199,215 using **pin1=12V, pin3=BST, pin2=NC**.
It is mandatory here to accelerate initial bootstrap charging with the larger1uF
capacitor; charge-pump-only charging can take several hundred milliseconds.
Verify diode-charge startup time. ADI explicitly warns against a
Schottky bootstrap diode because hot reverse leakage can exceed charge-pump
current. The one-junction silicon diode is75V continuously reverse rated.

## Startup, normal OFF and loss of3V3

Leaving U17 VCCUV open selects7V nominal UVLO, with6.5-7.5V rising
limits. At ordinary5V USB input, its12V regulator is in dropout and the driver
remains disabled. That is desirable: only logic boots at5V; LED operation
already requires the negotiated higher-voltage contract and independent buck
UVLO. At the approximately17V buck-enable point, the12V bias has headroom.

POR/brownout holds U11 clear. MCU requests remain low until actual PD
contract and output conditions are checked. The2ms reference settling time in
the REF33 table is typical, not a maximum; firmware should allow a substantial
startup delay and verify plausible reference/raw voltage before deliberately
arming. Preserve U9's gross OVLO to block startup into a pre-existing large
raw fault even while detector supply is invalid.

U9 ramps its output slowly. R68*Q7 input capacitance gives an approximate
42us gate-charging scale using4.23nF, with real gate charge nonlinear.
U9's existing10n dVdt setting produces a millisecond-scale ramp, so Q7 is
expected to close before substantial matrix voltage appears. This ordering
must be checked with the actual Cload and component corners; the42us number
is not a specified switching-time bound. Normal OFF removes INP and opens
Q7 as well as U9; a fresh normal ON uses the existing permitted latch state.

R70=1k from3V3 toGND is intentional. TLV3201 absolute-rating footnote2
explicitly permits input excursions beyond supply rails when current is limited
to10mA or less. The31.2k top resistor limits the26V fault contribution below
0.84mA even if the bottom resistor/reference paths are ignored. Thus a1k
bleed bounds this branch's possible unpowered-rail rise below0.84V, beneath
LTC7001's1.3V minimum low-going threshold. Normal bleed is3.3mA/10.9mW.
Include all other possible injection sources in the final audit. This is an
injection-current argument, not normal powered-off comparator functionality.

## Threshold and delay budget

The existing4.80V nominal converter and approximately4.94V normal maximum
screen leave useful separation from the proposed trip. For independent
0.1% resistors plus a pessimistic100C25ppm excursion, resistor tolerance
becomes0.35% each. Ratio corners are approximately4.09824-4.14192.
REF3312 initial0.15% plus30ppm/C*100C gives a conservative0.45% reference
allowance. Reference/resistor-only corners are approximately5.0997-5.2007V.

Add comparator full-temperature offset4mV, pessimistic CMRR/PSRR shifts,
input bias, diode80nA hot-leakage allowance, reference line/load terms, and
an **assumed3mV input hysteresis allocation**. An engineering static envelope
is approximately **5.06-5.24V**. This is deliberately not a certified bound:
the comparator's1.2mV hysteresis is typical, without a maximum in the table,
and the allocation must be confirmed. The low screen leaves about120mV
above4.94V; load-step/ripple peaks remain relevant to nuisance-trip testing.

TLV3201's55ns maximum applies at20mV input overdrive,15pF output load
and stated supply/temperature conditions. The4.142 maximum ratio means an
additional82.84mV of upstream voltage must be budgeted **before** that
maximum-delay condition is established. A conservative engineering point
for starting the fast response budget is therefore about **5.323V**.

ADI specifies70ns maximum INP-to-output propagation with1nF load; the
table default is VCC=VBST=10V, TS=0. Gate sink resistance4ohm maximum
is specified at VCC=VBST=12V. These are useful bounded component facts,
not automatically a complete Q7 isolation time. Q7 has53nC maximum gate
charge at10V, VDS30V and ID28A; its1.6ohm maximum internal gate resistance
helps. For an engineering80nC allocation at up to14V gate drive and0.2ohm
trace resistance, a conservative1V gate-sink floor gives
80nC*(4+1.6+0.2)ohm/1V=464ns. That80nC is an allowance, not a guaranteed
datasheet or JEDEC maximum at14V/all temperatures. Likewise,1V is an isolation target,
not a guaranteed full-temperature zero-current condition.

Adding55ns comparator, approximately20ns buffer/latch/AND allowance,
70ns driver,464ns gate discharge and roughly75ns sense-RC allocation gives
about684ns. The engineering acceptance target is **complete isolation within
0.7us after the monitor reaches its worst-case trip plus required overdrive**.
It must be simulated and measured across the intended corners; do not label
55+70ns as the complete cutoff delay. Do not route a gate resistor into TGDN.

Using the revised larger raw bank, a simple lossless constant-C screen with
Cmin340.6uF, Lmin1.848uH,21V source,4.8V initial rail and initial inductor
current15A/load removed gives roughly0.2V/us near5.323V. A0.7us isolation
interval would then add about0.14V, reaching roughly5.46V before wiring and
other omitted effects. This is close enough to justify this circuit direction,
but it is not yet a proof of5.5V maximum. Re-run the nonlinear fault model with
the integrated capacitor bank and actual detection point; do not reuse the old
small-capacitance1.61us result as current evidence.

## Footprints, energy and sourcing

Owned `tools/make_cutoff_footprints.py` generates two KiCad-loadable lands.
The used LTC7001 MSE land has EP11=1.68x1.88mm,0.5mm pitch,
0.95x0.30mm lead lands at X+/-2.125mm. Outer span5.20mm and inner gap
3.30mm follow the manufacturer example ranges;0.30 width is within its
0.305+/-0.038 range and leaves0.20mm copper spacing. Segmented EP paste
is an engineering stencil choice pending assembly review. The existing native
EP1.68x1.88 footprint has longer1.45mm lead lands; do not claim identical lands.

The optional unused30V Q3A land was also generated. Its primary page1
top icon was visually checked after correcting an earlier erroneous extracted
text interpretation: **S1-3,G4,D5-8 and EP9 drain**. The selected60V Q5B
avoids the30V alternative's narrow margin and reuses an existing controlled land.

Fast interruption does not dispose of energy. Upstream L2 continues charging
the35/50V-rated raw bank after Q3 shorts. Downstream wiring inductance can
raise actual matrix voltage after local cutoff; its energy is Lwire*I^2/2.
For example,2uH at15A is0.225mJ. The required downstream effective C for
a specified starting voltage V0 and peak limit Vmax is
**C >= Lwire*I^2/(Vmax^2-V0^2)**. At5.4V starting voltage and5.5V ceiling,
that example requires at least413uF; at5.3V it requires208uF. Existing1uF
bypass alone is not a wiring-energy solution. Actual matrix capacitors, harness
inductance and current decay need evidence. Reserve appropriate downstream
bulk/negative-kick diode options if those values remain unverified; do not
add a nominal5V TVS and claim a precision5.5V clamp.

Fresh BOM evidence: TLV76012 C2872732 has3467 JLC available units.
LTC7001IMSE#PBF C581062 has55 retail/35 JLC available; this can support
a small pilot but not the110-part100-board allocation. Industrial-grade
authorized-distributor stock was found by the BOM agent, but the user's LCSC
preference makes that an explicit procurement hold rather than an automatic
channel substitution. Keep the industrial grade; E-grade0-85C guaranteed
specification differs despite its broader assured-by-design operating range.

## Primary references

- [TI TLV3201](https://www.ti.com/lit/ds/symlink/tlv3201.pdf), pin table, absolute-rating footnote2 and timing tables
- [TI REF33](https://www.ti.com/lit/ds/symlink/ref33.pdf), input/output pins, +/-5mA operation and temperature/load terms
- [TI SN74LVC1G07](https://www.ti.com/lit/ds/symlink/sn74lvc1g07.pdf), open-drain interface and timing
- [ADI LTC7001 RevG](https://www.analog.com/media/en/technical-documentation/data-sheets/ltc7001.pdf), electrical table, pin functions, bootstrap and MSE drawing
- [TI CSD18540Q5B](https://www.ti.com/lit/ds/symlink/csd18540q5b.pdf),53nC/1.6ohm maximum test conditions
- [TI TLV760](https://www.ti.com/lit/ds/symlink/tlv760.pdf), corrected OUT1/IN2/GND3 pin map and load conditions
- [Nexperia BAV199](https://assets.nexperia.com/documents/data-sheet/BAV199.pdf), Table2 pins1A/2K/3middle, per-diode VF and leakage

No hardware fault injection, oscilloscope captures, qualified maximum isolation
time or production release is claimed. The companion JSON and footprints make
the correction reviewable and integrable now while those explicit tests remain.
