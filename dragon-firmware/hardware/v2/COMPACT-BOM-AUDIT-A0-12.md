# Compact A0-12 BOM audit — exceptions

30 October 2026; audit snapshot 08:24:20–08:24:27 UTC. Read-only review of
the integrated `design-data.json`, authoritative compact component sources,
`lcsc-compact-sourcing.json`, and the reviewed compact buck/protection/sourcing
proposals. Snapshot contains 127 CAD objects: 116 purchased placements using
54 unique MPN/LCSC pairs, plus the DNP fixture header, net tie and nine PCB
test pads. Those eleven objects legitimately have no purchasing code.

## Procurement quantity gap: SW1 and SW2

Both use C&K **TL3342F160QG / C2886898**. The exact MPN is correct, but the
fresh public JLC assembly snapshot reports **120 available** for this code.
Two switches per board require **220** for 100 boards plus 10% quantity
allowance: a **100-switch shortfall** against that planning quantity.
Even 100 boards without allowance require 200 switches.

Source: [exact JLC detail API](https://jlcpcb.com/api/overseas-pcb-order/v1/smtComponentShopCart/getComponentDetail?componentCode=C2886898),
checked 2026-10-30T08:24:24.475458Z; exact identity also returned by a subsequent
package-description check. This is an unreserved JLC assembly quantity;
LCSC retail, PCBWay external sourcing and a factory allocation remain
separate. Do not interpret this as proof the part is unavailable elsewhere.
The parent requested a smaller stocked switch alternative after this finding;
that follow-up is separate from this read-only audit.

### Reviewed replacement candidate for the switch shortfall

**C&K PTS810SJM250SMTRLFS / C116501**, top-actuated SMT, has fresh public JLC
stock 910 / available **592**, checked 2026-10-30T08:26:51.8494004Z using
the same exact detail endpoint with `componentCode=C116501`. This covers
the planning quantity of 220 without asserting reservation. The independent
public LCSC pages contain conflicting aged availability; the fresh API
quantity here is specifically JLC assembly inventory.

Primary [C&K PTS810 datasheet](https://www.ckswitches.com/media/1629/pts810_4mar13.pdf)
now resolves in the browser to the Littelfuse/C&K revision VL 02/02/26.
SJM means 1.6 N nominal actuation, 150,000 operations; rating 50 mA at
16 VDC, -40 to +85°C. Body is 4.2 × 3.2 mm, total height nominal 2.5 mm.
The primary order table also names the current Littelfuse ordering identity
Y97LT25B2DBFP with the PTS810SJM250SMTR LFS description. The LCSC/API exact
MPN remains PTS810SJM250SMTRLFS; do not silently substitute another force
variant (the 2.6 N K version has only 50,000 operations).

Use native `Button_Switch_SMD:SW_SPST_PTS810`: two pads numbered 1 at
y = -1.075 and two numbered 2 at y = +1.075; x = ±2.075, each
1.05 × 0.65 mm. These dimensions reproduce the primary recommended land's
5.2 × 2.8 mm outer bounds and 3.1 × 1.5 mm inner gaps. The native same-row
pad grouping corresponds to the primary schematic's permanently connected
terminal pairs 1–2 and 3–4; the symbol's pins 1/2 represent the two distinct
switch sides, not all four manufacturer's terminal numbers. Leave these
native duplicate numbers intact.

Native courtyard including stroke is **5.75 × 3.75 mm**, compared with
8.55 × 6.05 mm for the original TL3342 land: about **30.2 mm² saved per
switch**, 60.3 mm² for the pair. It needs no holes or edge mount. The
primary datasheet extraction and native geometry were checked; direct local
PDF downloading was blocked by the manufacturer server, so no local visual
render inspection is claimed. The parent owns adoption and regeneration.

## No identity or footprint-selection exceptions found

All 54 populated codes returned the exact integrated MPN from the public
JLC API. No missing populated MPN/code was found. R5/R6 are 22 Ω C23345,
R38 is 330 Ω C23138, and TH1 is the exact spaced MPN `CMFA 103F3950`,
C2889049, 0603. These are explicit identity/package checks, not marking-based
substitutions. The active capacitor codes and package descriptions also
match their integrated footprints. The retired CL21A226MAQNNNE is absent;
C10/C11 use CL21A226MAYNNNE/C602037.

The protection proposal's reference/value/MPN/LCSC/source-footprint tuples
match every actual protection component. The buck population matches its
reviewed six-output-capacitor and series precision-divider selection:
R22 C861521 + R26 C861204, bottom C95204. The superseded 69.8 kΩ 1% C23098
is absent from the actual design. Every source footprint file exists.

No other public JLC available quantity in this audit was below its actual
per-board count multiplied by 110. This observation does not establish
reservation, lifecycle, manufacturer approval, land correctness, effective
MLCC capacitance, heat rise, or a PCBWay/JLC assembly quotation. Existing
engineering and process holds remain outside this mapping audit.
