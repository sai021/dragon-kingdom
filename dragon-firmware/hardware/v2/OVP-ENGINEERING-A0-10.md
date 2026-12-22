# Output OVP engineering proposal A0-10

28 October 2026. Independent review for CAD integration. This document proposes
a circuit correction; it is not evidence that CAD integration, transient testing
or manufacturing qualification has passed.

## Circuit intent

Replace the fixed-threshold TPS3702 and its 1k/zener input network with an
adjustable TPS3700 comparator. Divide LED_5V_FUSED by 13 to sense at 0.4 V
for a nominal 5.20-V upstream threshold. A 21-V fault then produces about
1.62 V at the sense input, removing the need for a zener operating near its
knee during normal monitoring. Latch the fault separately from the eFuse's
internal latch, whose EN input can reset that internal state.

## Parts and independently checked pins

| Proposed part | LCSC | Pins / role |
| --- | --- | --- |
| TI TPS3700DDCR | C33002 | 1 OUTA, 2 GND, 3 INA+, 4 INB-, 5 VDD, 6 OUTB |
| TI SN74LVC1G74DCUR | C70285 | 1 CLK, 2 D, 3 inverted Q, 4 GND, 5 Q, 6 active-low CLR, 7 active-low PRE, 8 VCC |
| TI TLV803EA29VDBZR | C5797611 | **V pinout:** 1 active-low RESET, 2 VDD, 3 GND |
| Yageo RT0603BRD07120KL | C705720 | 120k, 0.1%, 25ppm/C, 0603 top divider |
| Yageo RT0603BRD0710KL | C95204 | 10k, 0.1%, 25ppm/C, 0603 bottom divider |

Exact listings were found. Indexed C70285 stock was 3,120; C705720 listings
reported 20,440 or more. Quantities are public/indexed observations, not reserved
stock. C33002/C5797611 listing existence does not confirm quantity. Factory
assembly acceptance and current stock allocation remain to be confirmed.

TLV803E suffix **A** specifies 200-ms nominal reset delay; **29** is the
2.93-V threshold; **V** changes the SOT23 pinout. Do not copy a conventional
GND-pin-1 supervisor footprint/net map into this part.

## Proposed wiring

1. TPS3700 pin5 to +3V3, pin2 GND, 100nF local bypass. Top divider from
   LED_5V_FUSED to pin4 INB-, bottom divider pin4 to GND. Pin6 OUTB to
   POWER_CLEAR_N. Unused INA+ may connect to +3V3, with OUTA unconnected.
   Connecting INA+ to GND is also defined but leaves unused OUTA asserted.
2. TLV803EA29VDBZR pin2 to +3V3, pin3 GND, pin1 to POWER_CLEAR_N, 100nF
   local bypass. Pull POWER_CLEAR_N to +3V3 with 10k. Do not put a large
   timing capacitor on this clear node because that delays OV assertion.
3. LVC1G74 pin8 to +3V3, pin4 GND, 100nF local bypass. Pin6 to
   POWER_CLEAR_N; pin7 and pin2 to +3V3. Pin3 unused. Pin1 receives a
   deliberate MCU arm rising edge and has a 100k pulldown. Pin5 is POWER_Q.
4. Remove the eFuse EN pullup from LED_5V_FUSED. Drive EN from POWER_Q
   through 10k; retain a 100k EN-to-GND resistor. Thus loss of +3V3 does not
   leave an independently powered pullup enabling the eFuse. Add 100k from
   POWER_Q to GND so the power-off high-impedance output has a defined low.
5. Preserve normal MCU off control. If existing LED_ENABLE doubles as CLK,
   the actual buck-release signal must be AND(LED_ENABLE, POWER_Q), not Q
   alone. One implementation retains Q6 gate at LED_ENABLE and places an
   additional 2N7002 in series with Q6's source-to-GND path, gated by POWER_Q.
   Alternatively use a reviewed AND gate. The existing VIN_PD-powered Q5
   clamp remains normally on; only both healthy/armed and MCU-on release it.

The series-MOSFET implementation needs layout and transient verification,
including body-diode orientation. It is a proposal, not a tested switch network.

## Startup, trip and reset

| Condition | Clear/latch result | Intended power result |
| --- | --- | --- |
| 3V3 absent | Latch unpowered; Q pulldown | eFuse EN low, VIN-powered buck clamp active |
| 3V3 rising | POR holds CLR low during settling | Q cleared, both power paths disabled |
| Healthy rail, no arm edge | CLR released; Q remains low | Disabled |
| Healthy, deliberate arm edge | D=1 captured | Q high; buck still requires MCU on and valid PD budget |
| OV threshold crossed | OUTB asserts CLR asynchronously | Q low and remains low after voltage recovers |
| 3V3 drops below POR threshold | POR asserts CLR | Q cleared before logic supply becomes invalid |
| Rail recovers | POR release delay elapses | No automatic re-enable; new deliberate edge required |

A firmware loop that repeatedly generates arm edges would defeat the intended
operator-controlled recovery policy. Future V2 firmware must latch a fault state
in software and require an explicit recovery action with the fault cleared.
Existing lamp firmware must not be flashed unchanged onto this target.

## Static accuracy and dynamic limit

Calculated threshold with 396-404mV comparator reference and initial 0.1%
divider errors is 5.1385-5.2617 V. Including independent 25ppm/C drifts for a
100-C excursion from the resistor reference temperature gives 5.1149-5.2861 V.
These figures exclude input current. A separate **assumed** +/-25nA allowance
adds +/-3mV upstream through the 120k top resistor. TI specifies INB current
at 0.1 V; extending that guarantee to threshold requires confirmation. Do not
label the assumed allowance a guaranteed 0.4-V input-current specification.

TPS3700 assertion delay is 18us typical at its stated test conditions, not a
guaranteed maximum. A latch fixes static fault memory but cannot itself bound
the panel's peak voltage during a shorted high-side switch. Fault source
impedance, L2, output capacitance, comparator delay, eFuse turnoff and stored
energy need switching/fault analysis and controlled pilot measurements. This
proposal must not be presented as a guaranteed 5.20-V LED voltage ceiling.

## Primary and sourcing references

- [TI TPS3700](https://www.ti.com/lit/ds/symlink/tps3700.pdf)
- [TI SN74LVC1G74](https://www.ti.com/lit/ds/symlink/sn74lvc1g74.pdf)
- [TI TLV803E](https://www.ti.com/lit/ds/symlink/tlv803e.pdf)
- [C33002](https://www.lcsc.com/product-detail/C33002.html), [C70285](https://www.lcsc.com/product-detail/C70285.html), [C5797611](https://www.lcsc.com/product-detail/C5797611.html)
- [C705720](https://www.lcsc.com/product-detail/C705720.html), [C95204](https://www.lcsc.com/product-detail/C95204.html)

Primary TI PDFs and extracted text are retained in ignored .tools/v2-reference/.

## Independent check of integrated generator

The later generator was re-read after integration. Its U10 comparator, U11
flip-flop, U12 reset and U13 AND pin maps agree with their manufacturer tables.
U13 SN74LVC1G08DBVR uses A1/B2/GND3/Y4/VCC5 and drives LED_RUN. Q6 gate is
LED_RUN. This implements the AND option above rather than the series-FET option.

Normal MCU OFF makes LED_RUN low even while POWER_PERMIT remains high. It
therefore restores the existing VIN_PD-powered buck-disable clamp. The eFuse
can remain enabled until a fault or brownout clears Q; a raw converter OV still
clears it independently. The output does not instantly discharge on normal OFF.
After OV recovery, a steady high LED_ENABLE cannot rearm the cleared flip-flop;
a new rising edge is required. POR has its own release delay and comparator
startup is covered in the intended sequence. Missing 3V3 removes the eFuse's
former upstream EN pullup, while R59/R50/R60 provide defined low states.

This is a topology/pin-table check, not proof of behaviour for arbitrarily fast
supply collapse, faults or parasitic coupling. Verify those transitions physically.

## Input-power protection follow-up

Merely changing AO4407A to a 60-V PMOS does not coordinate the complete input:
STUSB4500 VDD/VBUS sensing are still limited below the raw TVS's published
31/41-V clamp points, and the controller buck also needs input protection.
The robust direction is a surge cutoff **ahead of the PD controller supply and
VBUS sense path**, so normal VBUS remains observable while excessive input is
disconnected. CC pin short-to-VBUS/ESD protection must be reviewed separately.

Practical candidates:

| Candidate | Exact LCSC listing | Use / limitation |
| --- | --- | --- |
| TI TPS26630RGER | C1850276 | 4.5-60V integrated 6A eFuse; adjustable OV cutoff; preferred simple front-end candidate, quantity unconfirmed |
| TI TPS26630RGET | C2864391 | Same function, smaller reel; indexed listing reports out of stock |
| TI TPS26631PWPR | C2866319 | HTSSOP-20, indexed 679 pieces; supports doubled pulse current, so not identical to TPS26630 overload response |
| TI LM74800MDRRR | C7216630 | 3-65V back-to-back N-FET controller with adjustable OV cutoff; stronger low-input headroom but needs external FETs and separate current limiting |
| Diodes DMP6023LE-13 | C154901 | 60V PMOS; 35mohm specified at 4.5V, indexed 5,161 pieces; not a complete front-end solution |

TPS26630/31 has approximately 31mohm nominal pass resistance: around 0.775W
at 5A; the 53mohm full-temperature maximum screen is approximately 1.325W.
PCB thermal spreading is therefore required. Configure an explicit low-voltage
UVLO (the default is about 15V) to allow USB 5-V boot, an OV cutoff near 22.5V,
and controlled output slew to limit charging. Its 4.5-V minimum leaves little
margin at a weak USB input and must be included in the startup budget.

Example independent OV divider: 177k/10k at a 1.2-V nominal reference gives
22.44V. Including the published 1.176-1.224V reference limits and independent
1% resistors gives approximately 21.58-23.32V before leakage/temperature drift.
150nA worst OV-pin leakage through 177k adds up to 26.6mV. This is a candidate
value set, not an approved transient clamp. TPS2663 OV cutoff delay has a
published 14us maximum at its stated overdrive. Output capacitance and source
impedance must keep protected PD rails below their limits during that delay.
Do not claim a DC cutoff threshold alone guarantees transient survival.

DMP6023LE improves voltage rating and provides a 4.5-V resistance point, but
the current 100k/22k gate divider supplies only about 3.89V at 4.75V input.
Even 10k does not prove a 4.5-V drive worst case once sink voltage is included.
Its body-diode/startup trajectory and hot SOA also remain to be reviewed. The
manufacturer's accessible PDF carries an old advance-information marking, so
current lifecycle/datasheet status should be confirmed before adoption.

No input stage is changed by this review. Before selecting the final revision,
resolve exact stock, reverse blocking, PD load-disconnect control, 5-V startup,
inrush/SOA, surge envelope, protected rail overshoot and PCB thermal loss.

References: [TI TPS2663](https://www.ti.com/lit/ds/symlink/tps2663.pdf),
[TI LM7480](https://www.ti.com/lit/ds/symlink/lm7480.pdf),
[Diodes DMP6023LE](https://www.diodes.com/datasheet/download/DMP6023LE.pdf),
[TI SN74LVC1G08](https://www.ti.com/lit/ds/symlink/sn74lvc1g08.pdf).
