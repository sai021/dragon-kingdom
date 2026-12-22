# High-side-short OVP review A0-11 — 29 October 2026

**TPS3700 is too slow to establish protection against a shorted buck high-side MOSFET.** Its approximately 18 µs typical response is already longer than the modeled rise to damaging voltages; its unbounded maximum cannot support a guaranteed peak-voltage claim. Replace the slow detector with a fast comparator and precision reference, retain the independent latch, and close the eFuse turn-off timing gap before release. Comparator replacement alone does not prove the complete system safe.

No shared CAD/generator was edited. Results are analytical fault sensitivity, not hardware measurements or switching simulation. 5.5 V below is a convenient engineering screen threshold, **not a verified limit for the user's purchased matrix**.

## What the actual topology does

Q3 drain is VIN_PD; a drain-source short connects that rail through L2 to LED_5V_RAW. C31–C38 are on RAW **before** R33, F2 and U9. Precision OVP senses LED_5V_FUSED, upstream of U9. U11 latches off U9 through R49/R50 and disables normal buck switching. Disabling LM5145 cannot interrupt a physically shorted Q3. U9 can isolate the LED load if it turns off in time, but cannot protect the upstream 10 V output capacitors from a persistent 19–21 V fault. The 25 A fuse is not a precision overvoltage clamp and a lightly loaded high-side short need not clear it.

U9's nominal ~18 A output current limiter does not bound current charging C31–C38, because that charging current does not pass through U9. Likewise its fast short-circuit trip is not automatic protection against an unloaded output overvoltage.

## Numerical rise and source models

Ignored reproducible scripts/results: `.tools/v2-reference/fault-review/fault_lc.py`, `fault_lc_cases.json`, `fault_finite_input.py`, `finite_input_cases.json`. Integration uses 10 ns steps; voltages are sampled at that resolution. An ideal direct fault, no resistive losses, constant-current load, and constant selected inductance are deliberately simplified assumptions. No modeled open-circuit event is presented as a measured cutoff.

Stiff-source equations are `di/dt=(Vin−Vraw)/L`, `dVraw/dt=(i−Iload)/C(Vraw)`. Sweep: Vin 19/21 V; L 1.848/3.3/3.96 µH; initial current 0/15 A; load current 0/15 A; Murata output curves at −40/25/85/105°C and 0.01 Vrms; ceramic curve scaled by 0.9/1.1 as an initial-tolerance sensitivity assumption; polymer 176/264 µF. All start at 4.8 V. The 1.848 µH value includes an assumed further 30% inductance decrease, not a measured operating-point limit.

Crucially, capacitance is updated with voltage from the primary curves, rather than holding the 4.8 V value throughout a rising fault. Curves themselves remain typical, not guaranteed production minima. Model stops at 10 V because the output capacitor voltage rating is then reached; it does not extrapolate component survival above its rating.

| Time after first 5.20 V crossing | Modeled stiff-source Vraw |
|---|---:|
| 0.10 µs | 5.209–5.219 V |
| 1.00 µs | 5.284–5.380 V |
| 2.60 µs | 5.433–5.726 V |
| 5.00 µs | 5.696–6.395 V |
| 18.00 µs | minimum 7.951 V; 136/384 cases already reach 10 V |
| 20.60 µs | minimum 8.570 V; 218/384 cases already reach 10 V |

Across the 384 cases, time from 5.20 to 5.50 V is only **1.61–3.27 µs**; to 6 V, 3.68–7.37 µs; to 7 V, 6.77–13.45 µs; to 10 V, 13.02–25.90 µs. Initial 0 A/load 0 A and initial 15 A/load 15 A have the same ideal voltage trajectory because their initial capacitor current is equal. The initial 15 A/load suddenly removed case is especially relevant to a disconnected or low-brightness matrix.

An unlimited PD supply is not necessary for the failure. A second model includes the actual input bank's voltage-dependent capacitance: C15–C20 and C9, at 25°C, and either zero external source current after fault or an ideal 5 A source limited to the original 19/21 V. It sweeps L 1.848/3.3 µH and the same initial/load currents; output polymer 176 µF and 0.9 times ceramic typical curves. It is a sensitivity model, not a validated PD adapter model.

| External input source after fault | Vraw at 18 µs after 5.20 V crossing | Maximum reached within 100 µs across cases |
|---|---:|---:|
| 0 A; charged local input caps alone | 6.094–7.896 V | 6.135–7.933 V |
| 5 A ideal source | 6.529–8.216 V | 6.529–9.167 V |

Losses, ESR/ESL, input cable dynamics, converter shoot-through, source current limiting and saturation change those numbers. They cannot be replaced by an assumption that the 5 A adapter prevents the fault. Actual LED-terminal voltage also depends on output wiring, matrix capacitance and U9's transient conduction. The raw-voltage results identify a real protection shortfall, not exact LED-terminal maxima.

## Detector and cutoff evidence

- [TPS3700](https://www.ti.com/lit/ds/symlink/tps3700.pdf): 18 µs typical assertion at stated conditions; no maximum in the timing table. Near-threshold response and divider/input parasitics add uncertainty.
- [TPS25983 current datasheet](https://www.ti.com/lit/ds/symlink/tps25983.pdf): `tOVP=2.6 µs` is **typical**, measured from its own OVLO comparator condition to VOUT falling. It is neither a maximum nor an EN/UVLO-to-isolation specification. No guaranteed complete EN-to-FET-off delay was found. Adding 18+2.6 µs is only an illustrative sensitivity, not a certified delay budget. Its OVLO divider's large static tolerance is another reason that gross backup cannot serve as the 5.20 V precision detector.
- U11 clear-to-Q, U13/Q6/Q5 switching, R49 with U9 input capacitance, PCB parasitics and downstream cable inductance must be included where relevant. Q5's buck disable does not repair the Q3-short fault.

## Concrete fast-comparator replacement proposal

The best straightforward precision improvement found is **TLV3201AIDBVR, LCSC C105188**, with **REF3312AIDBZR, C183104**, and **SN74LVC1G07DBVR, C7829**. These exact TI identities are listed by LCSC; listing is not allocated stock or assembler acceptance. TI product pages identify the families as active. [Comparator](https://www.ti.com/lit/ds/symlink/tlv3201.pdf), [reference](https://www.ti.com/lit/gpn/REF33), [open-drain buffer](https://www.ti.com/lit/ds/symlink/sn74lvc1g07.pdf); [C105188](https://www.lcsc.com/product-detail/C105188.html), [C183104](https://www.lcsc.com/product-detail/C183104.html), [C7829](https://www.lcsc.com/product-detail/C7829.html).

Use comparator IN− for the divided monitored rail and IN+ for the divided precision reference, so fault drives output low. Feed its push-pull output through the open-drain buffer to existing POWER_CLEAR_N; **do not directly wire-OR the push-pull output with POR**. Keep U11's reset-dominant independent latch. Add local supply bypassing and ensure startup cannot arm until reference and logic rail are stable. Existing POR alone does not establish a settled reference.

REF3312 is **1.25 V**, despite its name. A 21.3 kΩ/10 kΩ precision divider creates 0.399361 V; existing 120 kΩ/10 kΩ rail sensing then trips nominally at 5.191693 V. Both dividers need explicit resistor initial tolerance/TCR, input-bias and reference load/line/drift accounting. Reference maximum initial accuracy is ±0.15%; maximum temperature coefficient 30 ppm/°C. Avoid an assumed exact 0.400 V reference.

With this 13:1 sensing, a 26 V fault gives 2.0 V at the comparator, which is inside powered 3.3 V input limits. This avoids a clamp into the 3.3 V rail. Powered-off input behavior still needs an explicit check: TLV3201 abs max is not permission to inject an unbounded current into an unpowered device. Maintaining the live input rail or adding a documented current-limited/supply-independent protection arrangement is necessary.

TLV3201's 2.7 V and 5 V timing tables state 50 ns maximum at 25°C/20 mV overdrive and 55 ns maximum in their full-temperature rows; offset is up to 4 mV over −40…125°C. Preserve the table's conditions, including 15 pF load, rather than using the 40 ns headline. Crucially, **20 mV input overdrive means 260 mV additional monitored-rail voltage** at 13:1. That overdrive requirement belongs in a conservative maximum-voltage budget; one cannot start a guaranteed 55 ns timer at zero overdrive. Input common-mode dependence, full-temperature timing conditions and ramp response must be resolved for final sign-off.

The buffer's headline maximum delay is 4.2 ns at 3.3 V under its specified load conditions; the latch and cutoff remain additional. A lower nominal trip, lower divider ratio with a safely scaled reference, or a lower-overdrive characterized comparator may be needed after normal rail tolerances and actual matrix limits are known. Do not merely declare 5.20 V plus 55 ns safe.

An alternative is **TLV3501AIDBVR, C193413**: manufacturer specifies **12 ns maximum at 5 mV overdrive over −40…125°C**, and 7 ns at 20 mV. With 13:1, 5 mV becomes only 65 mV upstream. It is a stronger fast-fault candidate, but its ±6.5 mV offset specification is at 25°C, temperature drift is typical, and internal hysteresis is 6 mV typical. These leave a weaker guaranteed precision-temperature bound. It also has a shutdown pin that must be tied for the intended active state and a push-pull output requiring the buffer. [Primary datasheet, visually checked table](https://www.ti.com/lit/ds/symlink/tlv3501.pdf), [exact LCSC identity](https://www.lcsc.com/product-detail/C193413.html). This is a candidate with an explicit accuracy gap, not an unconditional substitute.

TLV9021 was also checked: excellent precision/open-drain convenience, but its 100 ns response is typical with no maximum in the retrieved table. LTC4367's documented fast turn-off maximum is several microseconds under a specified 2.2 nF gate load, so it does not automatically solve a sub-2-µs voltage budget. Neither should be selected by headline speed alone.

## Recommendation and release condition

Implement a fast precision detector/latch path as an autonomous circuit improvement, then establish a **complete maximum isolation delay**, including overdrive voltage, threshold errors and U9. For the example 5.50 V screen and ideal 5.20 V trip, the present model gives as little as 1.61 µs total; static threshold/overdrive consume part of that margin. A faster detector is useful but cannot erase missing U9 timing evidence. Obtain manufacturer timing support or add a separately characterized fast series cutoff stage if the complete budget cannot be closed. Merely adding an arbitrary TVS voltage is not a precision LED clamp.

Also address persistent raw-side fault energy: output caps are upstream of U9 and rated only 10 V. A fast input cutoff/crowbar with coordinated, quantified energy handling or a converter safety architecture must stop or safely absorb that persistent high-side-short input. Upstream source cutoff alone must account for already charged input-bank energy. Component/copper survival, surge SOA and fuse clearing must be calculated; assuming F2 opens is inadequate.

An alternative concrete architecture is to rate the entire RAW capacitor bank for the maximum credible fault input voltage, leaving U9 to isolate the LED load. If the project retains a 26 V input-fault case, that normally points to 35 V/50 V capacitor selection rather than another 10 V bank. This changes capacitance, ESR, footprint, cost and compensation and requires a new bias/ripple/loop review. Q4 must remain off after the fault latch; shorted-Q3 cross-conduction before shutdown also needs an input-fuse/MOSFET SOA review. A capacitor-rating increase alone does not protect the downstream LEDs.

Required physical evidence is a controlled, current/energy-limited fault injection showing actual LED-terminal peak, detector-to-isolation timing, no latch restart and safe component temperatures across chosen voltage/load corners. These electrical validation details do not require enclosure decisions or additional user permission, but they remain necessary before a safe-to-order/sign-off claim.
