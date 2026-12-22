# Dragon V2 Super Simple

Dragon V2 Super Simple (`dragonV2ss`) is the SuperMini carrier revision of the
Dragon Kingdom light. The owner confirms it uses the same 8×8 LED panel as
the original lamp. The standard product uses the shared DragonPrototype
firmware, touch sensor, ambient-light sensor and supply divider. ESP32-C3 and
ESP32-S3 have separate builds of the same application.

## Project locations

| Work | Location |
|---|---|
| Super Simple PCB source, manufacturing revisions and reviews | [DragonV1SuperSimple](../../../DragonV1SuperSimple/README.md) |
| Native PCB and schematics | [KiCad project](../../../DragonV1SuperSimple/kicad/) |
| Board and assembled-module 3D references | [STEP exports](../../../DragonV1SuperSimple/cad/) |
| Board renders and schematic previews | [Preview images](../../../DragonV1SuperSimple/preview/) |
| Shared production firmware | [DragonPrototype](../../DragonPrototype/) |
| Phone interface source | [web](../../web/) |
| Actual 8×8 calibration and product observations | [December bench record](../../../docs/HARDWARE-TEST-2026-12-22.md) |
| Original Fusion, six STL files, BOM and Gerbers | [Preserved hardware intake](../supplied-2026-10-23/README.md) |

The older `DragonV1SuperSimple` directory and native filenames remain stable
so existing KiCad references, build scripts and dated reviews keep working.
This directory is the named entry point for the `dragonV2ss` revision.
Manufacturing files retain their dated candidate/review status; the project
name alone does not approve a fabrication package.

The [DragonV1Simplified](../../../DragonV1Simplified/README.md) integrated-S3
proposal and [integrated USB-PD controller](../v2/README.md) are preserved
design alternatives with their own hardware assumptions. The latter's 45 W
architecture and fitted peripheral work have a separate development history.

## Baseplate and enclosure redesign pending

The owner confirmed the printed baseplate and related enclosure parts need
redesign for this carrier. Mechanical fit is outstanding. The existing Fusion
and STL intake remains the reference for a new revision. Keep its original
files intact and put future editable mechanical sources and reviewed print
exports under `dragon-firmware/hardware/dragonV2ss/mechanical/`.

The owner identified the following existing models as the new-board CAD
references for that redesign.

- [PCB 3D model](../../../DragonV1SuperSimple/cad/DragonV1SuperSimple-PCB-3D.step)
- [PCB with SuperMini assembly](../../../DragonV1SuperSimple/cad/DragonV1SuperSimple-With-SuperMini-3D.step)
- [Assembled-board preview](../../../DragonV1SuperSimple/preview/DragonV1SuperSimple-3D-With-SuperMini-Iso.png)

Use the assembled model when checking enclosure height and service access,
and the native KiCad board for mounting-hole and board-outline coordinates.

The next mechanical revision needs to address the following items.

- Use the saved carrier PCB and assembled-module STEP models to establish
  mounting-boss positions, board support, standoff height and screw access.
- Check the main USB-C power opening, LDR opening and wire paths against the
  actual assembly. Retain access to the SuperMini's separate service USB.
- Retain the right-side touch control, rear keyhole, enclosure release tab,
  fastening screw and backplate retention behavior confirmed for the lamp.
- Provide clearance around the SuperMini antenna, underside pins, capacitor,
  matrix wiring and panel. Verify total component height on the physical build.
- Check light-sensor exposure, printed light isolation, airflow and assembled
  temperature while evaluating the new baseplate geometry.
- Produce a versioned native CAD revision and printable baseplate/backplate
  exports, then record a physical print/fit test with measurements and photos.

Exact boss heights, fit tolerances and revised cutout locations remain to be
measured. The first-batch units omit the microphone and NFC reader. Generated
large meshes and private build captures stay in ignored local output.

## Firmware checkpoint

The calibrated panel model, startup-only supply sensing, Wi-Fi repair and
saved Gentle/Bright room-light selection are shared product changes. Gentle
is the default and retains the original ambient curve. The test C3 image has
passed USB startup and live controls; external lighting observations and
the reported hot matrix are recorded in the bench record. Sustained thermal
acceptance and final enclosure qualification remain pending.
