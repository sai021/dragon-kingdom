# Compact 45 W input / 35 W LED sourcing — A0-12

Proposals for the new 60 × 50 mm design, with exact identities and fresh public
JLC assembly inventory in `COMPACT-SOURCING-A0-12.json`. No shared CAD or
main sourcing file was changed. Inventory is a dated observation, not allocation;
retail LCSC, JLC assembly and PCBWay external procurement are separate channels.
The required production allowance is 110 fitted components per one-per-board SKU.

## Integrated 5 V LED buck

| Exact TI MPN | LCSC | JLC available | Decision |
|---|---|---:|---|
| TPS56838RPAR | C37533416 | 158 | Circuit reviewer provisionally selects FCCM, 500 kHz |
| TPS56837RPAR | C22428366 | 1,909 | Sourced Eco-mode alternative; behavior differs |
| LM61495QRPHRQ1 | C3188410 | 2,450 | Larger 36 V-input alternative if transient coordination requires it |
| LM61480QRPHRQ1 | C3188414 | 89 | Below 110 through checked JLC channel |
| LM61495Q5RPHRQ1 | C3188409 | 36 | Fixed 5 V variant, below 110 through checked JLC channel |

[TI TPS5683x primary datasheet](https://www.ti.com/lit/ds/symlink/tps56838.pdf)
defines the 3 × 3 mm RPA-10 package, mode differences, limits and layout.
[TI LM61480/95-Q1 primary datasheet](https://www.ti.com/lit/ds/symlink/lm61480-q1.pdf)
defines the 4.5 × 3.5 mm RPH-16 alternative. These are circuit redesigns,
not interchangeable footprint substitutions. The regulator reviewer owns
current limits, feedback corners, capacitors and the 7 A operating screen.

| 3.3 µH exact Coilcraft MPN | LCSC | JLC available | Primary characteristics at 25°C |
|---|---|---:|---|
| XAL7070-332MEC | C3911435 | 461 | Selected low-loss option: 9.42 mΩ max, 19.4 A Isat, 11.5/15.1 A reference Irms at 20/40°C rise; 7.5 × 7.2 × 7 mm |
| XAL7030-332MEC | C5448588 | 672 | Shorter alternative: 21.5 mΩ max, 12.3 A Isat, 8/10 A reference Irms; 7.5 × 7.5 × 3.1 mm |

Sources: [Coilcraft XAL7070](https://www.coilcraft.com/en-us/products/power/shielded-inductors/molded-inductor/xal/xal7070/),
[Coilcraft XAL7030](https://www.coilcraft.com/en-us/products/power/shielded-inductors/molded-inductor/xal/xal7030/).
The Isat criterion is a 30% inductance reduction; reference temperature-rise
currents are not temperature predictions for this PCB. The live JLC stock for
C5448588 supersedes the old indexed LCSC discontinued listing as evidence of
assembly availability; it does not establish future supply or lifecycle.

Supporting stock passed to the circuit reviewer:

- Mode: UNI-ROYAL 0603WAF3012T5E / C23000, 30.1 kΩ 1%, available 66,630.
- Initial feedback top proposal: UNI-ROYAL 0603WAF6982T5E / C23098, **69.8 kΩ 1%**, available 9,675. Superseded by the precision feedback follow-up below; do not label this 0.1%.
- Cff: Samsung CL10C151JB8NNNC / C37298, 150 pF 50 V C0G ±5%, available 2,187. Original Murata C85975 is zero available.
- Existing C95204 10 kΩ 0.1%, C138687 10 µF 50 V, C14663 100 nF 50 V and C1622 47 nF were refreshed in the JSON for reuse; quantities must follow the final circuit.

The 69.8 kΩ 0.1% alternatives Panasonic ERA-3AEB6982V / C3924043,
Bourns CRT0603-BY-6982ELF / C4279063 and Panasonic ERJ-PB3B6982V /
C2081977 all returned zero JLC availability in the targeted search. No
unreviewed tolerance or value substitution was applied.

## One locking matrix-power connector

Use genuine **JST B2P-VH(LF)(SN) / C160315**, standard top-entry VH, with
**VHR-2N-R / C495204** red mating housing and two **SVH-41T-P1.1 /
C160350** contacts. Fresh JLC availability: 213,753 headers, 10,640 housings
and 191,935 contacts. Housing and crimp contacts belong to the factory harness,
not the PCB placement file, regardless of generic API assembly-process labels.

[JST's current primary VH catalog](https://www.jst-mfg.com/product/pdf/eng/eVH.pdf)
rates the standard header at 10 A with **AWG16**. The SVH-41 contact accepts
AWG20–16, insulation diameter 1.7–3.0 mm. The smaller SVH-21 contact does
not accept AWG16. Use one supply and one return contact, with an AWG16 trunk
and a factory-built off-board Y harness to the two matrix feeds. Panel-side
connector identities, wire lengths and pin order still need controlled physical
evidence; a current-rated board connector does not validate an unknown panel plug.

Native candidate:
`Connector_JST:JST_VH_B2P-VH_1x02_P3.96mm_Vertical`.
Measured native courtyard is **8.91 × 9.55 = 85.1 mm²**, compared with
425.4 mm² for the two previous Mini-Fit courtyards: approximately **340 mm²
saved**. It uses pins at (0,0)/(3.96,0), 2.7 mm pads, 1.7 mm finished holes.
The native nominal body contour matches the catalog's 7.86 mm width and
8.5 mm depth. This is a through-hole soldering process. The current catalog
gives 16.5 mm mated height; do not infer cable clearance from the bare header.

The current catalog does not publish a finished-hole tolerance on that page.
An older manufacturer VH drawing specifies Ø1.65 +0.10/−0 mm for the standard
header; the native 1.70 mm lies in that interval. Preserve the exact manufacturer's
pin/outline drawing and have the factory accept finished-hole tolerance and
solder fill with the final board thickness and copper. No local pad shrinking
is proposed.

[JLC's official assembly FAQ](https://jlcpcb.com/help/article/pcb-assembly-faqs)
supports through-hole connector assembly; the live API marks C160315 THT.
The factory quote must include this operation and harness crimping/testing.
Do not treat an SMT-only quote as completion. PCBWay's exact production
process and allocation remain quote-dependent.

## GH peripheral connector shrink

All three genuine JST **GH 1.25 mm right-angle SMD headers** have ample fresh
assembly stock. [JST's primary GH catalog](https://www.jst-mfg.com/product/pdf/eng/eGH.pdf)
rates 1 A with AWG26, 50 V, secure latch. Use SSHL-002T-P0.2 / C189897
contacts (526,806 available), AWG26–30, insulation Ø0.76–1.0 mm; choose
AWG26 for the stated 1 A rating. SSHL-003 is explicitly incompatible.

| Interface | Exact board header / LCSC | JLC available | Exact housing / LCSC | Housing available |
|---|---|---:|---|---:|
| MIC | SM06B-GHS-TB(LF)(SN) / C133065 | 24,969 | GHR-06V-S / C22465348 | 21,641 |
| NFC | SM08B-GHS-TB(LF)(SN) / C265111 | 18,401 | GHR-08V-S / C485357 | 2,917 |
| TOUCH | SM03B-GHS-TB(LF)(SN) / C514175 | 41,868 | GHR-03V-S / C160417 | 6 |

The touch housing has a separate external procurement route:
[direct DigiKey GHR-03V-S](https://www.digikey.com/en/products/detail/jst-sales-america-inc/GHR-03V-S/807815)
freshly reports **10,232**. All three harnesses should be factory crimped,
inserted and continuity-tested against the retained module pin maps. Generic
premade cables are not approved for polarity, module-end termination or length.
JST AGHGH28K305 precrimped double-ended leads are a valid GH-contact lead
family, but 28 AWG is not the 1 A rating wire and no ready-made finished
module harness has been selected by this review.

Native footprints are `Connector_JST:JST_GH_SM06B-GHS-TB_1x06-1MP_P1.25mm_Horizontal`,
the corresponding SM08B/1x08 and SM03B/1x03 versions. Their signal pads
are 0.6 × 1.7 mm on 1.25 mm pitch; mechanical pads are 1.0 × 2.7 mm.
Native pad dimensions and offsets match the primary side-entry drawing.
Measured courtyards are 12.01 × 6.45, 14.51 × 6.45 and 8.25 × 6.45 mm,
**224.3 mm² total**, replacing about 403 mm² of PH/HCTL envelopes.
Allow plug insertion/removal and wire bends beyond those courtyards.

## Smaller 3.3 V logic inductor

**TDK VLS5045EX-4R7M-H / C448581**, available 1,067, is an actionable
compact candidate: 5.3 × 5.0 × 4.5 mm, 4.7 µH ±20%, DCR 46.8 mΩ max,
4.4 A tabulated Isat / 4.8 A typical at 30% reduction, 3.2 A reference
temperature-rise current. [Primary exact family drawing](https://product.tdk.com/system/files/dam/doc/product/inductor/inductor/smd/catalog/inductor_automotive_power_vls5045ex-h_en.pdf),
page 3, specifies two **2.0 × 4.0 mm pads, 2.1 mm inner gap** when a
solder fillet is required (centres ±2.05 mm). The optional no-fillet pads are
1.7 mm long. The commercial non-H webpage's 1.5 mm pads are a different
land recommendation; do not use them for this -H proposal.

[Diodes' primary AP63203 datasheet](https://www.diodes.com/assets/Datasheets/AP63200-AP63201-AP63203-AP63205.pdf)
identifies this as a **2 A**, not 3 A, converter: high-side peak limit max
3.1 A and low-side valley limit max 3.9 A. The TDK candidate has useful
normal-load margin for the ~1 A logic budget. Hot/cold inductance, fault
overshoot and startup remain circuit-review checks before substitution.
The smaller Sunlord SWPA5040S4R7MT / C48496 is stocked but its nominal
3.5 A saturation rating is less comfortable for that fault review. Coilcraft
XAL5030-472MEC / C7432409 has stronger saturation capability but zero
current JLC availability. No logic inductor was changed here.

## Protection sourcing passed to its reviewer

| Exact TI part | LCSC | JLC available | Constraint |
|---|---|---:|---|
| TPS259470LRPWR | C3662793 | 10 | Insufficient 110; latch variant |
| TPS259470ARPWR | C3662799 | 2,493 | Automatic retry; behavior must be explicitly accepted |
| TPS259814LRPWR | C5219030 | 152 | Voltage coordination under review |
| TPS259480AYWPR | C22421991 | 358 | WCSP assembly and transient review required |
| TVS1800DRVR | C2649846 | 2,688 | Correct TVS1800 identity; waveform coordination belongs to protection review |
| TMUX1511RSVR | C2673275 | 2,845 | ADC protection candidate; pin map and powered-off review separate |

ST's [ESDA17P20-1F2 primary product page](https://www.st.com/en/protections-and-emi-filters/esda17p20-1f2.html)
marks it obsolete/out of production and states 15 V stand-off. It is excluded
from new selections; no assumed ESDA17P20-1U1M counterpart was used.

## Precision feedback follow-up — supersedes initial 1% proposal

Freshly checked exact Yageo identities:

| Exact MPN / LCSC | Value / initial tolerance / TCR | JLC stock / available | Proposed use |
|---|---|---:|---|
| RT0603BRD0768K1L / C861521 | 68.1 kΩ / 0.1% / 25 ppm/°C, 0603 | 5,747 / 5,630 | Preferred lower-voltage top resistor: 4.686 V nominal with 10 kΩ bottom |
| RT0603BRD071K69L / C861204 | 1.69 kΩ / 0.1% / 25 ppm/°C, 0603 | 10,188 / 9,595 | Optional series addition to 68.1 kΩ: total 69.79 kΩ, 4.7874 V nominal |
| RT0805BRD0769K8L / C706249 | 69.8 kΩ / 0.1% / 25 ppm/°C, 0805 | 5 / 5 | Insufficient for 110 through checked JLC channel |
| RT0805BRE0769K8L / C706289 | 69.8 kΩ / 0.1% / **50** ppm/°C, 0805 | 4,164 / 4,086 | Stocked single-part higher-voltage alternative; needs different TCR corners |

[Yageo primary RT V17 specification](https://yageogroup.com/content/datasheet/asset/file/PYU-RT_1-TO-0-01_ROHS_L)
defines B=0.1%, D=25 ppm/°C and E=50 ppm/°C, the value code and body/rating
tables. Exact supplier identity pages: [C861521](https://www.lcsc.com/product-detail/C861521.html),
[C861204](https://www.lcsc.com/product-detail/C861204.html),
[C706249](https://www.lcsc.com/product-detail/C706249.html),
[C706289](https://www.lcsc.com/product-detail/C706289.html).
The 0603 pair is 0.1 W / 75 V each; the 0805 parts are 0.125 W / 150 V.

The circuit reviewer prefers **68.1 kΩ alone**, giving more margin to the
output OVP threshold. The series pair preserves the earlier higher target but
does not add that headroom. Its worst-case initial series resistance remains
0.1%; do not combine tolerance statistically. All quoted voltages are nominal
using a 0.6 V feedback reference and 10 kΩ bottom; reference tolerance, TCR,
transients and OVP corners remain the circuit reviewer's responsibility.
No value or footprint change was applied by sourcing.
