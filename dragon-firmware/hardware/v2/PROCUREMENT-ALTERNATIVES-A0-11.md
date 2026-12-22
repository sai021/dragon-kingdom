# Procurement alternatives — 29 October 2026

Two controlled substitutions have enough reported JLC inventory for the 110-part
pilot allowance. Neither was integrated into the generator or CAD by this review.
The accompanying JSON includes current-design guards, primary URLs and sanitized
inventory responses. JLC catalog availability does not establish PCBWay allocation.

| Reference | Candidate | JLC warehouse / canPresale | LCSC retail |
| --- | --- | --- | --- |
| U4 | TI LM5146QRGYTQ1 / C2876733 | 309 / 174, checked today | 21, checked today; insufficient for 110 |
| LDR1 | JCHL GL5528(10-20) / C10081 | 23,904 / 23,725, checked today | 20,690 on a cached page about two months old |

The [public JLC API](https://jlcpcb.com/api/overseas-pcb-order/v1/smtComponentShopCart/getComponentDetail?componentCode=C2876733)
reports warehouse and canPresale fields separately. No stock was reserved. The
[LCSC controller page](https://www.lcsc.com/product-image/C2876733.html?whichImg=0)
currently has fewer parts than the JLC assembly catalog. PCBWay procurement needs
a traceable sourcing quote; JLC is a viable alternate assembly route if allocation
and all other release conditions are met.

## U4 compatibility review

Compared [LM5145 SNVSAI4B](https://www.ti.com/lit/ds/symlink/lm5145.pdf) with
[LM5146-Q1 SNVSB32B](https://www.ti.com/lit/ds/symlink/lm5146-q1.pdf), including
pin tables, electrical characteristics, source-shunt sensing, compensation and
package drawings. TI marks the exact [QRGYTQ1 orderable part Active](https://www.ti.com/product/LM5146-Q1/part-details/LM5146QRGYTQ1).

The pin assignments match: 1 EN, 2 RT, 3 SS, 4 COMP, 5 FB, 6 AGND, 7 SYNCOUT,
8 SYNCIN, 9 NC, 10 PGOOD, 11 ILIM, 12 PGND, 13 LO, 14 VCC, 15 EP, 16 NC,
17 BST, 18 HO, 19 SW, 20 VIN. Pin 15 connects internally to the isolated thermal
pad; the current custom symbol's PGND label is imprecise, although its intended
PCB grounding is consistent.

The source-shunt comparator limits match: 90–110 uA source current and
−8 to +3.5 mV offset. The reference, feedforward gain, error-amplifier parameters,
oscillator setpoints and hiccup timing also match. Thus no resistor or compensation
change is forced by those parameters; the current analytical checks must still
be rerun for the selected device.

LM5146-Q1 operates to 100 V and 150°C junction, with increased FB bias above
125°C. Its 100 V absolute VIN maximum is below LM5145's 105 V absolute maximum;
do not increase the board's input rating. The existing 20 V operating architecture
does not approach either limit.

Both package drawings recommend 0.6 × 0.25 mm signal lands, 0.5 mm pitch and
1.7 × 2.7 mm thermal land. Check the existing EP2.05×3.05 footprint's actual copper
and mask geometry. RGY0020E/B outline variants appear in the replacement sheet;
their recommended board layouts match. Preserve adequate thermal vias and the
analog-ground connection. Apply MSL 2 factory handling.

Other catalog variants do not solve the current JLC quantity gap:
LM5146RGYR/C3188679 has zero, LM5145QRGYRQ1/C3188678 has 11 canPresale, and
LM5146QRGYRQ1/C1850329 has 20. Selecting QRGYTQ1 is a specific reviewed choice,
not permission to interchange arbitrary family members.

## LDR1 qualification

The [JCHL manufacturer PDF supplied for C10081](https://datasheet.lcsc.com/datasheet/pdf/0ac3d43edf3703d98e2e4a16b4a936c8.pdf?productCode=C10081)
was visually checked. It identifies JCHL and gives body dimensions 5.1 ±0.2 by
4.3 ±0.2 mm, thickness 2.4 mm maximum, 0.5 mm leads and **3.4 mm lead pitch**.
Use a matching footprint or a documented lead-forming process; the existing
Senba 3 mm footprint is not a direct fit.

The GL5528 row specifies 8–20 kohm at 10 lux, dark resistance 1 Mohm, gamma
0.65, 540 nm peak, 90 mW and −30 to 70°C operation. At 3.3 V with the existing
10 kohm lower resistor, that light-resistance range produces about 1.1–1.83 V
at the ADC. It remains electrically suitable for ambient sensing, with calibration
and matrix-light shielding checked on the pilot. Lifecycle is unverified.

This is an explicit manufacturer and dimensional change, supported by its own
datasheet. It preserves the user's GL5528 sensor type while avoiding an assumed
same-marking substitution. Preserve the old Senba selection in design history.
