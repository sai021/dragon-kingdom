# Independent review of supplied Gemini suggestions

28 October 2026. Reviewed against current source, local KiCad 10.0.7 libraries
and manufacturer publications. Findings below distinguish verified faults from
design alternatives. Only the confirmed D3 wiring correction is implemented
in the circuit at this checkpoint. Enclosure remains deferred.

## 1. D3 pin swap: confirmed and corrected

TI SLVSAC2G section 5 and the local Power_Protection:TPD2EUSB30 symbol agree:
DRT pin 1 is D+, pin 2 D-, pin 3 GND. The previous generator exchanged pins
2/3. Corrected to {1:USB_DP_CONN, 2:USB_DM_CONN, 3:GND}; verify_design.py
now independently asserts this mapping, MPN and footprint. A lower clamp can
conduct on positive D- excursions with the former reversed connection.

The earlier netlist/pad checks established consistency with generator intent,
not manufacturer correctness; this defect demonstrates that limitation.

Source: [TI TPD2EUSB30, section 5](https://www.ti.com/lit/ds/symlink/tpd2eusb30.pdf).

## 2. USB 22-ohm resistors: reject proposed mandatory 0-ohm change

The cited current ESP32-S3 hardware checklist USB section recommends reserved
series resistors with initial 22/33-ohm values. It does not specify mandatory
0 ohms. Retain R5/R6 at 22 ohms, with tuning and host tests after routing.
There is no basis here for replacing them merely because another ESP32 family
or revision has different PHY guidance. R21 is a separate bootstrap-path link;
sharing a purchasing part would not establish its electrical suitability.

Source: [Espressif S3 USB guidance](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32s3/schematic-checklist.html#usb).

## 3. OVP clamp and latch: real design holds; leakage magnitude unverified

The direction of error is correct: D6 current through R55 raises the upstream
voltage required to reach U10's SENSE threshold. However, BZT52C6V2 has no exact
manufacturer selection in this BOM. Its 5-mA breakdown range does not establish
100-500 microamps at 5.0-5.2 V across temperature. Do not label those currents
as verified. The example Diodes data specifies reverse leakage at 4 V, not a
guaranteed 5.2-V/hot current. A qualified curve/model or revised sense circuit
is still required. High-current clamp voltage must also protect SENSE.

protection_screen.py now reports explicitly assumed leakage cases of 0, 1,
10, 100 and 500 microamps, including U10 input current. The former apparent
maximum excluding zener current is labelled accordingly, and the guaranteed
upstream threshold is null. These are sensitivity calculations, not a diode
model or a completed circuit repair.

TI TPS25983 section 7.3.8 confirms EN/UVLO below VSD resets its internal fault
latch. Therefore the external U10-to-EN path is not a latched OV cutoff, even
with RETRY_DLY grounded. Repeated cycling is possible if the monitored upstream
rail crosses both thresholds; it is not inevitable if that rail stays high.
An independent latched shutdown path, defined reset and fail-safe behaviour
through 3V3 loss must be designed and verified before routing release.

Sources: [TI eFuse section 7.3.8](https://www.ti.com/lit/ds/symlink/tps25983.pdf),
[example Diodes BZT52 family data](https://www.diodes.com/_files/datasheets/ds18004.pdf).

## 4. Low-side MOSFET RDS(on) sensing: valid alternative, not a verified fix

LM5145 supports both shunt and RDS(on) sensing. Removing the source shunt can
reduce loss and source-path parasitics. But changing modes requires a new ILIM
resistor and worst-case current-limit analysis using MOSFET resistance, gate
bias and temperature, plus the controller's different sensing behaviour. U9
and INA226 are downstream of the raw converter: they do not replace protection
of Q3/Q4/L2 or raw-output faults. Retain R47 for now; compare both approaches
before selecting a power-stage revision. Its stock conflict remains open.

Source: [TI LM5145 current limiting](https://www.ti.com/lit/ds/symlink/lm5145.pdf).

## 5. Input PMOS: concern valid; 10k alone is insufficient proof

Ignoring sink VOL and all dynamics, the divider gives |VGS| approximately
3.893 V with 22k and 4.318 V with 10k at a 4.75-V source. Neither reaches a
5-V RDS(on) test point; threshold voltage specifies onset at small current,
not adequate conduction at the load. A transistor guaranteed at the available
gate bias is preferable to approving a part based on VGS(th). Review together
with the already-open 30-V MOSFET / input-TVS clamp mismatch.

R1*C2 is 10.0 ms nominal, not 10.6 ms. C2 connects gate through R3 to the
downstream drain, so that product is not a guaranteed turn-off delay. Gate
charge, Miller action, source/drain trajectories, zener and controller output
state require transient review. R2 has not been changed speculatively.

Sources: [AOS AO4407A](https://www.aosmd.com/sites/default/files/res/datasheets/AO4407A.pdf),
[STUSB4500](https://www.st.com/resource/en/datasheet/stusb4500.pdf).

## 6. Passive cleanup and U7: mixed

- R7/R8 form a real series discharge/sense path. PD_SENSE_MID is simply their
  junction, not a disconnected net. A single resistor can simplify it, but
  changing 1.47k total to 1k also increases discharge current and resistor
  dissipation. ST specifies a 50-mA pin discharge limit; review resistance,
  pulse rating and discharge time rather than call this an electrical defect.
- R10/R12 terminate open-drain status outputs; their signals are not consumed
  by the MCU. They can be omitted if diagnostics are intentionally discarded.
  They are not hazardous dangling inputs or a release-blocking pin error.
- R51 is the IMON current-to-voltage load. It presently has no ADC consumer,
  so the feature is unused. Removing its termination requires a reviewed
  unused-pin treatment, not treating an analog current output like an unused
  open-drain status output. No unverified pin treatment is implemented.
- U7 powered-off output and partial-rail behaviour remain open. The proposed
  SN74LV1T34 translates levels, but Rev E provides input-leakage data rather
  than an output Ioff guarantee. It cannot be approved on the stated premise.
  Also, /OE gating alone cannot guarantee powered-off output isolation unless
  the selected buffer specifies it. Review exact Ioff-rated parts and power
  sequencing, including operation below U7's 4.5-V supply minimum.

Sources: [TI SN74LV1T34 Rev E](https://www.ti.com/lit/ds/symlink/sn74lv1t34.pdf),
[TI TPS25983 pin functions](https://www.ti.com/lit/ds/symlink/tps25983.pdf),
[STUSB4500 VBUS_VS_DISCH](https://www.st.com/resource/en/datasheet/stusb4500.pdf).

## 7. USB clearance and silkscreen: confirmed holds, not resolved

0.1944 mm still fails even a 0.20-mm minimum. Lowering the rule alone cannot
solve it; changing only solder mask cannot solve copper-to-hole clearance.
PCBWay is preferred, so JLC-specific capability cannot silently define the
process. Review a connector/land change or actual selected-fabricator capability.

The generator does move library silk graphics to fabrication layers and hides
references. Its comment promising explicit connector legends is not fulfilled
by actual J1-J8 legends. Orientation, polarity, connector/pin-1 and test-point
labels need deliberate, readable silkscreen before manufacturing release.
Blindly restoring entire library silkscreens during coarse placement can create
overlaps; add and inspect final marks with DRC after placement. No claim that
current silkscreen is assembly-ready is made.

## Rechecked CAD evidence

After correcting D3: ERC zero; 454 intended pin/net connections; 151 footprints
and 491 physical pads match. DRC remains four USB hole-clearance violations
and 371 unconnected items. Circuit, sourcing and routing gates remain false.
No hardware or switching-transient result is claimed. A CAD snapshot before
regeneration is ignored under .tools/v2-reference/a0-8-before-gemini-review/.
