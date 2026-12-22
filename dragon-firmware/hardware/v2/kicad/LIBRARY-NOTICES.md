# CAD library provenance

Symbols and footprints named with standard KiCad library prefixes were copied
from the official KiCad 10.0.7 distribution. Inherited symbols were flattened
without intentionally changing their electrical pin numbers. Footprint 3D-model
links were removed for portability. In compact A0-12, native polarity and
orientation silkscreen graphics are retained. Duplicate variable reference text
is removed; component references are on F.Fab, with connector and probe labels
placed separately on F.SilkS. See original libraries and their licence:

- https://www.kicad.org/libraries/license/
- https://gitlab.com/kicad/libraries/kicad-symbols
- https://gitlab.com/kicad/libraries/kicad-footprints

KiCad library assets use CC BY-SA 4.0 with the KiCad libraries exception. Retain
the applicable attribution/licence and exception when redistributing these files.
This notice does not apply a blanket licence to other Dragon Kingdom assets.

DragonV2 LM5145RGYR and AO4407A schematic symbols were constructed from the
manufacturer pin tables; their source URLs are stored in their Datasheet fields.
They still require independent pin/package review before production.

The local ST ESDA25P35 QFN-2 and TI TPS259823 RGE0024M dual-exposed-pad
footprints were constructed from the manufacturer drawings cited in
`../PROTECTION-REVISION-A0-3.md`; `../tools/make_protection_footprints.py`
reproduces them. The Littelfuse Nano2 fuse footprint was copied from the
official KiCad library and compared with the manufacturer drawing cited in
`../FUSE-REVISION-A0-4.md`. Manufacturer dimensions do not replace pilot
assembly, stencil, thermal-via and orientation checks.

The same TI RGE0024M footprint is used by the revision 5 TPS259830LNRGER;
its pin 12 is OVLO rather than the earlier device's LDSTRT. The local TPS3702
symbol was built from TI's six-pin table; its official KiCad SOT-23-6 footprint
must still be checked against TI's DDC recommended pattern before assembly.
# Revision 7 local additions

The Littelfuse456 land follows its manufacturer pad drawing. The SHOUHAN
CYA1265 land is an engineering proposal based on manufacturer terminal
dimensions. Manufacturer documentation is reference evidence and is not
relicensed by this project.

## Compact A0-12 additions

`tools/make_compact_buck_footprints.py` constructs the TPS5683x RPA0010A
and Coilcraft XAL7070 lands from the manufacturer drawings cited in
COMPACT-BUCK-A0-12.md. The unusual VIN, PGND and SW pad shapes must not
be substituted with generic QFN exposed-pad geometry.

`tools/make_compact_protection_footprints.py` constructs TI YWP0012A
(TPS25948), RPW0010A (TPS25947), RSV0016A (TMUX1511) and DRV0006A
(TVS1800) lands. References, pin assignments and assembly limitations are
recorded in COMPACT-PROTECTION-A0-12.md and its JSON.

The local 1.5 mm factory probe pad is a project engineering proposal, with
no paste aperture. JST GH mechanical anchors retain their copper/paste/mask
geometry but have no electrical pad number or net. Historical component
descriptions above apply only to their named revisions. The compact circuit
no longer fits the LM5145, TPS25983 or LTC7001 chain. Manufacturer drawings
remain their owners' material; assembly-process acceptance remains necessary.

