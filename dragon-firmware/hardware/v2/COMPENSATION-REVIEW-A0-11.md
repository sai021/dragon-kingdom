# Compensation and capacitor refinement A0-11 — 29 October 2026

**Provisional recommendation: use two Nichicon PCR1V221MCL1GS/C6949282 for C38/C57, change C27 to 1 µF and R31 to 49.9 Ω.** Keep R27=1.5 kΩ, C28=150 pF, C29=2.7 nF and R28/R29/R30 unchanged. The two compensation changes reuse existing C12 and R30 sourcing identities, respectively. This recommendation **supersedes the Panasonic two-can proposal** in `OUTPUT-CAPACITOR-REVISION-A0-11.md`; that earlier document remains historical evidence.

This materially improves the modeled loop, but is not stability sign-off: a deliberately pessimistic delay sensitivity retains poor gain margin despite adequate phase margin. Root owns CAD integration and the canonical `loop_screen.py`; neither was edited by this independent review.

## Why the bank changed

The Panasonic pair's specified cold/aged bank ESR reaches 200 mΩ, effectively removing much of its bulk capacitance from the loop at higher frequency. Passive searches found improvements, but no useful single-crossover, ≥50°-margin design across that broad bank within the searched values. This is a search result, not a mathematical impossibility proof. A slow example produces >100° margin but only 0.55–0.59 kHz crossover; its apparent margin does not demonstrate acceptable matrix load-step performance.

Nichicon's [exact primary product page](https://www.nichicon.com/en-us/part/pcr1v221mcl1gs/774/) identifies PCR1V221MCL1GS as Mass Production. Its [PCR primary sheet](https://www.nichicon.co.jp/english/_assets/images/products/catalog/corporate/digital/PCR_e.pdf) specifies 220 µF ±20%, 35 V, 3.3 Arms at 125°C/100 kHz, 21 mΩ maximum initial ESR at 20°C/100 kHz, and 42 mΩ maximum after-endurance ESR at −40°C/100 kHz. Endurance is 4000 h at 125°C, capacitance change ±20% relative to initial, with ESR ≤200% of the initial limit after restoration to 20°C. For two parallel cans, compound initial/lifetime capacitance is **281.6–633.6 µF** and the specified cold-after-endurance bank ESR is **21 mΩ**, substantially tighter than Panasonic's 200 mΩ. These specified measurement conditions are not universal all-frequency/all-temperature limits.

## Exact parts and stock evidence

| Reference | New value / identity | LCSC | Reuse / allocation evidence |
|---|---|---|---|
| C38, C57 | Nichicon PCR1V221MCL1GS, 220 µF 35 V | C6949282 | JLC public API: stock 364, available 358 |
| C27 | Samsung CL10B105KA8NNNC, 1 µF 25 V X7R ±10%, 0603 | C29936 | Existing C12 SKU; stock 679,724, available 523,127 |
| R31 | UNI-ROYAL 0603WAF499JT5E, 49.9 Ω ±1%, 0603 | C23185 | Existing R30 SKU; stock 1,436,066, available 1,166,690 |

Snapshots dated 29 October are in `INPUT-SOURCING-STOCK-A0-11.json`; exact API timestamps/URLs are copied into the companion review JSON. These are assembly inventory observations, not a reservation or guaranteed future supply. Two cans per board require 220 pieces for 100 boards with 10% allowance. Samsung's [primary C27 page](https://product.samsungsem.com/mlcc/CL10B105KA8NNN.do) confirms Mass Production and the exact packaging suffix. Other existing-SKU demand must be counted by the BOM allocator.

## Exact Nichicon land and dimensions

The [manufacturer SMD Reflow and Land Pattern guide](https://www.nichicon.com/getmedia/29c3243e-39af-4295-a6ca-5d3658b33846/smd-reflow-and-land-pattern.pdf), page 1, was visually checked. The applicable table is **standard conductive polymer aluminum solid electrolytic capacitors**, diameter 8 mm. It is not the hybrid, FPCAP or vibration-resistant table.

For horizontal terminals use two **3.5 × 2.0 mm** pads centred at **x=−3.25/+3.25 mm**, y=0: inner gap 3.0 mm, outer copper span 10.0 mm. Assign pad 1 positive LED_5V_RAW, pad 2 negative GND; preserve a positive silkscreen mark and the can's negative-polarity indication. The PCR 8×12 dimension table gives L=11.9±0.3 mm, maximum 12.2 mm; base 8.3±0.2 mm square and lead-tip span 9.0±0.2 mm. A **10.5×9.0 mm rectangular courtyard** is a proposed 0.25 mm margin around the maximum copper/base envelope, not a manufacturer courtyard requirement. More assembly clearance may be chosen without altering the verified land.

## Model, comparisons and margins

The repeatable script is `tools/loop_compensation_review.py`; default output is ignored `.tools/v2-reference/comp-review/comparison.json`. It explicitly compares both banks and several compensation choices, and runs 32 compensation-value corners. `--search` repeats a coarse search; search rankings alone are not recommendations. Final integration arrays and selected results are published in `COMPENSATION-REVIEW-A0-11.json`.

The plant matches the existing screen: ideal averaged CCM, 15 V/V feedforward, 16 mΩ lumped conduction loss, parallel ceramic/hybrid branches, assumed 2 mΩ ceramic-bank ESR, L=1.848–3.96 µH, and constant ESR versus frequency. The low inductance and ceramic extremes remain sensitivity assumptions, not manufacturer worst-case guarantees. Load impedance retains the baseline screen's 5 V convention even though the target is about 4.8 V.

The finite amplifier correction uses `A/(A+N)`, where `N=1+Zfb/Zin+Zfb/R28`; this includes the bottom feedback resistor in the finite-gain model. A single-pole amplifier with 94 dB DC gain and 6.5 MHz GBW represents the [LM5146-Q1 primary datasheet](https://www.ti.com/lit/ds/symlink/lm5146-q1.pdf) typical values. A 3 MHz amplifier and one-switch-cycle delay are additional pessimistic assumptions, not TI guaranteed bounds. Neither model captures higher amplifier poles, PWM sampling/aliasing, the switch-node waveform, input-network interactions, output-capacitor ESL or actual PCB coupling.

Final extended cases include loads **0/1/5/15 A**: a black matrix can leave the regulator near no load even while enabled. They also include the zero-ESR mathematical limit, 5 mΩ low-ESR sensitivity, 10.5/21 mΩ specified bank reference conditions, and an extra 26.25 mΩ combination sensitivity. The latter combines a 1.25 impedance-ratio allowance with aged ESR; it is deliberately conservative and is not a manufacturer combined lifetime/temperature guarantee.

| Comparison | Minimum phase margin | Crossover range | Minimum gain margin below Nyquist |
|---|---:|---:|---:|
| Old compensation, Panasonic bank, ideal amplifier / half-cycle delay | 6.73° | 5.16–82.52 kHz | Not acceptable |
| Proposed compensation, PCR pair, extended cases, ideal / half-cycle | 63.62° | 5.36–24.69 kHz | 15.33 dB |
| Same, typical 6.5 MHz amplifier / half-cycle | 63.55° | 5.36–24.79 kHz | 14.92 dB |
| Same, assumed 3 MHz amplifier / one cycle | 51.67° | 5.36–24.89 kHz | **3.39 dB** |
| Same, 32 passive corners, 3 MHz / one cycle | **50.42° worst phase** | Maximum 27.59 kHz | **About 2.86 dB in the worst-phase case** |

No proposed-case upward or multiple unity-gain crossings occurred below the modeled upper frequency. The tolerance sensitivity uses R27/R31 ±1%, C28/C29 ±5%, and an explicitly assumed 0.7–1.3 µF effective C27 interval. It is not a complete parts-temperature/aging guarantee. The listed gain margin in the final row is from the worst-phase corner; the machine-readable full corner comparison retains the other corners.

The primary design guidance suggests crossover around fs/10–fs/5 and a 50–70° phase-margin target. At fs≈215.52 kHz, the proposed worst crossover including passive sensitivities is 0.128fs, within that usual upper range, while heavily capacitive cases cross lower. C27's larger value moves its compensator zero down from approximately 1.06 kHz to 106 Hz; lower R31 reduces feedforward high-frequency loss. C28's associated high-frequency pole remains above Nyquist rather than near the datasheet's customary fs/2 placement. The modeled gain can be only about −4 dB near 0.49fs in stressed cases. This is an explicit high-frequency verification/tuning limitation; adequate phase margin at the first crossing alone is insufficient.

## Physical acceptance targets and limits

Use **measured phase margin ≥50°**, preferably 60–70°, and **measured gain margin ≥10 dB** as engineering pilot targets across the intended line/load/temperature range; avoid unexpected secondary crossings. Measure with loop injection on the actual routed PCB, including black/no-load and 15 A operation, then compare load-step droop/overshoot with the actual matrix operating limits and OVP trip. Confirm crossover remains comfortably below fs/5 and review the high-frequency gain, noise and C28 tuning with a switching model and bench measurements. These are proposed validation targets, not completed measurements or a TI certification.

The typical-delay reference meets those analytical targets; the arbitrary one-cycle-delay stress **does not meet the gain-margin target**. Therefore this change is an actionable, sourced improvement for the pilot design, not proof of robust closed-loop performance under every modeled assumption. No waveform, gain/phase, thermal, EMI or physical fault test has been performed by this review. Can-current sharing, capacitor ripple temperature rise, MOSFET/inductor heating, and persistent-fault energy remain pilot qualification work.
