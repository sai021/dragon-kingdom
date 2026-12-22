# Capacitor review A0-11 — 29 October 2026

This is a component evidence review, not electrical or thermal sign-off. No CAD or generator was edited. Manufacturer numerical curves have now replaced the need to guess nominal DC-bias loss, but these **typical** curves do not establish guaranteed minimum capacitance or maximum hot ESR.

## Proposed actions

- Replace C10/C11 Samsung CL21A226MAQNNNE/C45783 (manufacturer NRND) with manufacturer-recommended CL21A226MAYNNNE/C602037, same 0805, 22 µF, 25 V, X5R, ±20%. The new part has slightly greater bias loss. [Current original](https://product.samsungsem.com/mlcc/CL21A226MAQNNN.do), [replacement](https://product.samsungsem.com/mlcc/CL21A226MAYNNN.do), [exact LCSC identity](https://www.lcsc.com/product-detail/C602037.html). Replacement is Mass Production; actual procurement and assembler allocation remain separate checks.
- Enlarge C24 to 1210 and reuse C86052/GRM32ER71H475KA88L, 4.7 µF 50 V X7R ±10%. Existing 2.2 µF 16 V 0603 C77183 has only about 0.815 µF typical at 7.5 V and small AC excitation. The selected 4.7 µF has much stronger biased margin. TI LM5145 §8.3.3 recommends nominal 1–5 µF ceramic for VCC stability; this is not a stated ≥2.2 µF requirement. [TI datasheet](https://www.ti.com/lit/ds/symlink/lm5145.pdf).
- Keep output capacitance and ESR as unresolved validation inputs: run the measured-model cases below, retaining the old wider sweep as an explicitly arbitrary sensitivity sweep. Do not relabel either sweep as a guaranteed tolerance envelope.
- Review AP63203 C9 input-bank size: its selected nominal 10 µF is approximately 5 µF typical at 21 V. Doubling it gives only 10.085 µF typical before tolerance, temperature and aging; adding capacitance requires a quantitative transient/ripple calculation, not rounding nominal labels.

## Primary Murata curves

Source is [Murata SimSurfing](https://ds.murata.com/simsurfing/mlcc.html), exact base part numbers without packaging suffix. Numerical results came from the same public characteristics service used by that page, not digitisation of a seller image. Capacitance values below are µF **per component**; interpolation is linear between returned voltage points. Zero-error API responses were checked. 0.1 Vrms was rejected for these parts and is not a valid data case.

| Part / operating point | −40°C, 0.01 Vrms | 25°C, 0.01 Vrms | 85°C, 0.01 Vrms | 105°C, 0.01 Vrms |
|---|---:|---:|---:|---:|
| GRM32ER71H475KA88, 21 V, C15–C20 | 3.363684 | 3.472813 | 3.119959 | 2.929530 |
| GRM32ER71A476KE15, 4.8 V, C31–C37 | 20.087494 | 25.741885 | 26.894705 | 26.116724 |
| GRM188R61C225KE15, 7.5 V, old C24 | 0.664755 | 0.814994 | 0.835265 | out of X5R range |
| GRM32ER71H475KA88, 7.5 V, proposed C24 | 4.235889 | 4.448428 | 4.206000 | 4.077234 |
| Same proposed C24, 8 V | 4.218061 | 4.426765 | 4.185165 | 4.051234 |

At the nominal manufacturer measurement excitation, 25°C: C15–C20 each at 1 Vrms are 3.751562/3.647008/3.542207 µF at 19/20/21 V. C31–C37 each at 0.5 Vrms are 29.845941 µF at 4.8 V; −40/85/105°C cases at that excitation are 30.050731/25.820472/24.324078 µF. Excitation affects the answer: use the 0.01 Vrms cases for small-signal sensitivity, not the larger test voltage solely because it is the rated-capacitance measurement condition.

Six input caps at 21 V/25°C/small AC total 20.836877 µF; at 105°C, 17.577179 µF typical. Seven output caps at 4.8 V/25°C/small AC total 180.193192 µF; at −40°C, 140.612458 µF typical. The present `7*47*.35` lower assumption is 115.15 µF; it is lower than these sampled typical points, but that does **not** prove it covers production spread, aging or operating conditions.

Concrete `loop_screen.py` cases: ceramic-bank values 140.612458, 180.193192, 188.262937, 182.817065 µF for −40/25/85/105°C small AC; optionally include 210.355116, 208.921584, 180.743306, 170.268548 µF at 0.5 Vrms as excitation sensitivity. Initial ±10% scaling can be reported as a separate engineering sensitivity assumption, not guaranteed combined DC-bias/temp tolerance. Sampling four temperatures does not bound the continuous temperature domain. Neither a minimum lifetime capacitance nor ceramic ESR/ESL at operating frequency has been established.

For C24, the existing 10 µF 25 V Samsung C15850 candidate gives 3.210984 µF typical at 7.5 V, but nominal 10 µF exceeds TI's nominal 1–5 µF recommendation. Reusing 4.7 µF avoids that issue. Even nominal 4.7 µF +10% is 5.17 µF; do not reinterpret a nominal application recommendation as an exact guaranteed effective-capacitance limit.

## AP63203 local input and output banks

[Samsung C9 CL32B106KBJNNN](https://product.samsungsem.com/mlcc/CL32B106KBJNNN.do) is Mass Production. Its 25°C bias curve returns 5.497273/5.265151/5.042489 µF at 19/20/21 V. [AP63203 datasheet](https://www.diodes.com/assets/Datasheets/AP63200-AP63201-AP63203-AP63205.pdf), input capacitor selection, recommends ceramic above 10 µF for most applications and requires an appropriate RMS-current rating. This recommendation is not an explicit universal 10 µF effective stability minimum.

At 3.3 V/25°C/120 Hz/0.5 Vrms, old C10/C11 are each 14.896248 µF typical, proposed replacement each 13.857054 µF; total new local bank 27.714108 µF. Its ±20% sensitivity is 22.171287–33.256930 µF, **not** a guaranteed in-circuit bound. [C13/C45 CL21A106KAYNNN](https://product.samsungsem.com/mlcc/CL21A106KAYNNN.do) is Mass Production and gives 6.954605 µF typical at 3.3 V each. Their contribution depends on layout/interconnect and cannot automatically be counted as local high-frequency output capacitance. Diodes recommends nominal ceramic 22–68 µF for most applications and sizes capacitance further from load-transient demand. No stable transient conclusion follows merely from being inside this nominal range.

## C38 polymer ripple and ESR

The [current manufacturer part sheet](https://search.kemet.com/download/specsheet/T520D227M010ATE018), generated 28 October 2026, specifies 220 µF ±20%, 10 V at 105°C, 2000 h at 105°C, ESR 18 mΩ at 100 kHz/25°C, and ripple 3.5 Arms at 100 kHz/45°C, 2.45 Arms at 85°C, **0.875 Arms at 105°C**. An older 2016 sheet's 105°C value must not override the current sheet. The 176–264 µF initial range is supported; lifetime change is additional.

Visually inspected simulation pages 2–3: room-temperature frequency ESR and bias-capacitance plots are present; no hot-ESR numeric limit or temperature curve is provided. Page 4 says simulations are typical, manufacturing ESR variation unspecified, and thermal capability depends on the PCB thermal path. Accordingly the present 10–25 mΩ sweep has no demonstrated manufacturer basis for hot or cold extrema. Add an 18 mΩ/25°C/100 kHz reference case; preserve wider sweeps only as assumptions. Frequency variation also means an exact 100 kHz value is not a universal ESR at loop crossover or switching frequency. A numerical guaranteed hot-ESR bound is **not available from this retrieved evidence**.

As a stress check only, a 9.565 A peak-to-peak triangular inductor ripple is 2.761 Arms total output-capacitor current, exceeding C38's 85°C/105°C ratings if entirely carried by C38. Parallel ceramics should carry a substantial fraction, but that fraction must be computed using frequency-dependent impedances and actual layout; it is not legitimate to assign total current by nominal capacitance ratio. Input-bank RMS at 15 A, ideal duty 4.8/20 is 6.406 Arms total before ripple correction; equal sharing between six components is an unverified layout assumption. Murata effective-capacitance curves do not certify those components' ripple thermal capability.

## Reproduction and remaining evidence

Ignored downloads are in `.tools/v2-reference/cap-review/`: `*-bias.json`, `*-ac.json`, `murata-bias-temp-ac-summary.json`, Samsung HTML and parsed `*.curves.json`, and `kemet.pdf` plus page renders. These are reproducible source snapshots, not published manufacturer guarantees.

Murata GET endpoint: `https://ds.murata.com/simserve/characteristics`. URL-encode `ReqType=Characteristics`, `ReqChara` as the JSON array below, plus `callback=nothing`. Batch only a few requests per URL to avoid HTTP414. Read `JsonCharaData[*].charadata[*].data`, whose point format is `[[voltage],[capacitance_uF]]`; assert `error==""`, `y_unit=="F"`, `y_subunit=="u"`. Parameter changes can return error records, which must never silently become zero or use a stale curve.

```json
[{"partnumber":"GRM32ER71A476KE15","chara_type":"c_dcbias_capacitance","parameter":{"tc":"25","ac":"0.01"},"WorkInfo":{"color":"#000000"}}]
```

For Samsung, fetch the exact manufacturer `.do` product URL and JSON-decode the JavaScript `var datasheetData = [...]`; select `graphType == "DCBias"`, then `selectPartsList[0].chartList[0].data`. These are percentage change values; compute `C_nominal*(1+DeltaC/100)`. Retain `dsDcFre`, `dsDcSign`, and `degC` test conditions with the result. Standard packaging suffix E does not select a different electrical curve.

Release still needs a temperature/lifetime capacitance policy, chosen operating temperature ceiling, thermal/ripple validation, frequency-aware models, load-step and loop validation on the routed board, and assembler-allocated stock. This report provides definite substitutions and typical numerical cases; it does not invent missing guaranteed corners.
