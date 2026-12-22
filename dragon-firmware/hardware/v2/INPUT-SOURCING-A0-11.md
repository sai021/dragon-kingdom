# Input and fast-cutoff sourcing delta — A0-11

Checked 2026-10-29. This is an integration proposal, not an order release.
`INPUT-SOURCING-STOCK-A0-11.json` contains sanitized, timestamped public JLC
assembly inventory responses. JLC `canPresaleNumber` and `stockCount` are
different fields; neither is a reservation or a PCBWay procurement promise.
LCSC retail and authorized distributor inventory are separate channels.

## Stocked resistor and regulator selections

| Intended use | Manufacturer / exact MPN | LCSC | JLC available | Rating / integration condition |
|---|---|---|---:|---|
| Recomputed OVP divider | Yageo RC0603FR-07178KL | C185366 | 4,708 | 178 kΩ, 1%, 0603, 0.1 W, 100 ppm/°C, 75 V; recompute thresholds for 178 kΩ |
| TPS26631 ILIM | UNI-ROYAL 0603WAD3321T5E | C407591 | 4,225 | 3.32 kΩ, 0.5%, 0603, 0.1 W, 100 ppm/°C; use D tolerance, not F |
| R7/R8 parallel discharge pair | Yageo RC1206FR-073KL | C132648 | 234,865 | Each 3 kΩ, 1%, 1206, 0.25 W at 70°C; parallel gives 1.5 kΩ, 0.5 W before temperature derating |
| Proposed fast-driver supply | TI TLV76050DBZR | C2867465 | 9,736 | 5 V fixed, 100 mA, 30 V input, SOT-23; circuit and heat review belongs to OVP review |
| Proposed bulk-capacitor pair | Nichicon PCR1V221MCL1GS | C6949282 | 358 | Sufficient for 220 pieces; exact electrical/land validation belongs to compensation review |

Primary resistor evidence:

- [Yageo exact 178 kΩ specification](https://yageogroup.com/component-documentation/download/specsheet/RC0603FR-07178KL).
- [Yageo exact 3 kΩ specification](https://yageogroup.com/component-documentation/download/specsheet/RC1206FR-073KL): 3.1 × 1.6 × 0.55 mm body, 0.25 W at 70°C, ±100 ppm/°C, −55…155°C, 200 V working-voltage ceiling. Actual working voltage is additionally limited by power.
- [UNI-ROYAL family specification / decoder](https://datasheet.lcsc.com/datasheet/pdf/0a975aaa49b7c97f38a963127be4a823.pdf?productCode=C23253); exact commercial identity and public assembly stock are in the timestamped API record for C407591.
- [TI TLV760 primary datasheet](https://www.ti.com/lit/ds/symlink/tlv760.pdf).

The parallel 3 kΩ option needs two 1206 placements and 220 parts for 100 boards
plus 10% spare allowance. At 20 V each dissipates 0.133 W; use the actual
maximum voltage and board temperature in the final screen. The original
Yageo RC2010FK-071K5L / C137063 had only 5 JLC available in this review and
does not meet the 110-piece requirement through that channel.

## LTC7001: preserve industrial grade through external procurement

No checked LCSC/JLC industrial-or-higher SKU independently supplies 110 pieces:

| Exact MPN | LCSC | JLC stock | JLC available |
|---|---|---:|---:|
| LTC7001IMSE#PBF | C581062 | 55 | 35 |
| LTC7001IMSE#TRPBF | C690094 | 10 | 9 |
| LTC7001HMSE#PBF | C581061 | 0 | 0 |
| LTC7001HMSE#TRPBF | C690093 | 0 | 0 |
| LTC7001JMSE#TRPBF | C3655320 | 4 | 4 |
| LTC7001EMSE#TRPBF | C690092 | 71 | 45 |

The E grade also fails the single-SKU quantity target. Its temperature
guarantees differ from I grade; do not silently substitute merely because
the ordering table lists the same operating range.

The [direct DigiKey LTC7001IMSE#PBF page](https://www.digikey.com/en/products/detail/analog-devices-inc/LTC7001IMSE-PBF/7363804)
reported **2,705 in stock** in a fresh page fetch on 2026-10-29. This is a
credible authorized-distributor route for PCBWay to quote 110 industrial-grade
parts. It is not LCSC retail stock or JLC assembly stock, and allocation must
be reconfirmed when obtaining the assembly quote. Earlier indexed regional
pages disagree, so prefer the fresh exact-product quote over cached snippets.

[ADI's primary product page](https://www.analog.com/en/products/ltc7001.html)
lists these models as PRODUCTION. The
[primary Rev. G datasheet](https://www.analog.com/media/en/technical-documentation/data-sheets/ltc7001.pdf)
defines package, pin mapping and grade guarantees. LTC7000 is not a footprint
substitution: its 16-lead package and circuit must be reviewed separately.
Checked LTC7000IMSE#PBF / C581060 and LTC7000IMSE#TRPBF / C690081 had only
6 and 78 JLC available respectively, so that redesign does not resolve the
single-SKU quantity requirement through checked JLC stock.

## Panasonic package confirmation

[Panasonic's exact EEHZA1H470P product page](https://industrial.panasonic.com/ww/products/pt/hybrid-aluminum/models/EEHZA1H470P)
confirms 47 µF, 50 V, Ø8 × 10.2 mm, 30 mΩ at 100 kHz, 1.8 A ripple at
100 kHz and −55…105°C. The exact body size is confirmed; use the manufacturer's
land drawing, rather than body size alone, when accepting the local Size F
land. Compensation review may supersede this capacitor with the Nichicon pair.

## Targeted final OVP divider and gate bleed check

Fresh 2026-10-29 checks, retained in the stock snapshot JSON:

| Candidate | Exact manufacturer MPN / LCSC | JLC stock / available | Constraint |
|---|---|---:|---|
| Exact requested R55 | Yageo RT0603BRD0731K2L / C861319 | 0 / 0 | 31.2 kΩ, 0.1%, 25 ppm/°C, 0603, 0.1 W; LCSC retail also zero in fresh product-image page |
| Same value, larger footprint | Yageo RT0805BRD0731K2L / C865399 | 4,369 / 4,281 | 31.2 kΩ, 0.1%, 25 ppm/°C, 0805, 0.125 W, 150 V; requires explicit 0805 land change |
| Value-change fallback | Yageo RT0603BRD0731K6L / C705766 | 3,310 / 2,478 | 31.6 kΩ, 0.1%, 25 ppm/°C, 0603, 0.1 W; do not substitute without recalculating trip voltage/corners |
| Q7 gate bleed | UNI-ROYAL 0603WAF2204T5E / C22938 | 208,001 / 183,033 | 2.2 MΩ, 1%, 100 ppm/°C, 0603, 0.1 W, 75 V; fresh LCSC retail 162,400 separately |

An external procurement route also preserves the **exact 0603 R55**: the
[direct DigiKey RT0603BRD0731K2L page](https://www.digikey.com/en/products/detail/yageo/RT0603BRD0731K2L/5927925)
reported **2,460 in stock** in a fresh fetch. This channel can be quoted
alongside the industrial LTC7001 for PCBWay, and needs no nominal-value or
footprint change. Allocation remains subject to an actual supplier quote.

Primary evidence:
[Yageo RT family V17](https://yageogroup.com/content/datasheet/asset/file/PYU-RT_1-TO-0-01_ROHS_L),
pages 2, 4–6, defines B = 0.1%, D = 25 ppm/°C, body sizes and voltage/power
ratings. The RT0805 body is 2.0 × 1.25 × 0.50 mm nominal, while RT0603 is
1.6 × 0.8 × 0.45 mm nominal. The
[exact 31.6 kΩ primary specification](https://www.yageogroup.com/component-documentation/download/specsheet/RT0603BRD0731K6L)
independently confirms its ratings. Exact commercial identities:
[C861319](https://www.lcsc.com/product-detail/C861319.html),
[C865399](https://www.lcsc.com/product-detail/C865399.html),
[C705766](https://www.lcsc.com/product-detail/C705766.html),
[C22938](https://www.lcsc.com/product-detail/C22938.html).

**No value or footprint substitution has been applied by this review.** The
root integration should choose the exact 0603 through external procurement
or the stocked 0805 same-value part; the 31.6 kΩ option is only a fallback.
