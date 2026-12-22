# JLCPCB placement review — A0-12-L2R1, 7 November 2026

ECO1 retains every footprint/pad definition, component placement and the CPL
conventions below. Its new Gerbers reflect routing/via changes and replace the
L2R1 fabrication set. Current manufacturing requirements are in the ECO1
manufacturing notes, including removal of U4 filled/capped processing.

The user identified misaligned or rotated U3, J5, LDR1, U1, U2, U7 and J3 in
the initial JLC preview. The earlier CPL exported KiCad anchors and native
rotations directly. That verified agreement with KiCad, but did not establish
agreement with JLC's component models. The earlier export-check wording must
not be read as factory placement approval.

The corrected exporter uses the original footprint names, before flattening
into the DragonV2 library, for documented package convention corrections from
the [Fabrication Toolkit](https://github.com/bennymeg/Fabrication-Toolkit/blob/master/plugins/transformations.csv)
recommended in [JLC's KiCad guide](https://jlcpcb.com/help/article/how-to-generate-the-bom-and-centroid-file-from-kicad).
Custom footprints retain their native rotation pending exact model review.
The complete BOM/CPL still contains 116 fitted parts, 113 SMT plus three THT.

| References | Export change |
| --- | --- |
| U1 | QFN package rotation +90 degrees |
| U2, U7, U12 | TSOT/SOT-23 package rotation +180 degrees |
| J5, J6, J7, J8 | JST PH/GH package rotation +180 degrees |
| U3 | Explicit solder-pad-centre override, X70 / Y-56.97, native rotation retained |
| J3 | THT pad centre, X94.98 / Y-82 |
| J5 | THT pad centre, X92.7 / Y-68.5, corrected rotation 270 degrees |
| LDR1 | THT pad centre, X97 / Y-61.3, native 90 degrees retained |

Coordinates are millimetres with the same absolute origin as the Gerbers,
positive Y upward. Native KiCad Y is negated. The U3 offset is 3.77 mm from
the anchor; the original screenshot also shows a model displaced upward.
This override still needs confirmation in the revised vendor preview.
These changes modify placement export data only. They do not move components
or pads on the routed PCB.

Every fitted reference is included in `placement-pad-audit.json`, with its
MPN, C-code, original position/rotation, corrected CPL position/rotation,
and every numbered physical pad's coordinates/net. `Assembly-pad-coordinates.csv`
is an independent physical assembly reference, not an alternative CPL.
`Assembly-pad-reference.svg/png` shows native package drawings and copper pads
with red dots on pad 1/A1. A red pad-1 dot does not by itself identify cathode,
positive terminal or polarity. Use exact manufacturer pin definitions.

The whole export has been checked for completeness, identities, units, origin
and consistency with native pad coordinates. The exact JLC model placement for
every reference is **not yet verified**. The initial preview and the final DFM
image must align leads/balls with these pads and reproduce pin 1, connector
opening direction, diode polarity and the U3 antenna position. Custom packages
D1, D3, U4, U6, U9 and U14 deserve explicit pin-map comparison; remaining native
rotations are not evidence that a JLC model is correct. Symmetric passives still
need correct centring. J3/J5/LDR1 need THT fit/lead-forming review.

JLC states that its initial preview can show position/angle inaccuracies and
engineers correct assembly positions for the final DFM image. That is a factory
review step; it does not justify approving a visibly wrong preview without
checking the final image. No assembly order or factory approval was submitted.

L2 also changes from Coilcraft to Coilank with different copper/paste lands.
Use the L2R1 Gerbers, BOM and CPL as one set. The old uploaded set is superseded.
Native ERC 0, native geometry DRC 0 and unconnected 0 are CAD results, not physical
pilot qualification or proof that JLC's selected models align. The separate
schematic-parity report retains 163 documented warnings. Manufacturing process
and firmware/PD-NVM preparation remain as stated in MANUFACTURING-NOTES-A0-12.md.
