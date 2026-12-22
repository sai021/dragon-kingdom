# A0-12 compact interfaces and proposed logic-inductor land

Independent review, 30 October 2026. Scope: the 60 × 50 mm / 45 W redesign,
manufacturer interface lands, native KiCad orientation, and sourcing identities.
This does not approve routing, heat rise, fault survival, or manufacture.
The shared generator and sourcing database were not edited by this review.

## Result

The genuine JST GH side-entry footprints agree with JST's reference land
dimensions. Keep their signal numbering and all mechanical-anchor copper,
paste and mask. Clearing only the two `MP` pad numbers in controlled local
copies is appropriate: these anchors have no circuit function and are absent
from the 1×N connector symbol. They remain floating mechanical solder pads.
Do not merge them with signal pins or assign a supply net to satisfy a check.

The smaller TDK candidate now has a dedicated generated land,
`Local:TDK_VLS5045EX_H_Fillet`. **Retain the existing SPM6530T-4R7M for the
initial compact circuit** unless the electrical reviewer closes the hot
saturation/fault-overshoot bound for VLS5045EX-4R7M-H. A correct land does not
close that electrical question.

## JST GH native land and orientation

Primary: [JST GH catalogue, page 2](https://www.jst-mfg.com/product/pdf/eng/eGH.pdf).
The PCB land view is explicitly from the connector mounting surface; the
side-entry No.1 circuit is at the left. The cached primary page was rendered
and visually inspected. Side-entry signal width 0.6, pitch 1.25, mechanical
pad 1.0 × 2.7 mm match the native KiCad 10 footprints.

All three native footprints have signal lands 0.6 × 1.7 mm at y = −1.85;
the two mechanical lands are 1.0 × 2.7 mm at y = +1.35. Their signal/anchor
end-to-end span is 5.4 mm, matching the reference drawing. The native reference
marker and pad 1 remain on the negative-x end at zero rotation.

| Interface | Exact board header / LCSC | Native footprint suffix | Anchor x centres | Courtyard bounding box, including stroke |
|---|---|---|---|---|
| MIC, 6 pin | SM06B-GHS-TB(LF)(SN), C133065 | JST_GH_SM06B-GHS-TB_1x06-1MP_P1.25mm_Horizontal | ±4.975 | 12.01 × 6.45 mm |
| NFC, 8 pin | SM08B-GHS-TB(LF)(SN), C265111 | JST_GH_SM08B-GHS-TB_1x08-1MP_P1.25mm_Horizontal | ±6.225 | 14.51 × 6.45 mm |
| TOUCH, 3 pin | SM03B-GHS-TB(LF)(SN), C514175 | JST_GH_SM03B-GHS-TB_1x03-1MP_P1.25mm_Horizontal | ±3.100 | 8.25 × 6.45 mm |

Library prefix is `Connector_JST:` before controlled local copying.
KiCad's actual `SetOrientationDegrees` transform was checked rather than
assuming a screen-coordinate rotation convention:

| Top-side KiCad rotation | Mating mouth / cable direction | Pin-1 end |
|---|---|---|
| 0° | +y / south | west |
| +90° | +x / east | south |
| 180° | −y / north | east |
| 270° | −x / west | north |

Place the mating mouth toward the intended edge and keep room beyond the
courtyard for plug insertion, latch release and wire bending. The catalogue's
assembled side-entry envelope is about 7.15 mm deep and 4.35 mm high. The
courtyard describes PCB assembly clearance, not the complete cable service
envelope. The exact module-end pin order must be in the factory harness
drawing; visual wire order is not proof of electrical polarity.

Mates: GHR-06V-S/C22465348, GHR-08V-S/C485357, GHR-03V-S/C160417.
Use SSHL-002T-P0.2/C189897 terminals with compatible AWG30–26 wire/insulation;
JST explicitly excludes SSHL-003 from GH. The 1 A family rating is specified
with AWG26. The 3-pin housing's small JLC quantity is a harness procurement
issue; independent distributor sourcing was captured in COMPACT-SOURCING.
Do not confuse C485359 (10 pin) with the 3-pin housing.

## Proposed TDK logic land and electrical decision

Primary: [TDK automotive VLS5045EX-H catalogue](https://product.tdk.com/en/system/files?file=dam/doc/product/inductor/inductor/smd/catalog/inductor_automotive_power_vls5045ex-h_en.pdf),
page 3; [exact part page](https://product.tdk.com/en/search/inductor/inductor/smd/info?part_no=VLS5045EX-4R7M-H).
The manufacturer primary text confirms the fillet-required A = 2 mm option,
4 mm transverse pad size and 2.1 mm gap. Its 2024/2025 indexed revisions
agree on these dimensions. Direct PDF downloads returned HTTP403 during
this review; the primary browser extraction was available. No downloaded
manufacturer CAD model or new visual PDF-render claim is made for this land.

`tools/make_compact_logic_footprint.py` generates only
`source-footprints/TDK_VLS5045EX_H_Fillet.kicad_mod`. Pads 1 and 2 are nonpolar,
left/right, at (−2.05, 0)/(+2.05, 0), each 2 × 4 mm on F.Cu/F.Paste/F.Mask.
Nominal body is 5.3 × 5.0; maximum body is 5.6 × 5.3; height 4.5 mm maximum.
The 6.6 × 5.8 mm courtyard centreline gives 0.25 mm to maximum body/copper;
including the 0.05 mm stroke its bounds are 6.65 × 5.85 mm.
The different commercial non-H VLS5045EX land is not interchangeable.
TDK document rights and notices remain TDK's; this is an independent
transcription of dimensional facts.

The native KiCad parser loaded the generated file successfully. Executed
checks covered pad count/numbers, locations, sizes, copper/paste/mask layers,
2.1 mm inner gap, and courtyard containment of maximum body/copper.

AP63203 is a **2 A** regulator, not 3 A. Its primary
[datasheet](https://www.diodes.com/assets/Datasheets/AP63200-AP63201-AP63203-AP63205.pdf)
lists high-side peak current-limit maximum 3.1 A and low-side valley maximum
3.9 A. The converter's normal ~1 A load does not require a 3 A continuous
inductor rating, but the fault boundary must include current-limit dynamics.
The VLS candidate's 4.4 A saturation criterion is a 30% inductance decrease,
not an absolute current rating. A guaranteed hot minimum and current-limit
overshoot bound were not obtained. A valley-limit value is not a peak-current
ceiling. Therefore no guaranteed fault margin is claimed from 4.4 > 3.9.

Existing SPM6530T-4R7M/C76857 has substantially greater nominal bias margin
(6.2 A typical at 20% L decrease, per existing primary sourcing record).
Retaining it costs some footprint area but avoids making the compact draft
depend on an unresolved smaller-inductor qualification. This also remains
subject to actual board validation; typical component values are not full
temperature fault guarantees.

## Exact sourcing-map audit

COMPACT-SOURCING-A0-12.json is a proposal/inventory file, not the active BOM.
At review start, design-data.json still represented the earlier LM5146
architecture while the parent prepared the compact generator. Do not use
that old generated BOM to infer that a compact component was integrated.

| Function | Exact selection to carry into the compact BOM | Source mapping |
|---|---|---|
| Buck feedback top, preferred | Yageo RT0603BRD0768K1L, 68.1 kΩ 0.1%, 25 ppm, 0603 | C861521; nominal output 4.686 V with 10 kΩ bottom |
| Feedback bottom | Yageo RT0603BRD0710KL, 10 kΩ 0.1%, 25 ppm, 0603 | C95204 |
| 500 kHz mode | UNI-ROYAL 0603WAF3012T5E, 30.1 kΩ 1%, 0603 | C23000 |
| Feedforward capacitor | Samsung CL10C151JB8NNNC, 150 pF 50 V C0G 5%, 0603 | C37298 |
| Input/output MLCC bank | Samsung CL32B106KBJNNNE, 10 µF 50 V X7R, 1210 | C138687; circuit reviewer selects count/effective C |
| Bootstrap/HF bypass | Yageo CC0603KRX7R9BB104, 100 nF 50 V X7R, 0603 | C14663 |
| Soft start | Samsung CL10B473KB8NNNC, 47 nF 50 V, 0603 | C1622 |
| Main buck inductor | Coilcraft XAL7070-332MEC, 3.3 µH | C3911435; native XAL7070 land requires exact geometry review |

The historical 69.8 kΩ **1%** C23098 proposal is explicitly `SUPERSEDED` in
the sourcing JSON. It must not silently win a lookup by the older
`feedback_top` key. The 69.79 kΩ series precision and 69.8 kΩ 0805/50 ppm
options are distinct alternatives requiring a fresh output/OVP calculation.
Do not assume the 0805 option has the 25 ppm coefficient of the 0603 part.

New precision/protection identities supplied to the protection reviewer:

| Value | Exact MPN / LCSC | Fresh public JLC stock / available |
|---|---|---|
| 33.2 kΩ 0.1%, 25 ppm 0603 | RT0603BRD0733K2L / C705767 | 11394 / 8627, 2026-10-30T08:05:35Z |
| 549 Ω 1% 0603 | 0603WAF5490T5E / C23079 | 18402 / 18266, 08:05:36Z |
| 604 Ω 1% 0603 | 0603WAF6040T5E / C32183 | 85682 / 84949, 08:05:37Z |
| 23.2 kΩ 1% 0603 | 0603WAF2322T5E / C23346 | 121436 / 115291, 08:06:59Z |
| 13 kΩ 1% 0603 | 0603WAF1302T5E / C22797 | 442992 / 378241, 08:07:00Z |
| 1.05 kΩ 1% 0603 | 0603WAF1051T5E / C22832 | 10954 / 10872, 08:07:00Z |
| 137 kΩ 1% 0603 | 0603WAF1373T5E / C22872 | 79138 / 72187, 08:08:14Z |

UNI-ROYAL is the manufacturer for all six `0603WAF` entries; their exact
LCSC pages are `https://www.lcsc.com/product-detail/<Cnumber>.html`.
The Yageo precision series primary is
[RT manufacturer datasheet](https://yageogroup.com/content/datasheet/asset/file/PYU-RT_1-TO-0-01_ROHS_L).
Inventory was obtained from each exact public JLC detail API URL:
`https://jlcpcb.com/api/overseas-pcb-order/v1/smtComponentShopCart/getComponentDetail?componentCode=<Cnumber>`.
These are unreserved assembly inventory snapshots, distinct from LCSC
retail availability and PCBWay's procurement/assembly acceptance.

## Boundary of this review

The VH power interface remains B2P-VH(LF)(SN)/C160315 with VHR-2N-R/C495204
and SVH-41T-P1.1/C160350 contacts, factory-terminated AWG16 and Y harness.
Keep its true 10 A/AWG16 condition and required THT assembly in the quote.
The GH anchors and smaller logic land were reviewed here; the XAL7070,
WCSP output eFuse, USB edge profile and compact board placement require
their own final geometry/clearance checks. Physical cable/module fit,
board thermal evidence and routed DRC are still separate work.
