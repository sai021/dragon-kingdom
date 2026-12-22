# Sourcing review — 29 October 2026

The accompanying `SOURCING-CANDIDATES-A0-11.json` is a delta for engineering
integration, with ten reference/value/footprint/MPN guards and 89 sanitized
public JLC catalog snapshots. It does not modify the design or authorize orders.
No obsolete R55, D6 or removed ADC-divider selection is carried forward.

JLC `stockCount`, `overseasStockCount` and `canPresaleNumber` are retained as
separate reported fields. They are not allocated quantities, LCSC retail stock,
manufacturer lifecycle status, or a PCBWay sourcing quote. Retail evidence is
recorded separately. Several indexed product pages were stale enough to reverse
the apparent availability; use the dated observations rather than old search
snippets.

| Reference | Exact candidate | Evidence and integration consequence |
| --- | --- | --- |
| R20 | TyoHM RMC06032.21%N / C269422 | Same 2.2 ohm 0603, 1%, 100 mW; manufacturer family drawing and ordering syntax checked. JLC reports 16,458 warehouse / 16,022 canPresale. |
| R22 | UNI-ROYAL 0603WAF8660T5E / C23123 | Same 866 ohm 0603, 1%, 100 mW. JLC reports 3,094 / 3,010. The extra 820 + 47 ohm series option is unnecessary. Yageo C185308 also reports 12,636 / 12,623. |
| R24 | UNI-ROYAL 0603WAF2493T5E / C22918 | Existing exact selection; JLC reports 174,586 / 164,663, resolving earlier conflicting indexed quantities for assembly inquiry. |
| R33 | Milliohm HoJLR2512-3W-1mR-1% / C2903470 | 3 W, 1%, standard small electrodes; **250 ppm/°C at 1 milliohm**. JLC reports 182,699 / 179,836. Manufacturer recommended land requires review. |
| R47 | Existing Vishay WSLP25125L000FEA / C844913 | Retail 300; JLC 300 / 244. Keep exact part if the official land is adopted and thermal review passes. |
| L1 | TDK SPM6530T-4R7M / C76857 | Manufacturer status Production; JLC 12,488 / 12,375. Larger 7.1 × 6.5 × 3 mm body; new footprint required. |
| J8 | HCTL PM254-1-03-W-8.5 / C2897385 | Exact right-angle 1 × 3 socket, 2.54 mm pitch; JLC 19,710 / 18,868, THT extended catalog. Manufacturer drawing needs a 1.02 mm hole; reconcile generic 1.0 mm KiCad hole and module pin order. |
| C10/C11 | Samsung CL21A226MAYNNNE / C602037 | Manufacturer Mass Production and exact E packaging listed. Retail 76,480; JLC 160,472 / 101,653. Same nominal 22 uF 25 V X5R 0805; effective capacitance and loop approval are separate. |
| Q4 | Infineon BSC037N08NS5ATMA1 / **C194555** | Manufacturer explicitly maps short BSC037N08NS5 to full OPN, Active and preferred. Retail 6,922; JLC 7,066 / 6,920. Same electrical part and package; replace the unstocked alternate listing C6516247. |

## Manufacturer land checks

- R33: [Milliohm Ho-A8 drawing](https://datasheet.lcsc.com/datasheet/pdf/749b40b0a6de242e019389d2ec03c097.pdf?productCode=C2903470), page 2: pads 2.1 × 4.0 mm, inner gap 4.1 mm, centers 6.2 mm. Kelvin sense from inner edges. Body 6.4 × 3.2 × 0.9 mm. Its 15 W for 5 s qualification is not a general pulse-energy guarantee. Nominal dissipation at 15 A is 0.225 W; TCR and calibration remain relevant.
- R47: [Vishay document 30122, revision 09-Sep-2024](https://www.vishay.com/docs/30122/wslp.pdf), page 2, **5 to 6.9 milliohm row**: pads 2.11 × 3.68 mm, inner gap 3.18 mm, centers 5.29 mm. Component TCR is 110 ppm/°C including terminals; element-only TCR is not the design limit. Check RMS low-side current, fault energy, thermal derating and Kelvin topology. Generic 2512 lands are not assumed equivalent.
- L1: [TDK catalog dated 20260423](https://product.tdk.com/system/files/dam/doc/product/inductor/inductor/smd/catalog/inductor_commercial_power_spm6530_en.pdf), page 3: pads 1.85 × 3.4 mm, inner gap 3.7 mm, centers 5.55 mm. 4.7 uH ±20%, DCR 39.4 milliohm max, typical 6.2 A at 20% inductance reduction, typical 5.6 A at 40°C rise. Check AP63203 peak current and hot behavior before approval. Previous CYA0530 candidate lacks a manufacturer recommended land and its linked supplier identification differs from its SHOU HAN listing; it is not preferred.
- J8: [HCTL drawing](https://datasheet.lcsc.com/datasheet/pdf/257354a5e367715fc15840c0c48ae88f.pdf?productCode=C2897385) shows 1.02 mm holes, 2.54 mm pitch, 2.50 mm body height, 8.5 mm socket depth and 3.20 mm solder tails. Physical module header fit and pin order remain pilot checks.

## Alternatives and remaining supply gaps

Bourns CRE2512-FZ-R005E-3 / C840612 is a documented R47 alternative: retail
528, JLC 701 / 613. Its official recommended lands differ from the Vishay part.
Milliohm LR2512D-3W-5mR-1% / C500739 has stock but LCSC explicitly labels it
Discontinued; avoid making it the preferred production part.

TPS26630RGER / C1850276 is Active at TI, but the exact JLC snapshot is zero in
all three quantity fields. LCSC retail and TI also show out of stock; public
DigiKey and Mouser pages show zero. This input architecture cannot be called
procurement-ready for 110 parts without another traceable source or a revised
design. It remains a proposal, not an integrated selection in this report.

U4 LM5145RGYR / C485912 and LDR1 Senba GL5528 / C125627 currently show zero on
both the fresh LCSC retail image pages and JLC catalog. The old retail stock
snippets conflict with those current pages. LM5145RGYT / C2650259 is the same
TI device/package in smaller reel packaging, but JLC is also zero; its old
retail 120 count is not current allocation. DigiKey's indexed exact RGYR count
of 1,517 can support a PCBWay procurement inquiry, not a purchase claim.
Do not substitute another manufacturer's GL5528 solely by marking.

C28, C29 and C31–C37 need the capacitor review: the first has zero JLC stock;
the others have warehouse stock but zero canPresale. This does not prove that
PCBWay cannot procure them. Lifecycle and factory allocation remain distinct.

Mini-Fit harness mates now have exact candidates: housing Molex 39012040 /
C277696; reel contact 39000038 / C164166, or loose contact 39000039 / C500875.
The Molex page explicitly identifies the packaging relationship. Eight contacts
per board require 880 with the stated allowance; current JLC catalog quantities
cover that nominal count. Factory crimp tooling, wire size, simultaneous-contact
derating and the complete harness drawing remain necessary.
