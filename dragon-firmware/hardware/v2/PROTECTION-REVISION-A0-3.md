# A0 revision 3: output protection and verified footprint dimensions

Historical circuit checkpoint. Revision 5 replaces U9 with TPS259830LNRGER,
adds U10 and changes the power setpoints. The current BOM and
`PROTECTION-REVISION-A0-5.md` take precedence.

## Changes implemented

D1 now uses a local ST QFN-2 land pattern instead of the incompatible SOD-323
placeholder. It follows ST DocID029556 Rev 2, Figure 10: pads 0.55 x 0.80 mm,
1.25 mm centre spacing, 0.70 mm copper gap. Pin 1 is the cathode connected to
VBUS; top-view pin 1 is on the right in the specified orientation. ST's Figure 1
shows the underside; Figures 1 and 12 must not be mixed when defining rotation.

U9 TPS259823LNRGER is now in series after F2 and before the matrix rail. Its
local footprint follows TI RGE0024M drawing 4223975/B, 03/2018. The 24 perimeter
pads are 0.575 x 0.24 mm at 0.5 mm pitch with 3.825 mm opposed pad-centre span.
Pad 25 is INPUT (2.7 x 1.45 mm); pad 26 is GND (2.7 x 0.85 mm). They are
separate copper areas, never a common generic QFN exposed pad. Paste apertures
follow the manufacturer example; assembly-house stencil review and thermal vias
remain pending. tools/make_protection_footprints.py reproduces both footprints.

The eFuse is configured as follows:

- Active current limiting, 110 ohm 1% ILIM resistor: about 13.38 A nominal under
  TI's Equation 4. This does not support an unconditional 15 A continuous claim.
- RETRY_DLY grounded: latch off after an overcurrent/thermal fault. Firmware can
  power-cycle the existing converter-enable control to recover after diagnosis.
- ITIMER open: fastest overload response, no external blanking interval.
- NRETRY and LDSTRT grounded as specified for unused functions.
- 10 nF dVdt capacitor: about 0.46 V/ms nominal, about 10.9 ms to ramp to 5 V.
  Actual capacitance, attached matrix capacitance and start-up SOA need checks.
- IMON terminated with 820 ohms; INA226 remains the separate sampled current
  measurement. EFUSE_PGOOD is connected to ESP32 GPIO40 (module pin 33).

## Limits that remain open

This is a proposed protection configuration, not a verified 75 W rating. A
conservative operating profile should stay below the minimum trip current after
all tolerances. A preliminary 12 A / 60 W software profile is an engineering
starting point, not an accepted product brightness specification. If full 15 A
continuous operation is required, revise device/setpoint and protection margins.

The 7.6 V eFuse OVLO is too high to protect WS2812B LEDs against every regulator
overvoltage fault. Independent cutoff around the actual panel's permitted supply
range must still be designed. It is incorrect to claim the eFuse closes that hold.

Revision 4 selects candidate fuse parts and a manufacturer-matching footprint;
temperature derating and time-current coordination remain open. Input PMOS
inrush/SOA, TVS clamp coordination and USB transient
behaviour remain open. No reverse-current protection is assumed from the eFuse.

R47 and the eFuse add loss and change supply dynamics. The previous loop screen
only models the converter upstream of the protection stage; it does not prove
the downstream eFuse/matrix transient stability, fault interaction or thermal
performance. Both need detailed simulation and pilot measurements.

The native board remains unrouted. Dimensions are checked from manufacturer
drawings; fabrication process, paste/rotation and assembly validation are pending.

## Sources inspected

- ST ESDA25P35-1U1M DocID029556 Rev 2, pp. 1 and 5, manufacturer datasheet
  rehost: https://atta.szlcsc.com/upload/public/pdf/source/20210601/49D034E3356B5DC05DB33530BEA776A7.pdf
- Current ST product information: https://www.st.com/en/protections-and-emi-filters/esda25p35-1u1m.html
- TI TPS25982 Rev D, pin table, mode table, Equation 4, dVdt equation and
  RGE0024M drawing: https://www.ti.com/lit/ds/symlink/tps25982.pdf

Manufacturer drawings are dimension references, not instructions or authorisation
to order parts, change protection policy, or release this board.
