# Paused at user request - 28 October 2026

Historical checkpoint: user resumed work on 29 October 2026. Read current
README.md, PROJECT-STATUS.md and checks/ for subsequent work and results.

User asked to pause if the PCB was not close to completion. It is not close
to an orderable pilot, so work is paused. All three review/sourcing agents were
interrupted. Do not interpret earlier A0-9 counts as the current board state.

## Saved integrated changes

- U7 is now TI SN74LVC1T45DBVR / C7843 with separate 3V3 and LED supplies,
  specified Ioff/zero-rail isolation, new bypass C51 and DIN pulldown R56.
- Removed raw-VBUS ADC divider R16/R17/C7; MCU module pad39 is unconnected.
  V2 must use the actual STUSB4500 PD contract/status. This removes the direct
  raw-VBUS path into the MCU; no legacy firmware was modified.
- U10 is TPS3700DDCR sensing through 120k/10k 0.1%25ppm resistors.
  D6 zener removed. U11 SN74LVC1G74DCUR adds an asynchronous fault latch;
  U12 TLV803EA29VDBZR adds POR/brownout reset; U13 SN74LVC1G08DBVR preserves
  MCU OFF control through AND(request, permit). U9 enable is driven from
  latch Q through 10k with a 100k pulldown rather than the LED rail.
  MCU pad34 reads POWER_PERMIT. See OVP-ENGINEERING-A0-10.md.
- J1 is JAE DX07S016JA1R1500 / C3197885 with its unchanged library land.
  A reviewed 0.25mm internal-locator rule is scoped to J1 pad relationships;
  the 0.50mm perimeter rule remains. Its 0.60mm NPTH slot needs fabrication
  process acceptance. See USB-CONNECTOR-REVIEW-A0-10.md.
- Guarded sourcing selections were merged from SOURCING-CANDIDATES-A0-10.json
  except the now-obsolete R55 entry. That independent file subsequently gained
  more candidates; compare before merging again. Never apply its old R55 value.
- protection_screen.py now checks exact latch pin/net topology, static divider
  tolerance/TCR and ideal event cases. It explicitly withholds a guaranteed
  peak LED voltage; analogue propagation and fault energy remain unresolved.

## Last executed checks

Generated 159 components, 88 nets, nine schematic pages. Native ERC zero;
pin/net and physical-pad mapping checks pass. All analytical scripts execute.
PCB remains **unrouted**, with **394 unconnected items and 42 DRC violations**.
These include new coarse-placement overlaps with J3, shorts/mask conflicts,
and U11's 0.15mm native pad gaps against the 0.20mm rule. They were not
suppressed. This is an intermediate development state, not a cleaner release.
The previous four USB4105 errors are superseded by the connector change.

Current CAD and reports are saved in kicad/ and checks/. Before regenerating,
the A0-9 CAD was copied to ignored
.tools/v2-reference/a0-9-before-safety-integration/.
Older schematic previews have not been refreshed for this integrated revision.

## Resume priorities

1. Independently verify the integrated circuit and replace U11's fine-pitch
   package or justify its process; resolve the new placement collisions.
2. Input architecture remains the original AO4407A design, with gate-drive
   and input-TVS/downstream-voltage coordination unresolved. Research found
   that merely choosing a 60V PMOS would still leave STUSB4500/AP63203 exposed.
   A TPS26630 front end with reverse blocking was being investigated; it is
   NOT integrated or approved. Do not copy an incomplete proposal into CAD.
3. Compare later sourcing-candidate updates for R20, TH1, R33, R47, J8 and L1.
   Shunts need manufacturer lands; L1 needs a new reviewed footprint.
4. Capacitor agent found Samsung CL21A226MAQNNN (C10/C11 family) marked NRND,
   with manufacturer-recommended CL21A226MAYNNN replacement. Exact LCSC
   replacement still pending. Current KEMET C38 data reportedly gives ripple
   3.5A at45C, 2.45A at85C and 0.875A at105C; verify latest primary sheet
   rather than older distributor mirrors. Do not treat these research notes
   as completed capacitor/loop approval.
5. Complete circuit, sourcing, assembly/process review, then actual placement,
   routing, manufacturing checks and a physical pilot. Enclosure stays deferred.

No order, Gerber release, hardware powering or firmware flashing occurred.
No commit was made; preserve unrelated working-tree files.
