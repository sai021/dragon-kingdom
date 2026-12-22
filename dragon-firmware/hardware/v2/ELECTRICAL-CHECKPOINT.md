# Electrical screening checkpoint - 28 October 2026

Historical first-pass findings below refer to the earlier Rds(on) sensing and
compensation network. See [revision 2](POWER-REVISION-A0-2.md) for the changes now
implemented. Current numerical reports are in checks/power-screen.json and
checks/loop-screen.json; they supersede the original nominal current-limit model.

## What has and has not been checked

Native ERC and netlist comparison have passed. These only check the encoded
connections. The design still has no routed copper, no impedance-controlled
stackup, no converter-loop simulation and no physical test evidence.

`tools/power_screen.py` records first-order power calculations in
`checks/power-screen.json`. It explicitly separates assumed efficiency and
illustrative copper geometry from actual component specifications and CAD.

## Findings that affect the design

- The 75 W LED target needs approximately 86 W input under the screening
  assumptions. This supports a 100 W adapter requirement, but does not prove the
  real efficiency or sustained output in the enclosure.
- The draft LM5145 current-limit resistor is inherited from a 20 A reference.
  Using nominal Rds and sense current gives approximately 24 A average current
  limit, NOT 15 A. The existing circuit therefore does not enforce a hardware
  75 W ceiling. Rework and tolerance-check current limiting and fuse coordination.
- Nominal UVLO is approximately 17.62 V rising and 15.13 V falling. Combined
  reference/resistor tolerances must be accounted for. This is a voltage gate,
  not proof that a source has advertised a sufficient current contract.
- Inductor ripple is approximately 5.8 A peak-to-peak at nominal conditions;
  peak current is approximately 17.9 A at a 15 A load. Minus-20% inductance at
  21 V increases this. Saturation rating alone does not establish thermal rating.
- The converter alone could dissipate approximately 6.5 W at the assumed 92%
  efficiency. Its controller's overtemperature protection does not directly
  protect the external MOSFETs, inductor, panel or printed enclosure.

## Impedance and copper requirements

Espressif specifies USB differential impedance of 90 ohms +/-10%. Select the
board house's actual four-layer construction first, then calculate width/gap
with its dielectric thickness, Dk, finished copper and soldermask. Verify the
routed pair and reference-plane continuity. The draft project default width/gap
values are placeholders, not calculated impedance geometry.

For the 15 A power path, calculate resistance, voltage drop and temperature rise
of the complete path, including returns, vias, fuses, connectors and cables.
The script's 10 mm-wide, 70 um-thick copper example is a resistance calculation,
not an IPC-2152 temperature-rise result and not the current board's geometry.

The ESP32 module includes its RF feed and antenna. The main PCB's job is antenna
clearance and grounding per Espressif; it does not require guessing a new RF feed
line inside the module. NFC antenna mounting still requires a physical range test.

## Next engineering work

Resolve the protection part/footprint holds, model and redesign current limiting,
calculate the compensation network for the selected power train, and establish a
fabricator stackup. Only then finalise component placement and route power and
USB. CAD checks, numerical simulation, and pilot measurements must stay distinct.

Sources:

- https://www.ti.com/lit/ds/symlink/lm5145.pdf (equations, thresholds, sense current)
- https://www.ti.com/lit/pdf/SNVU545 (reference power train)
- https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32s3/pcb-layout-design.html

This checkpoint does not clear any manufacturing hold in DESIGN-REVIEW.md.
