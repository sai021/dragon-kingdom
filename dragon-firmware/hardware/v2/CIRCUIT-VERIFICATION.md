Current component revisions: see POWER-REVISION-A0-7.md. The20A F2 discussion
below records why that former selection was replaced by 25 A; thermal testing is
still required.

# Circuit verification and pilot acceptance

The native schematic is implemented. Circuit release remains **open**. An ERC
pass does not establish that the 75 W supply, protection or panel will work.
Run `tools/pre_route_check.py` with KiCad Python for the current CAD evidence.
It returns a nonzero status until the board gate passes. Its JSON records the
individual checks and preserves all unrouted connections.

Latest review: `REVIEW-REVISION-A0-8.md` and `checks/rail-review.json` identify
the raw-VBUS ADC powered-off path, input TVS/MOSFET coordination and LED-buffer
supply-margin holds. Input leakage and output powered-off behaviour are distinct.

## Completed computer checks

- Native KiCad electrical rules, exported pin/net comparison and physical
  footprint-pad/net comparison.
- Buck feedback and UVLO tolerance, inductor ripple/peak current, first-order
  loss and input-power budget, and preliminary current-limit corners.
- Averaged CCM loop sensitivity over inductance, assumed effective ceramic
  capacitance, polymer tolerance/ESR and load. This excludes finite error-amp
  response, DCM, switching parasitics and input-network interaction.
- Precision and backup overvoltage thresholds, protection loss, ADC divider
  voltage and output-fuse continuous derating sensitivity.
- Preliminary USB differential impedance calculation using a proposed
  manufacturer stackup. A fabricator field-solver result is still required.

The TI switching model parsed in ngspice, but the transient run did not complete.
There is no passed switching simulation or physical result.

## Component and fabrication findings

C38 is KEMET T520D227M010ATE018, 220 uF +/-20%, 10 V, 18 milliohm at
100 kHz/25 C, positive pad 1. The loop sensitivity currently covers 10–25
milliohm; this range is an assumption, not a guaranteed temperature envelope.
Ceramic DC-bias curves, polymer ripple/thermal limits and severe buck-fault
survival remain open.

The former 20 A F2 permitted 15 A only at the manufacturer's room-temperature 75%
continuous derating. A0-7 replaced it with 25 A Littelfuse 0456025.ER.
The operating screen still withholds approval of 15 A hot operation: the new
rating must coordinate with faults, copper, connectors and wires. The compact SCHURTER
UST1206 alternative specifies unusually heavy test copper for 20–25 A and has
not been adopted for this proposed stackup.

The minimum finished hole setting is now 0.20 mm, consistent with JLCPCB's
published multilayer capability and the ESP32 module footprint's thermal
drills. Default routing vias remain 0.60/0.30 mm. USB J1 retains its library
geometry and still fails the hole-clearance check; no exemption is applied.

## Work required before routing

1. Resolve F2 hot operation and fault coordination; select critical ceramic
   MPNs from effective-capacitance curves and verify compensation with those
   parts. Finish transient analysis with a supported model/simulator or record
   the remaining model limitation for pilot measurement.
2. Verify U10 sense-clamp leakage and maximum clamping voltage across current
   and temperature. Check fault response energy; a 5.20 V trip does not bound
   the panel voltage during a fast fault.
3. Verify USB J1 land pattern against the exact connector drawing and chosen
   fabrication process. Resolve its hole-clearance error with documented
   geometry/process evidence.
4. Verify actual panel power rating, supply limits, injection points and module
   harness voltage/pinout. Seller photos alone are insufficient.
5. Verify rail sequencing, buffer powered-off behaviour, USB-host startup
   current, and AP63203 operating components against manufacturer limits.

These are unresolved engineering tasks, not requests for permission to continue.
Power-stage stability and heating ultimately depend on routed copper. They
cannot all be established before routing.

## Pilot measurements after routing and assembly

Use a current-limited bench source, electronic load, oscilloscope, differential
probe/current probe as appropriate, and temperature probes. Begin without the
matrix; attach a panel only after protection checks. Save scope captures,
instrument settings, unit identity, source/cable and enclosure configuration.

| Measurement | Acceptance/evidence required |
| --- | --- |
| Unpowered inspection | Correct polarity, assembly orientation, no unintended rail shorts; account for charging capacitors in resistance tests. |
| 5 V USB startup | Controller boots, matrix remains disabled; measured input fits advertised source current in startup and steady state. |
| USB PD | Correct 20 V contract and cable current capability; reject insufficient contracts; test disconnect, brownout and renegotiation. |
| Rail startup/shutdown | Capture 3V3, buck EN, raw and protected matrix rail, PG and data; no unintended LED enable or damaging injection. |
| Static output load | Sweep 0, 1, 5, 10 and 15 A at valid input corners; panel voltage remains within the exact LED specification. |
| Load transients | Capture intended panel patterns and electronic-load steps, overshoot, undershoot and ringing. Verify loop margin with injection measurement where practicable. |
| Current limit/short | Measure trip/current limit and latch behaviour using a controlled fault fixture; verify recovery and no component damage. |
| Overvoltage | Controlled injected fault at the protected-stage input; capture peak panel voltage and shutoff time; meet the actual LED limits. Verify sense clamp survival separately. |
| Thermal | Enclosed steady load at intended ambient; log fuse, eFuse, switches, inductor, shunts, USB, power connectors and wire temperatures. Establish limits from the selected parts and enclosure material. |
| USB data | Programming, reset/recovery and enumeration with representative hosts/cables; impedance/compliance evidence appropriate to the product. |
| Peripherals | Microphone audio, PN532 tags through enclosure, touch through final wall, ambient sensor shielding/calibration, Wi-Fi with matrix installed. |
| Factory preparation | Supplier assembly and harness mating trial; identify every remaining manual solder step and provide a repeatable fixture/test record. |

The 100-board order follows a successful pilot and closed review. No physical
measurements have been performed in this workspace.

## Sources

- [KEMET C38 specification](https://search.kemet.com/download/specsheet/T520D227M010ATE018)
- [JLCPCB fabrication capability](https://jlcpcb.com/capabilities/pcb-capabilities/)
- [Littelfuse 451/453 data](https://www.littelfuse.com/assetdocs/fuse-451-and-453-datasheet?assetguid=533cd5cc-956c-4243-867f-6ab5a62f6ba1)
- [SCHURTER UST1206 data](https://www.schurter.com/en/datasheet/typ_ust_1206.pdf)
- [TI LM5145 data](https://www.ti.com/lit/ds/symlink/lm5145.pdf)
