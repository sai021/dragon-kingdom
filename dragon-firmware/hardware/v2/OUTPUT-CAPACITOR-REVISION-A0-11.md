# Raw output capacitor revision A0-11 — 29 October 2026

Recommend **C31–C37: seven Samsung CL32B106KBJNNNE/C138687, 10 µF 50 V X7R 1210**, and **C38 plus new C57: two Panasonic EEHZK1V221UP/C454287, 220 µF 35 V hybrids**. This removes the existing raw-bank 10 V rating limitation under a persistent Q3 short. It does not replace fast LED isolation or demonstrate that inductive overshoot stays below 35 V.

No shared CAD was edited. The companion `OUTPUT-CAPACITOR-REVISION-A0-11.json` records numerical inputs, exact identities, lands, sourcing evidence and model limitations for integration. C57 is the reference reserved by the parent for the second can; confirm the active generator has not allocated it before editing.

## Ratings, sourcing and lifecycle

Samsung's [exact primary page](https://product.samsungsem.com/mlcc/CL32B106KBJNNN.do) identifies the existing C9 part as Mass Production. Reuse its existing 1210 land and exact sourcing identity; tolerance is ±10%. At 4.8 V, the primary 25°C/1 kHz/1 Vrms bias curve gives **9.443015 µF each, 66.101104 µF for seven**. Thus nominal bulk plus typical ceramic capacitance is **506.101104 µF**. The 1 Vrms curve is not a small-signal guarantee: Samsung's separate zero-DC AC-excitation curve is already 11.147% below nominal at 0.01 Vrms. Multiplying independent AC, DC and temperature curves is an engineering sensitivity assumption, not a guaranteed combined characteristic. Keep that uncertainty visible in the new loop screen.

Panasonic's [current primary ZKU sheet](https://industrial.panasonic.com/cdbs/www-data/pdf/RDD0000/RDD0000C1248.pdf), dated 1 September 2025, confirms the exact standard size-F part: 220 µF ±20%, 35 V, 2 Arms at 125°C/100 kHz, **27 mΩ maximum initial ESR at 20°C/100 kHz**, and 4000 h endurance at 125°C. The current [manufacturer product page](https://industrial.panasonic.com/ww/products/pt/hybrid-aluminum/models/EEHZK1V221UP) lists it; no explicit lifecycle code equivalent to Samsung's Mass Production was retrieved. Treat it as currently catalogued, not as a guaranteed future supply commitment.

The [LCSC hybrid listing](https://www.lcsc.com/product-detail/C454287.html) indexed 997 pieces; the [Samsung listing](https://www.lcsc.com/product-detail/C138687.html) had recent indexed counts 24,989 and 40,976. Live pages were reopened on 29 October: identities are confirmed, but quantities were not exposed in the extracted live pages. These indexed counts are **not allocated inventory**. A 100-board batch needs 200 hybrids and 700 output MLCCs, plus C9 and any other shared-SKU uses and attrition. PCBWay/JLC assembly stock and approved procurement remain separate checks; no assembly availability is claimed here.

## Exact can land and polarity

The [manufacturer mounting specification](https://industrial.panasonic.com/cdbs/www-data/pdf/RDD0000/DMD0000COL4.pdf), 30 January 2026, page 2, was visually checked. Use the **standard** size-F land, not the vibration-proof version:

- Two rectangular lands, **4.0 × 2.0 mm**, centres **x = −3.55/+3.55 mm**, y = 0, for a horizontal-terminal orientation.
- Inner copper gap 3.1 mm; total outer copper span 11.1 mm.
- Assign pad 1 to positive LED_5V_RAW and pad 2 to negative GND, with an explicit positive silk mark. The black can stripe marks **negative**, unlike many tantalum body markings.
- Standard body is diameter 8 mm; base 8.3 ±0.2 mm square; body length 10.2 ±0.3 mm, maximum 10.5 mm. Courtyard must contain the 11.1 mm land span and maximum base plus assembly allowance.

The generic KiCad `CP_Elec_8x10.5` is described for a Vishay package and is not automatically this manufacturer land. A local exact Panasonic standard-F footprint is the reviewable choice. The manufacturer CAD ZIP (`DS_Alumi_F.zip`) contains a STEP body, not a PCB land. Both cans should have short, reasonably symmetric power/ground connections so current sharing is not dominated by unequal traces.

## Initial, temperature and aging cases

The values below are for the **two-can bank**. ESR combination assumes both components individually meet the stated limit and connect directly in parallel; trace impedance remains additional.

| Case | Bulk capacitance | Bank ESR |
|---|---:|---:|
| Nominal | 440 µF | No guaranteed nominal ESR |
| Initial ±20% | 352–528 µF | ≤13.5 mΩ at 20°C/100 kHz |
| Initial tolerance plus specified endurance change | **246.4–686.4 µF** | ≤27 mΩ at 20°C/100 kHz after endurance |
| Specified −40°C after-endurance ESR | Same lifetime sensitivity range; temperature adds another effect | **≤200 mΩ at −40°C/100 kHz** |

The lifetime capacitance interval compounds ±20% initial tolerance with the specified ±30% change relative to each initial value. It is not an all-frequency, all-temperature capacitance guarantee. Endurance ESR is at most twice the initial limit; the separate cold/endurance specification for size F is **0.4 Ω per can**, not 0.4 mΩ. Neither bound is a global ESR limit at every operating temperature and frequency.

The primary [Characteristic Viewer](https://util01.industrial.panasonic.com/ww/utilities/ds/chr-vw/EEHZK1V221UP) provides numerical typical frequency and temperature curves, cached in `.tools/v2-reference/output-cap-review/panasonic-EEHZK1V221UP-curves.json`. Its frequency ESR is 18.878 mΩ per can at 100 kHz and 17.231 mΩ at 215.517 kHz. The separate temperature graph gives 16.362 mΩ at 20°C and 19.339 mΩ at 125°C, but its retrieved metadata does **not** identify measurement frequency. Do not substitute that temperature graph for a guaranteed hot-ESR limit or claim it is the same 100 kHz trace.

The frequency equivalent-capacitance plot diverges near self-resonance: its approximately 2422 µF at 215.5 kHz is **not additional stored capacitance**. Use the complex impedance or a fitted RLC model at switching harmonics; do not insert that apparent capacitance into the low-frequency loop plant.

## Required loop and ripple update

Run the new bulk cases 246.4/352/440/528/686.4 µF and the specified initial/endurance/cold ESR cases above. Add the primary typical frequency impedance as a distinct reference case. Keep ceramic curve/tolerance/temperature/aging uncertainties explicit. The new lifetime upper corner is substantially beyond the previous approximately 593 µF total upper assumption; merely observing that 506 µF nominal falls within the old sweep does not validate compensation.

For a reproducible current-division sensitivity, the cached `ripple_division_ASSUMED_model.json` uses an asymmetric triangular 9.565 A peak-to-peak ripple, duty 4.8/21, 215.517 kHz and 200 harmonics. Each harmonic RMS is `ΔI*abs(sin(pi*n*D))/(sqrt(2)*pi²*n²*D*(1-D))`. Calculate branch current with the **complex** impedance divider, then sum harmonic powers. A simplified lumped bank of 66.101 µF ceramic, an assumed 2 mΩ ceramic-bank ESR, and 440 µF/13.5 mΩ hybrid bank gives total ripple 2.761 Arms, hybrid-bank ripple 1.484 Arms, and **0.742 Arms per can assuming equal sharing**. With the lifetime/cold 246.4 µF/200 mΩ bank, ceramics carry approximately 2.728 Arms and the cans approximately 0.073 Arms each.

Those current results omit ESL, PCB parasitics and frequency-dependent material behavior and are not thermal qualification. Two 2 A ratings do not establish a guaranteed 4 A system rating if current sharing is unverified. The original 2 mΩ ceramic ESR is an assumption; it is not a measured bank value. Manufacturer MLCC ripple/temperature-rise data and the routed thermal paths still need review. The figures demonstrate that current is divided by impedance, not nominal capacitance ratio.

## Alternative retained for procurement flexibility

Nichicon **PCR1V221MCL1GS/C6949282** is a definite single-can 220 µF/35 V alternative: [primary exact part](https://www.nichicon.com/en-us/part/pcr1v221mcl1gs/774/) says Mass Production, 3.3 Arms high-frequency ripple, 21 mΩ at 20°C/100 kHz, 8 × 12 mm, and 4000 h. Indexed LCSC language variants disagreed between 1 and 401 pieces. It needs its own land and a new loop-bank choice; it is not a silent drop-in for the recommended two-can configuration. The Panasonic pair is the selected integration proposal because its exact lands and sufficient indexed batch quantity are established, with the stock limitation stated above.

Before order release: regenerate CAD/ERC/DRC and loop/fault/ripple screens, verify BOM allocation, qualify can-current balance and temperatures, and retain the independent fast OVP/cutoff work. The higher raw-bank voltage ratings solve one identified component-rating deficiency; they do not certify the complete fault response.
