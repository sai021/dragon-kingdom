# Dragon Kingdom project context

Read README.md and docs/PROJECT-STATUS.md for the consolidated checkpoint.
Firmware work also follows dragon-firmware/AGENTS.md, especially the prohibition
on simultaneous laptop USB and external/main power in the current circuit.

The user's Fusion design, six STL files, BOM and Gerbers are preserved in
dragon-firmware/hardware/supplied-2026-10-23/. Build photos remain pending.
Earlier mechanical/PCB assets remain prototypes; the supplied intake has not
been validated as the final design. Do not replace supplied files with guesses.

Keep device credentials, personalised setup cards, serial captures, runtimes and
generated large meshes in ignored local output directories. The two universal
setup-card and rear-label PDFs in output/setup/ are published in Git.
Supplied character/artwork
assets and CAD library notices do not have a blanket project licence.

Dragon V2 Super Simple uses the `dragonV2ss` development branch. Its hardware
entry point is dragon-firmware/hardware/dragonV2ss/README.md; existing CAD
remains under DragonV1SuperSimple/ to preserve native references and scripts.
The baseplate/backplate and related 3D prints still need a carrier-specific
revision and physical fit test. Preserve supplied Fusion/STL originals.
The owner identified DragonV1SuperSimple/cad/ as the new-board STEP reference,
DragonV1SuperSimple/preview/ for board renders, and DragonV1SuperSimple/kicad/
for native PCB/schematic sources. Use these for the baseplate redesign.

Edit presets/dragons.json and web sources rather than generated firmware headers.
Keep network-event locking, the protected All profile and saved-data migration
behaviour intact when changing firmware. Record physical evidence separately
from simulated browser/native checks.
