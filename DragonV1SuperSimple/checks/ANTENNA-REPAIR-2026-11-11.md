# Antenna clearance repair — 11 November 2026

All seven waypoints completed in order. This is CAD evidence only. No physical
hardware was operated, powered, connected or flashed. The board is not declared
production-ready.

## Preservation and confirmed cause

Read the project and parent README/checkpoint, parent AGENTS.md, firmware
AGENTS.md and REVIEW-2026-11-11.md. Existing user changes were retained; this
directory was already untracked in the parent Git repository. No commit,
checkout, reset or staging was performed.

Before editing, archived PCB, project settings, scripts, manufacturing outputs,
previews, README and checks in
`../../output/local/antenna-repair-2026-11-11/original-project.zip`, with a separate
SHA-256 manifest and initial Git status. Backup ZIP SHA-256:
`F1B9925023FC4D1A589AF0509E585A0C6C22F97FDEBB92DBF36BF1B6A5579344`.

KiCad 10.0.8 API inspection matched the review: two GND zones, each one outer
contour with eight vertices and zero holes; saved fill inside the intended
rectangle on both layers; no rule area. `NewHole()` followed by `Append(x,y)`
uses default `aHole=-1`, appending those points to the outer boundary. The three
reported F.Cu LIGHT_ADC 0.22 mm segments and coordinates matched exactly.
The router tested centre coordinates instead of complete copper geometry.

## Correction and scope

- Antenna rule area remains exactly X=95.30..107.94, Y=78.60..87.20 mm.
  One rule area spans F.Cu and B.Cu and prohibits pours, tracks, vias and pads.
- Each GND outer contour is restored to the board rectangle
  X=85.05..123.55, Y=60.55..100.55 mm. Each now has one correctly indexed hole.
  Its 0.20 mm pour setback is an implementation margin around the exact rule
  area, not an enlarged antenna specification. Without this setback KiCad lets
  filled copper meet the exact rule-area boundary (zero interior overlap).
- Replaced three LIGHT_ADC segments with
  `(109.10,82.40)->(108.30,83.20)`,
  `(108.30,83.20)->(108.30,87.60)`,
  `(108.30,87.60)->(95.20,87.60)`, and added
  `(95.20,87.60)->(94.90,87.30)`. Width remains 0.22 mm on F.Cu.
  The moved right/bottom runs have 0.25/0.29 mm copper-edge clearance.
- Placement, footprint identities, pad numbers/nets/positions/drills, board
  outline, holes, vias and all other routing are preserved. Original track UUIDs
  are retained for the three edited segments. No full-board reroute occurred.
  See [preservation snapshots](antenna-repair-preservation.json).
- `antenna_clearance.py` shares rule-area and correctly indexed hole generation
  with the router and targeted repair. Router cell, step and final-object guards
  include track half-width and via radius plus a 0.20 mm routing margin. Segment
  guards also reject crossings with endpoints outside the rectangle.
- README now correctly gives J2.1=GND, J2.2=LED_DIN and J2.3=+5V.

Changed design/documentation files: [PCB](../kicad/DragonV1SuperSimple.kicad_pcb),
[README](../README.md), [router](../tools/route_board.py),
[exporter](../tools/export_manufacturing.py).
New source/evidence tools: [shared geometry](../tools/antenna_clearance.py),
[targeted repair](../tools/repair_antenna.py),
[PCB geometry verification](../tools/verify_antenna.py),
[Gerber verification](../tools/verify_antenna_gerbers.py), and
[source replay/regressions](../tools/check_antenna_repair_source.py).
Project settings, schematics and original manufacturing files are hash-verified
unchanged; see [file preservation evidence](antenna-repair-file-changes.json).

## Verification

Native KiCad 10.0.8 checks:

```powershell
& 'C:/Program Files/KiCad/10.0/bin/kicad-cli.exe' pcb drc `
  --refill-zones --save-board --all-track-errors --schematic-parity `
  --severity-all --format json --exit-code-violations `
  -o checks/antenna-repair-drc.json kicad/DragonV1SuperSimple.kicad_pcb
& 'C:/Program Files/KiCad/10.0/bin/kicad-cli.exe' sch erc `
  --severity-all --format json --exit-code-violations `
  -o checks/antenna-repair-erc.json kicad/DragonV1SuperSimple.kicad_sch
```

| Check | Result |
|---|---|
| [Native DRC](antenna-repair-drc.json) | 0 violations; 0 unconnected; 0 parity differences |
| [Native ERC](antenna-repair-erc.json) | 0 violations across all four sheets |
| Project severities/exclusions | Unchanged; existing ignored checks remain listed in native reports |
| [Whole-geometry check](antenna-repair-geometry.json) | No fill, track, via or pad copper intersects the rectangle or its boundary on either layer |
| Save/reopen/refill round trip | Exact both-layer rule area and empty rectangle pass in all three states |
| Independent GND copper graph | All 26 GND pads belong to one connected component, bridged by plated pads/vias |
| [Source replay/regressions](antenna-repair-source.json) | Repair replay on backup matches saved geometry; all three original defects, half-width, via-radius and crossing cases pass |
| [Parsed copper Gerbers](antenna-repair-gerbers.json) | Both complete copper images have zero intersection and pass a conservative 1 um contact check |

The geometry verifier uses GEOS/Shapely on full saved fill contours and actual
pad polygons, plus analytic centreline-to-rectangle distances minus copper
radii for tracks/vias. It resolves KiCad's doubled slit edges in fractured fill
polygons into valid rings; it does not sample only the rectangle centre.
The independent Gerber parser uses Gerbonara and evaluates dark/clear polarity
in source order, including flashes and regions.

Small existing copper gaps are preserved: minimum track/via edge gaps across
all nets are 0.031421 mm front and 0.003137 mm back. These belong to unrelated
routing and are positive in both PCB and exported Gerber geometry. They are not
a fabrication tolerance or RF-performance qualification. No larger antenna
specification was assumed.

During the first preservation snapshot, `PCB_VIA.GetWidth()` without a layer
triggered a KiCad assertion. It was corrected to `GetWidth(F_Cu)` for vias and
the operation rerun successfully. Final geometry code specifies the actual
layer for via width. That assertion was an API-call error, not a DRC violation.

Reproduce geometry checks with KiCad's isolated Python (local runtime contains
Shapely, Pillow and Gerbonara):

```powershell
& 'C:/Program Files/KiCad/10.0/bin/python.exe' -c "import sys,runpy; sys.path.insert(0,'../output/local/antenna-repair-2026-11-11/python'); runpy.run_path('tools/verify_antenna.py',run_name='__main__')"
& 'C:/Program Files/KiCad/10.0/bin/python.exe' -c "import sys,runpy; sys.path.insert(0,'../output/local/antenna-repair-2026-11-11/python'); runpy.run_path('tools/verify_antenna_gerbers.py',run_name='__main__')"
& 'C:/Program Files/KiCad/10.0/bin/python.exe' tools/check_antenna_repair_source.py
```

Front and back saved-copper and parsed-Gerber images were visually inspected.
They use common top-view board coordinates; the back images are not mirrored
views from beneath the physical board. Yellow outlines the exact rectangle.
Gerber artwork does not subtract drills; the native drill export is included.

![Front manufacturing copper](antenna-gerber-F_Cu.png)
![Back manufacturing copper](antenna-gerber-B_Cu.png)

## Manufacturing candidate

Exporter was inspected before use. Added an explicit `--candidate-dir` mode
which refuses an existing destination, exports separate Gerbers/drills and
copies the existing BOM/CPL byte-for-byte. It does not select replacements or
regenerate the inconsistent BOM. Existing default full-export mode is retained.

```powershell
& 'C:/Program Files/KiCad/10.0/bin/python.exe' tools/export_manufacturing.py `
  --candidate-dir manufacturing/antenna-clearance-candidate-2026-11-11
```

Candidate: `../manufacturing/antenna-clearance-candidate-2026-11-11/`.
ZIP: `../manufacturing/DragonV1SuperSimple-ANTENNA-CLEARANCE-CORRECTED-CANDIDATE-2026-11-11.zip`.
The ZIP includes Gerbers, drills/map, unchanged BOM/CPL, candidate limitations,
hash manifest and verification reports. The original manufacturing outputs and
previous ZIP remain unchanged for comparison. The candidate is not assembly
approval; C1/J3 discrepancy notices travel with it.

[Package integrity](antenna-repair-package.json): ZIP CRC and all manifest hashes
pass. ZIP SHA-256:
`da5d06f558089444a0f4e4a4a1ea2e7d58b1747eb60bffefee1417ae1438cb11`.

## Unresolved design and physical decisions

No circuit was changed for these findings:

1. USB input, external J6 input, controller and matrix share an unisolated +5V
   rail. Never connect laptop USB and external/main power simultaneously.
2. Separate 5.1 kOhm CC pulldowns do not establish USB 5 A capability. A decision
   on supported source/current advertisement, negotiation and protection remains.
3. Direct 3.3 V LED data needs the actual matrix LED part/revision and its
   manufacturer input-threshold specification, followed by signal validation
   with the actual 5 V supply/cable. The current matrix revision is missing.
4. High-current ratings need voltage-drop and temperature measurements on the
   assembled PCB with actual copper weight, connectors, cables and enclosure.
5. C1: README KNSCHA RVT1000UF10V167RV0083 / C5246577 versus BOM/exporter Honor
   RVT1A102M0810 / C72498. J3: README right-angle PZ254R-11-03P / C492411 versus
   BOM/exporter vertical PZ254V-11-03P / C492401. Need actual ordered/fitted part
   identifiers and matching manufacturer land/fit drawings to reconcile them.
6. SuperMini orientation and antenna rectangle need identification of the exact
   physical S3/C3 module revisions, same-face photos with USB orientation and
   marked power/GPIO pins, and antenna/body/overhang dimensions relative to the
   fitted headers. Silkscreen S3:UP/C3:FLIP is not physical validation.

RF performance, module fit, electrical ratings and manufacturing acceptance
remain physical qualification tasks. DRC/ERC alone do not establish production
readiness.
