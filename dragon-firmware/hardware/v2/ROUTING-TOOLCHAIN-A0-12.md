# A0-12 headless routing toolchain

Initial toolchain test: 30 October 2026, on a synthetic four-layer board.
Actual compact-board routing began 4 November 2026. The initial evidence
below is retained separately from the subsequent real-board exchange.

## Working installation

Use **Freerouting 2.5.0 JAR with Eclipse Temurin 25.0.5+8 JRE**, all portable
under the ignored `.tools/routing/` directory. No system Java installation,
PATH, registry change, GUI or cloud routing service is required.

| Artifact | Local path below `.tools/routing/` | SHA-256 of downloaded archive/JAR |
|---|---|---|
| Freerouting 2.5.0 | `freerouting-2.5.0.jar` | `f6f51bb02245e8e717f9359bd260cc9c5c0b1bc0acc8b7cb2cd5b8ffeb5de3c7` |
| Temurin JRE 25.0.5+8 | `OpenJDK25U-jre_x64_windows_hotspot_25.0.5_8.zip` | `da78d54a2fcdbba1e92d5e3f07dd30236f96297891c4a21a781c3f38f5c0beae` |
| Native Freerouting CLI 2.5.0, **do not use** | `freerouting-cli-2.5.0-windows-x64.zip` | `5750dc0bed261eefae29d79784301b478af978fd472407d77e01e85dbb794857` |

The JAR and native archive hashes match the official GitHub release asset
digests. The JRE archive hash matches the official Adoptium API package
checksum. The unpacked Java executable is
`.tools/routing/java25/jdk-25.0.5+8-jre/bin/java.exe`.
Executed `java -version` reports OpenJDK 25.0.5 / Temurin-25.0.5+8.

The official native CLI starts and prints help, but its first test route
failed with `UnsupportedFeatureError: SerializationConstructorAccessor`
for `app.freerouting.board.model.items.ObstacleArea` and remained running.
That owned test process was stopped. The Java JAR completed the same
keepout/plane test and wrote a valid session file. Do not infer native
routing support from its successful help command.

Primary downloads:

- [Freerouting 2.5.0 release](https://github.com/freerouting/freerouting/releases/tag/v2.5.0)
- [Official JAR](https://github.com/freerouting/freerouting/releases/download/v2.5.0/freerouting-2.5.0.jar)
- [Adoptium package metadata API](https://api.adoptium.net/v3/assets/latest/25/hotspot?architecture=x64&image_type=jre&os=windows&vendor=eclipse)
- [Pinned Temurin JRE archive](https://github.com/adoptium/temurin25-binaries/releases/download/jdk-25.0.5%2B8/OpenJDK25U-jre_x64_windows_hotspot_25.0.5_8.zip)

## KiCad exchange APIs and preservation

The local KiCad Python binding reports **10.0.7** and exposes both overloads:

```python
pcbnew.ExportSpecctraDSN(board, absolute_dsn_path)  # bool
pcbnew.ImportSpecctraSES(board, absolute_ses_path)  # bool
```

Both were executed headlessly. Import the SES into the **original board
object**, preserving its zones and hand routing, then save a separate
candidate board. A session is not a replacement complete PCB file.

The official KiCad 10.0.7 exporter maps locked tracks and vias to DSN
`type fix`. The importer preserves those original locked objects. It removes
ordinary tracks/vias before reconstructing session routes; do not expect
unlocked hand routing to survive unchanged. The importer also applies the
session placement, so compare every footprint position/rotation/side even
when footprints were locked before export. It retains the board's original
zones and ignores session plane polygon substitutes. Refill in KiCad.

Primary implementation:
[exporter](https://github.com/KiCad/kicad-source-mirror/blob/10.0.7/pcbnew/specctra_import_export/specctra_export.cpp),
[importer](https://github.com/KiCad/kicad-source-mirror/blob/10.0.7/pcbnew/specctra_import_export/specctra_import.cpp).
Relevant exporter sections are ordinary zones→planes, rule areas→keepouts,
and locked wiring→fix; importer `FromSESSION` preserves locked wiring and
keeps the original zones.

## Keep In1.Cu continuous while adding ground fanout

**Tested single-pass solution:** keep all four layers globally active, give
GND its own net class, and constrain every non-GND class with:

```text
(circuit (use_layer F.Cu In2.Cu B.Cu) ...existing circuit rules...)
```

GND's class can allow `F.Cu In1.Cu In2.Cu B.Cu`. Preserve each class's
existing width, clearance and via definitions; `use_layer` is added inside
its existing circuit scope. Do not inadvertently replace power rules with
the synthetic test's generic 0.2 mm settings. A mixed class containing both
GND and signal nets must first be split so GND alone can use In1.Cu.

This is implemented by the pinned Freerouting parser:
[NetClass.readScope](https://github.com/freerouting/freerouting/blob/v2.5.0/src/main/java/app/freerouting/io/specctra/parser/NetClass.java)
reads the circuit use-layer list, and
[Network.createActiveTraceLayers](https://github.com/freerouting/freerouting/blob/v2.5.0/src/main/java/app/freerouting/io/specctra/parser/Network.java)
sets the per-class active layers. This mechanism was actually exercised,
not inferred from the keyword alone.

The test router recognized the large In1.Cu GND zone as a plane, added two
GND through vias and short F.Cu escape stubs, and made no In1.Cu tracks.
SIGNAL routed on permitted layers around an all-copper-layer keepout.
In the imported/refilled KiCad board, DRC found no GND unconnected item;
the intentionally ignored POWER_MANUAL connection remained unconnected.
Ground pads still require real copper/vias: a plane declaration alone
does not connect an isolated SMD pad on F.Cu.

The alternative global flag
`--router.layers.routable=true,false,true,true` also prevents In1.Cu traces,
but in the synthetic test it prevented automatic GND fanout to that plane.
It worked when ground stubs/vias were already hand placed and locked.
Use the per-class solution when remaining ground pads need automatic vias.

## Tested local command and settings

From the repository root, after export and deliberate DSN class restriction:

```powershell
& '.tools/routing/java25/jdk-25.0.5+8-jre/bin/java.exe' `
  '-Djava.awt.headless=true' -jar '.tools/routing/freerouting-2.5.0.jar' `
  -de '<candidate.dsn>' -do '<candidate.ses>' `
  '--gui.enabled=false' '--api_server.enabled=false' -da `
  '--router.layers.routable=true,true,true,true' `
  '--router.autorouter.ignore_net_classes=MANUAL_ONLY' `
  '--router.autorouter.max_passes=20' `
  '--router.fanout.enabled=true' `
  '--router.optimizer.enabled=false' '--router.optimizer.max_threads=1' `
  '--router.automatic_neckdown=false' `
  '--user_data_path=.tools/routing/user-data-java' `
  '--logging.file.location=.tools/routing/logs-java'
```

`MANUAL_ONLY` is the synthetic class name. Replace it with actual comma-
separated hand-routed power/USB class names after inspecting the DSN.
Net class names are required here, not net names. Lock existing critical
tracks/vias as well; an ignore-class option does not create missing power
connections. Keep the actual board's clearance and permitted via sizes.
Use a bounded pass count/job timeout and inspect remaining airwires.
Legacy `-mp` and `-inc` work but print deprecation warnings in 2.5.0.
The explicit optimizer setting is used because `-mt 1` did not set the
reported optimizer thread cap in the first test.

**Neckdown:** the default `automatic_neckdown=true` narrowed two test SIGNAL
segments to 0.15 mm despite a 0.2 mm KiCad minimum. KiCad DRC correctly
reported both. Disabling it prevented those narrow segments but left that
synthetic signal unrouted within five passes. This is preferable to treating
completion as proof of manufacture compliance. The real board may explicitly
permit 0.15 mm routing; if so, decide that rule deliberately and still run
KiCad DRC. The conservative command above disables automatic neckdown.

Official pinned documentation:
[CLI](https://github.com/freerouting/freerouting/blob/v2.5.0/docs/command_line_arguments.md),
[settings](https://github.com/freerouting/freerouting/blob/v2.5.0/docs/settings.md).
The command disables GUI/API service/analytics and uses local ignored
configuration and logs. No design was uploaded or order placed.

## Synthetic round-trip evidence

Ignored evidence is under `.tools/routing/smoke/`; helper scripts are under
`.tools/routing/`. `layer-classes.dsn`/`.ses` are the successful automatic
ground-fanout/per-class-layer test. `after-layer-classes.kicad_pcb` is its
imported, KiCad-filled result; `drc-layer-classes.json` records the initial
neckdown-enabled DRC. `no-neck.ses` demonstrates the conservative incomplete
route. The `before-auto-ground.kicad_pcb` copy has no preseeded ground vias.

Assertions passed for the automatic-ground test:

- Both locked USB track segments and its locked through via retained their
  UUIDs, endpoints, widths, layers, net names and lock state.
- All eight footprint positions, rotations and sides remained unchanged.
- Both original zones retained UUID, net, copper-layer set, outline vertices,
  rule-area track/via/zone-fill prohibition flags and thermal/minimum settings.
- The all-layer keepout exported separately on F.Cu, In1.Cu, In2.Cu and B.Cu.
- Two GND vias were created; there were no In1.Cu tracks and no routed
  POWER_MANUAL tracks. That manual net was the only unconnected item with
  default neckdown enabled.

The synthetic locked via is deliberately a preservation fixture and is
dangling on its other layers; eight single-pad footprints deliberately have
no installed library. Their DRC messages are fixture limitations, not a claim
that the real board will share those errors. The width violations above were
real router-rule discrepancies and were investigated separately.

## Applying this to Dragon

1. Finish and lock high-current power, sensitive switch/feedback loops,
   decoupling grounds, USB pair and any other critical hand routing.
2. Save a source-board snapshot; export DSN from the same board object with
   verified project/net-class assignments. Confirm the DSN actually contains
   those classes: a standalone board load need not reconstruct project rules.
3. Inspect DSN plane/keepout polygons. Keep the ESP antenna rule area on all
   copper layers with tracks, vias **and zone fills** prohibited in the KiCad
   original. Export maps track/via prohibitions to keepouts, while the original
   KiCad zone-fill flag remains needed for the final refill.
4. Apply the per-class layer policy above to the routing-exchange copy and
   ignore critical net classes. Do not alter the source PCB to serve the router.
5. Route locally, import into a fresh copy of the original board, compare locked
   geometry/placement/zone configuration, refill, and run native KiCad DRC.
6. Review remaining unconnected items, actual clearances, current paths, return
   planes and signal integrity. A router `COMPLETED` state or zero exit code
   can still accompany unconnected nets; it is not an ordering approval.

## Real-board exchange, 4 November 2026

`tools/routing_exchange.py` snapshots the source, exports net classes, preserves
In1 as GND, and imports into a separate candidate. It compares every locked
track/via (including filled/capped flags), footprint transform, and zone
definition. DSN export rounded two coordinates by 1 nm in the first real job.
The importer restores only translations of at most 2 nm, then requires an exact
comparison; rotations, sides and genuine placement changes are rejected.

The second real job uses 0.15 mm signal routes and disables automatic neckdown.
The first job demonstrated why: two automatically narrowed segments were
0.12 mm, and native KiCad correctly rejected them against the 0.15 mm minimum.
Power-distribution branches use wider rules; the actual main power buses and
switch/USB routing remain locked and manually defined.

Freerouting reports pre-existing fixed-item clearance warnings, including
same-net via pairs, on a source with zero native geometry DRC violations.
Treat these as exchange-model discrepancies to inspect, not permission to
reduce KiCad rules. Its completion and open-connection counts are not native
CAD acceptance. Import, refill and run KiCad, then reconnect ground islands
left when the actual plane fill changes around signal routes.

`tools/stitch_ground_islands.py` proposes ordinary vias from the actual native
filled polygons and copper shapes, excluding solder lands and the critical
power polygons. `tools/merge_routing_candidate.py` combines independent routing
changes by UUID while rejecting changes to locked base routing, placements,
pad nets or zone definitions. Every combined candidate still needs native DRC;
individually clean repairs can collide after integration.

Ignored job directories retain DSN, SES, source snapshots, candidate boards and
diagnostics. Main CAD is promoted only after explicit native verification;
`checks/routed-candidate-promoted.json` then protects it from accidental
generator replacement. No cloud routing upload, fabrication order or physical
hardware test has been performed.
