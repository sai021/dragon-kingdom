# Compact integrated buck A0-12 — 30 October 2026

**Select TPS56838RPAR/C37533416 at 500 kHz, Coilank APS0770M3R3F/C49261228 3.3 µH, and six raw 10 µF/50 V MLCCs.** The selected feedback setting remains **4.7874 V nominal**, using stocked 68.1 kΩ + 1.69 kΩ precision series resistors and a 10 kΩ bottom resistor. Preserve the TPS56838 compact draft and qualify the actual attached matrix capacitance; unknown panel capacitance does not justify another automatic controller swap.

This supersedes the former 75 W/15 A buck and compensation work. Current scope is **60×50 mm PCB, 45 W total USB input, preferred 15 V/3 A contract, LED current ceiling about 7 A**. At the selected voltage, LED power is approximately 33.5 W before output-path loss. Logic and peripherals consume part of the same USB budget.

## Controller comparison and protection limits

[TPS5683x primary datasheet Rev B](https://www.ti.com/lit/ds/symlink/tps56837.pdf) covers TPS56837 and TPS56838. The latter uses FCCM; its consistent switching and avoidance of light-load pulse skipping are useful for an illuminated matrix with black-to-bright transitions. Internal compensation and MOSFETs remove the old external gate-drive, current-sense shunt and Type-III network. The 3×3 mm RPA10 device is [ACTIVE](https://www.ti.com/product/TPS56838/part-details/TPS56838RPAR).

TPS56837 is the Eco-mode, same-land fallback, with more sourcing margin but different light-load behavior. [LM61495-Q1](https://www.ti.com/lit/ds/symlink/lm61495-q1.pdf) is a stronger voltage/current-margin alternative: 36 V operation, 10 A rating and a 4.5×3.5 mm RPH16 package. Its peak-current-mode control and primary 400 kHz example with ceramic plus 220 µF bulk make it a useful alternative if the actual panel cannot be stabilized with TPS56838. Its internally compensated loop still does **not** grant unlimited unspecified output capacitance. It also needs additional bypass/mode/bias connections and a different land. Available LM61480 stock was insufficient for the intended batch; adjustable LM61495QRPHRQ1/C3188410 had adequate assembly inventory. Neither is the selected draft.

TPS56838 recommended input maximum is 28 V, absolute maximum 32 V. The selected input protector/TVS must keep the live buck input within its applicable limits, including ringing. Internal 125%-threshold OVP with 32 µs typical deglitch is not precise LED protection. Keep the separately reviewed output cutoff and fault permission logic. **5.5 V is only an engineering test boundary pending verified matrix specifications; no transient peak below 5.5 V is guaranteed.**

## Integration values, pins and exact lands

The companion `COMPACT-BUCK-A0-12.json` supplies exact identities and logical pin/net connections. Default values are:

- MODE: **30.1 kΩ/C23000**, selecting 500 kHz and the high valley-current-limit option. The low option's 6 A minimum valley threshold can interfere with 7 A operation; do not use the 10 kΩ mode value.
- Output divider: **RT0603BRD0768K1L/C861521, 68.1 kΩ**, plus **RT0603BRD071K69L/C861204, 1.69 kΩ**, both 0.1%/25 ppm; bottom **RT0603BRD0710KL/C95204, 10 kΩ**, same precision. Root's R26 is the replaceable 1.69 kΩ segment. A factory 0 Ω option gives 4.686 V only after panel minimum-voltage review; it is not the default.
- Six output and three buck-input **CL32B106KBJNNNE/C138687, 10 µF 50 V 1210**; local input HF and BOOT capacitors 100 nF; SS **47 nF/C1622**, about 4.7 ms typical ramp; feedforward **CL10C151JB8NNNC/C37298, 150 pF C0G** across the complete upper divider.
- R30 loop-injection link defaults to **0 Ω**, preserving 4.7874 V. A temporary 49.9 Ω measurement substitution raises the DC target by approximately 3 mV. EN has a 10 kΩ default-off pulldown and is driven by qualified hardware permission, not left floating. PG pulls up to 3.3 V.

TI pins: **1 EN, 2 FB, 3 AGND, 4 PG, 5 SS, 6 SW, 7 BOOT, 8 VIN, 9 PGND, 10 MODE**. The independent review of root's `compact_power_components.py` found these correct, including C18 between BOOT7/SW6 and C20 across the full series upper divider. The source review is not a compiled-netlist pass; run the new screen after generation.

`tools/make_compact_buck_footprints.py` constructs **TI_RPA0010A_TPS5683x** directly from manufacturer copper/stencil drawings, pages 32–33. VIN8 is a single custom comb-shaped pad, SW6/PGND9 have continuous copper and split paste, and no fictitious exposed pad is added. Both generated lands loaded successfully using native KiCad Python. The closest critical gaps are 0.255 mm around SW6 and 0.250 mm between SW6/BOOT7. Board DRC and stencil acceptance remain separate checks.

The 7 November L2R1 cost revision uses the Coilank APS-F APS0770 manufacturer land, 2.50 x 7.20 mm at +/-2.65 mm centres. Maximum body is 7.85 x 8.05 x 7.0 mm in local footprint coordinates. This is a different land from the earlier Coilcraft part. The routed board includes local NT1 fanout repair and moves eight RAW power vias to y82.55 outside paste, preserving their 0.60/0.30 mm diameters/drills. A nearby 0.50 mm 3V3 inner-layer route is moved to y83.35, and one ordinary ground stitch is added. See L2-COST-REVIEW-A0-12.md and checks/L2R1-promotion.json.

## Current, loss and power budget

At approximately 15 V input, 4.7874 V/7 A and 500 kHz, nominal ripple is about 1.98 App. With −20% initial inductance, peak current is about **8.23 A**, RMS about **7.04 A**, and maximum-25°C-DCR inductor loss approximately **0.47 W**. The replacement inductor ratings are 19.4 A typical saturation at 40% inductance loss, 15.1 A typical at 40°C-rise reference conditions, and maximum DCR 9.42 mΩ. Coilcraft used a 30% saturation criterion, so the numerical saturation ratings are not directly interchangeable. These are not a hot, assembled-system guarantee. The shorter XAL7030 alternative dissipates approximately 1.06 W DC under the same current, before additional AC/temperature loss.

High current-limit mode provides an 8 A minimum valley limit; normal calculated valleys remain below that. High-side peak limit is 12.75–17.25 A, so these internal limits do not enforce a 7 A user budget. Firmware/current telemetry and input-contract policy must impose that ceiling.

The 45 W budget screen includes auxiliary input power. At 4.7874 V/7 A, an **assumed 90% buck efficiency plus 5 W auxiliary allowance** requires about **42.24 W**. At a 14.25 V bus and 3 A ceiling, only 42.75 W is available. At the pessimistic upper feedback/TCR corner the same assumptions require about 43.03 W, exceeding that low-bus budget. This identifies a required derating/measurement corner; it is not permission to draw more than 3 A. Do not advertise 45 W as the LED output allocation.

Nearby 12 V/19 V primary efficiency plots suggest a 94–96% engineering loss estimate around this load, not a guaranteed 15 V figure. That corresponds to roughly 1.4–2.1 W total converter loss. The TI four-layer EVM effective thermal resistance is 30°C/W versus 68.1°C/W in its JEDEC setup. Neither can simply be assigned to this 60×50 mm board. Use substantial ground copper/thermal vias and verify the hot, enclosed 7 A case, logic/peripheral heating and thermal derating with a pilot board.

## Capacitor range and attached matrix

Samsung's existing primary curve gives roughly **56.7 µF typical** for six output capacitors near 4.8 V and 19.7 µF for three input capacitors at 15 V, under its 25°C/1 kHz/1 Vrms conditions. These are not guaranteed small-signal minima over temperature or age. Input ripple is about 3.26 Arms total at 7 A; individual-capacitor temperature rise and current sharing must be checked.

The TPS56838 5 V/500 kHz reference uses 3.3 µH and recommends output capacitance equivalent to 1–10 of a particular Murata 22 µF/25 V part; its two-cap example has 35 µF effective capacitance at 5 V. Its maximum is not a universal 220 µF nameplate allowance. Six selected raw MLCCs fall within that starting range, but attached matrix capacitors remain visible through the output eFuse.

For an illustrative 12 mΩ path, a 220/470/1000 µF panel bank still presents approximately **219/465/951 µF effective capacitive susceptance at 3 kHz**. Their series-RC zeros are approximately 60.3/28.2/13.3 kHz. Thus the eFuse does not isolate panel capacitance from loop dynamics. Cable inductance and capacitor ESR further change the plant. The datasheet permits greater capacitance with careful feedforward tuning; this requires a bounded/actual panel impedance and load-step/loop measurements. Do not carry over the old 440 µF raw can bank or declare the attached-panel loop qualified from the local six-cap count.

Freeze the compact TPS56838 draft with this explicit qualification hold. If the measured panel load cannot meet the voltage/transient/stability requirements after feedforward tuning, LM61495-Q1 remains a reviewed alternative; it is not an automatic substitute based only on a hypothetical 1000 µF panel.

## DC and transient OVP budget

Selected feedback plus full-temperature reference limits gives **4.707–4.868 V** using initial resistor tolerances. A pessimistic independent 100°C excursion of both 25 ppm resistor legs widens this sensitivity to **4.687–4.889 V**, excluding bias, aging, noise and transient effects. The optional 49.9 Ω injection substitution adds about 3 mV.

For an illustrative 5.25 V output OVLO target with ±2.5% total error, minimum trip is 5.11875 V and maximum trip 5.38125 V. Only about **230 mV** remains above the upper DC sensitivity, or about **227 mV** with the injection resistor. Consequently an assumed +250 mV load-release transient does not establish a no-nuisance-trip result. Replace this illustration with the final protector/divider corners and measure actual 0→7 A and 7→0 A behavior. Slow fault response specified only typically does not establish a guaranteed maximum LED voltage, even if the static threshold is below 5.5 V.

## Repeatable verification and remaining work

Run `tools/compact_buck_screen.py`. It records 7 A ripple/current/loss cases, total-input-power corners, feedback limits, attached-capacitor sensitivity and independent compiled-design checks. `--require-design` makes a stale/incorrect controller design fail; `--native` additionally inspects generated critical footprint pads with KiCad Python. Default output is ignored local evidence, not a release qualification claim. This replaces the relevance of the old 15 A/75 W analytical assumptions.

Historical 30 October assembly snapshots are copied from `COMPACT-SOURCING-A0-12.json`. The L2R1 selection is recorded separately in `checks/assembly-identity-L2R1-2026-11-07.json`; other current dated part snapshots remain separate. Availability is not allocation. Remaining work includes compiled ERC/DRC and connectivity verification, actual panel impedance, startup/load-step/loop response, supply/cable transitions, thermal derating, input/output fault tests and real current-budget validation. No physical tests are claimed here.
