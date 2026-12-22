# A0 engineering review - 28 October 2026

This is a native KiCad circuit and initial four-layer placement, not a finished
PCB. Copper routing, ground planes, switching-loop placement and production
release remain outstanding. No Gerbers or purchasing package is released.

The current circuit includes the subsequent [revision 2 power changes](POWER-REVISION-A0-2.md),
[revision 3 output protection](PROTECTION-REVISION-A0-3.md), and
[revision 4 fuse candidates](FUSE-REVISION-A0-4.md), followed by the current
[revision 5 protection changes](PROTECTION-REVISION-A0-5.md). Historical reference
values and placeholder-footprint notes below are superseded by those revisions
and the current generated BOM/netlist. Manufacturing holds remain open.

## Architecture and calculations

USB-C input uses STUSB4500QTR with common-source back-to-back AO4407A switches.
Its internal CC terminations are used; do not add ordinary 5.1k resistors in
parallel. Configure and verify STUSB4500 NVM during factory test: PDO1 5 V,
PDO3 provisionally 20 V / 5 A. Firmware must read the actual negotiated contract,
including current, before enabling the LED supply. POWER_OK3 alone is insufficient.
Adapter/cable capabilities and fallback operation require physical verification.

AP63203 provides the independent 3.3 V controller rail. LM5145 and external
MOSFETs form the provisional 5 V matrix converter. The enable node has UVLO and a
normally-on MOSFET clamp, biased from VIN_PD. The MCU releases the clamp with a
second transistor. Reset/unpowered MCU therefore holds LED conversion off.
This is a circuit-level design intention, not an observed hardware result.

75 W / 5 V = 15 A. With 92% assumed conversion efficiency and 4 W reserved for
controller/peripherals, input is approximately 85.5 W, or 4.28 A at 20 V.
Efficiency is an estimate. A nominal 100 W adapter/cable provides headroom;
65 W input cannot provide the same 75 W output. Budget must be reduced dynamically.
The 1 milliohm shunt dissipates 0.225 W at 15 A; use Kelvin routing and >=1 W rating.
NTC sensing complements converter thermal protection; trip thresholds need testing.

The main converter starts from TI's 5 V / 20 A reference. It is NOT a drop-in
validated 20 V design: the reference input range is 24-72 V and its full-current
thermal examples use airflow. Our UVLO, inductor and input filter differ.
Recalculate compensation, current-limit tolerance and transient response, then
verify on a small pilot. The EVM's current rating is not our enclosure rating.

## Specific outstanding electrical work

1. D1 has a local manufacturer-dimensioned footprint; verify rotation, paste,
   TVS clamp coordination and assembly-house acceptance before routing/release.
2. F1/F2 have selected candidate Littelfuse 453 parts and matching footprints.
   Hot continuous-current derating, available fault current and time/current
   coordination remain open. F2 is backup to the eFuse, not a precise 15 A cap.
3. Validate the input switch hot-plug SOA, inrush/slew, discharge and gate clamp.
   Check compliance of total pre-contract capacitance and USB2 protection.
4. Recalculate the converter for actual 20 V PD tolerance and 0-15 A loading.
   First-order power and idealised loop screens exist, but no switching-level
   simulation or measurement. Check inductor saturation, MOSFET losses,
   effective capacitance, ESR, loop compensation, current-limit drift and PCB
   temperature with actual parts and routing.
   Revision 5 targets 4.86 V before output-path drop and raises shunt-mode
   current-limit setpoint; its high fault-current corner needs specific review.
5. Check LED buffer inputs while its 5 V rail is absent; enforce data-low
   sequencing or select a buffer with the necessary powered-off specification.
6. PN532 breakout supply voltage and available IRQ/reset pins are unverified.
   A0 J7 is explicitly 3.3 V; do not connect a 5 V signal to ESP32 pins.
7. Verify microphone/module harness pinout and decoupling at the remote modules.
8. Verify AP63203 component selection and controller startup budget on a USB host.
   Existing 400 mA firmware ceiling remains unchanged on existing hardware.
9. Verify the precision overvoltage supervisor's zener leakage/clamp, buck
   load-step overshoot, fault shutdown delay and residual output-capacitor
   energy. The static 5.20 V threshold is not a guaranteed LED voltage maximum.

## Placement and manufacturing work

- 110 x 110 mm main outline plus a 26 x 15 mm antenna tongue is a proposal for
  the NEW enclosure. The matrix envelope is drawn separately. These are not
  measurements of the supplied panel's mounting-hole centres.
- Confirm antenna clearance from matrix copper, NFC coil, cables and enclosure.
- Replace grid placement with actual local switching loops, Kelvin return,
  capacitor placement and a four-layer stackup with reviewed current capacity.
- Route high-current power and returns, then USB2 differential pair and signals.
- Resolve native DRC, including remaining courtyard, silk and drill constraints.
  Do not exclude unconnected nets to obtain a misleading clean report.
- Verify connector mating parts, contact/wire derating and two matrix power feeds.
  These two feeds share a single converter; independent converters must not be
  paralleled into a panel whose 5 V rails are common.
- Plan factory-fitted sockets and supplier-assembled harnesses. Current BOM has
  blank generic passive MPNs; it is not an assembly-house purchasing BOM.
- Generate final assembly drawings, placement, BOM, Gerbers and drills only
  after resolving electrical/footprint holds and completing routing/DRC.
- Build a small pilot before the intended 100 units. Physical electrical, thermal,
  USB, touch, ambient-light, NFC and RF acceptance are all pending.

## Evidence limits

KiCad parses and plots the schematic. Native ERC is recorded in checks/erc.rpt.
The exported netlist is checked against intended pin/net definitions by
tools/verify_design.py. PCB DRC is recorded unfiltered, including unrouted items.
These are CAD checks only: no circuit has been fabricated, powered or measured.
No existing device firmware was changed or flashed.

## Manufacturer references

- https://www.st.com/resource/en/datasheet/stusb4500.pdf (PD controller)
- https://www.aosmd.com/sites/default/files/res/datasheets/AO4407A.pdf (input switches)
- https://www.diodes.com/assets/Datasheets/AP63200-AP63201-AP63203-AP63205.pdf
- https://www.ti.com/lit/ds/symlink/lm5145.pdf (converter/controller)
- https://www.ti.com/lit/pdf/SNVU545 (reference circuit and thermal limitations)
- https://documentation.espressif.com/esp32-s3-wroom-1_wroom-1u_datasheet_en.pdf
- https://invensense.tdk.com/wp-content/uploads/2015/02/INMP441.pdf
- https://www.nxp.com/docs/en/user-guide/141520.pdf (PN532 interfaces)

Datasheet copies and CAD runtimes remain under ignored .tools/. Seller images
were visually inspected; current seller listings could not be independently read.
