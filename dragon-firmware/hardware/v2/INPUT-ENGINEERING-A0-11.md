# Input protection and wider latch package proposal A0-11

29 October 2026. Integration-ready proposal with explicit remaining sourcing,
transient and USB acceptance work. No shared CAD files were changed by this
independent review. Read PAUSED-CHECKPOINT-A0-10.md for the saved circuit state.

## Recommended input topology

Replace the AO4407A pair and passive gate divider with **TPS26631PWPR / C2866319** and its
manufacturer Figure 8-7 reverse-blocking network. Keep F1 and D1 at the USB
input. Feed **both** STUSB4500 supply/sense and the controller/converter from
the protected output. A 60-V PMOS substitution alone leaves the PD controller
exposed to the TVS's published 31/41-V clamp points.

Proposed nets and mapping (reference numbers can be assigned during integration):

- USB J1 VBUS -> VBUS_RAW; F1 -> VBUS_FUSED. Retain D1 to GND on the raw side.
- Main blocking Q1: TI CSD18540Q5B / **C86513**; source pins 1/2/3 to
  VBUS_FUSED, gate4 to FRONT_GATE, drain pins5/6/7/8 and drain thermal land
  to FRONT_IN. Manufacturer top view was visually checked; do not rely on
  the misleading reading order of PDF-extracted pin text.
- Fast gate-pulldown Q2: **Diodes 2N7002-7-F / C85049**, SOT23; gate1 to
  FRONT_DRV, source2 to VBUS_FUSED, drain3 to FRONT_GATE. Source is referenced
  to raw input, **not GND**. The exact Diodes part specifies 50pF maximum
  Ciss, 60-V VDS and +/-20-V VGS, meeting the Figure 8-7 small-FET criteria.
- U14: **TI TPS26631PWPR / C2866319**, IN1/2/3 to FRONT_IN; B_GATE4 to
  FRONT_GATE; DRV5 to FRONT_DRV; IN_SYS6 to VBUS_FUSED; UVLO7 to FRONT_UV;
  OVP8 to FRONT_OV; GND9 and thermal pad21 to GND; dVdT10 to FRONT_DVDT;
  ILIM11 to FRONT_ILIM; MODE12 open for latch-off; SHDN13 open for always-on
  via its internal bias. IMON14, FLT15 and PGOOD17 remain unconnected;
  **tie PGTH16 to GND permanently**. OUT18/19/20 to VIN_PD.
- Add local 100nF/50V from FRONT_IN to GND, close to IN pins, and appropriate
  protected-output bypass. Preserve existing VIN_PD bypass/buck-input capacitors.
- Change D4's input from VBUS_RAW to VIN_PD. Feed STUSB4500 VBUS_VS_DISCH
  through the reviewed discharge resistance from VIN_PD. Keep its external
  VBUS_DISCH path on VIN_PD. Leave VBUS_EN_SNK unused because the front end
  is always on; remove the obsolete PMOS gate network rather than retain
  floating PGATE/COMMON nets.

V2 firmware still must verify the actual PD contract/current before enabling
the matrix. Independent hardware buck UVLO and the integrated OVP latch remain.
This single-input design no longer needs the PD controller to operate a second
negotiated load switch: ordinary USB power can run the controller while LEDs
remain disabled.

## Scalar starting values

| Function | Proposed values | Screen / limitation |
| --- | --- | --- |
| Front UVLO | 249k top, 100k bottom, 1% | 4.188V nominal, 4.046-4.333V resistor/reference corners; internal device operating minimum remains 4.5V |
| Front OVP | 177k top, 10k bottom, 1% | 22.44V nominal, 21.579-23.326V corners before drift/leakage |
| ILIM | 3.32k 1% to GND | 5.422A nominal; scaled 3k table plus resistor tolerance gives approximately 4.992-5.860A, not a tested intermediate-value production guarantee |
| dVdT | 47nF, 10%, X7R to GND | About 1.064V/ms nominal; about 1.368V/ms maximum I/gain/C screen |
| MODE | Open | Latches after overload shutdown; recovery by power cycling or deliberate reset path |
| SHDN | Open | Internal bias permits always-on; do not tie to raw20V |
| PGTH | GND, PGOOD open | Keeps PGOOD low; disables fast transient recovery and, by section8.3.7.1.2, prevents activation of 2x pulse support |

Grounding UVLO or OVP selects the manufacturer's internal defaults, which are
unsuitable here: default UVLO is roughly 15V and would prevent 5-V boot. The
separate divider values above deliberately avoid those defaults. Leakage adds
up to roughly 37.4mV UV and 26.6mV OV through their top resistors at the
published 150nA magnitude; resistor temperature drift must be included too.

The approximately5.42-A limiter is a board fault screen, not permission to exceed the USB contract.
The source contract and cable still cap normal draw at 5A, and firmware must
budget losses/peripherals. At 5A, the integrated FET alone dissipates about
0.775W nominal or 1.325W using the 53mohm hot maximum screen. Thermal copper,
enclosure temperature and current derating remain pilot work. The external
blocking FET adds its own loss and must receive sufficient copper.

### TPS26631 pulse behaviour and why PGTH is grounded

TI section8.3.2 explicitly states that connecting PGTH to GND disables fast
fault recovery and keeps PGOOD low. Section8.3.7.1.2 states that 2x pulse
support activates only after PGOOD goes high; while PGOOD is low, current is
limited at IOL. The recommended permanent PGTH ground therefore suppresses
the 2x feature. This is a combined reading of two manufacturer statements;
verify it independently and on the pilot before treating the current envelope
as physically established. Do not later repurpose PGTH as a rail monitor
without redoing this review.

Independent second pass also visually checked Figure8-1: the PGTH comparator
feeds the PGOOD latch reset through the2us path and supplies Fast_Charge_EN.
PGTH=0 holds this comparator low, keeps the PGOOD output transistor on and
leaves Fast_Charge_EN low. This agrees with both prose sections; grounding the
external PGOOD output alone would not be an equivalent configuration.

If PGTH is instead driven high after startup, the part can permit up to2xIOL
for31ms maximum before returning to IOL. The conservative scaled upper
estimate11.720A for31ms is4.26A^2s; MODE=open does not prevent that pulse.
Current regulation itself can last202ms maximum before latch-off, except
where thermal regulation changes operation. At startup into a short, thermal
regulation can last2.9s maximum; MODE=open is not immediate cutoff.
Fast-trip remains a separate transient: TPS26631's threshold is3xIOL;
45-A hot-short response1us is typical, not a guaranteed peak-current ceiling.
Do not describe this front end as a strict5-A limiter, even with PGTH grounded.

## USB startup, unplug and downshift

The front end operates from 4.5V, and its driver boosts external-FET gate bias,
removing the former divider-limited PMOS drive. Use 4.75V as a starting source
corner, then account for cable, connector and F1 drop; operation below the
device's stated minimum is not established. With 50uF maximum protected
capacitance and the screened fastest slew, capacitor charging is about 68mA,
in addition to controller/peripheral startup load. This is not proof of USB
pre-enumeration compliance: boot profile, source advertisement and actual
current must be checked, including whether peripherals need deferred power.

The external reverse-blocking pair is required so protected capacitors cannot
feed the unplugged source or hold a source at the former20V during a downshift.
The STUSB4500 now senses the protected rail, so its discharge timing must be
verified against actual connector VBUS as well as VIN_PD. On downward PD
transition, the source can fall before protected VIN_PD; the PD discharge
paths must lower that local rail until the front end can reconnect to the new
source voltage. Do not omit discharge simply because the input is protected.

For 40uF and a single1.47k discharge path,20V to5V is about82ms ideally.
Other discharge paths, effective capacitance, tolerance and device behaviour
change this. Existing R7/R8 0603 pulse dissipation and R4 rating need review;
20V across1.47k is272mW total while active. Test detach,20-to5V negotiation,
hard reset, source brownout, no-PD host boot and reattachment.

## Footprints and sourcing

TPS26631PWPR uses **PWP0020T**, not an arbitrary HTSSOP20 exposed-pad land.
The primary drawing4224598/A shows20 pads1.50x0.45mm at0.65mm pitch,
row centres X=+/-2.9mm, Y=-2.925 through+2.925mm. Native adjacent copper
gap is exactly0.20mm. Pin1 is upper left,1-10 down left,11-20 up right.
Its solder-mask-defined thermal land21 has a2.96x2.96mm exposed opening;
the example underlying GND copper is3.4x6.5mm, mostly masked. A local
manufacturer footprint should implement these separate copper/mask/paste
dimensions. Do not select generic EP2.74x3.86mm or EP2.85x4mm as equivalent.
TI's125um stencil example has2.96x2.96mm paste opening; this and the optional
0.2mm thermal-via array require assembly approval for paste/plugging details.
Drawing page56 (zero-based PDF) was visually checked. The thermal pad metal
dimensions have a2.21-2.96mm x2.16-2.96mm package tolerance; do not confuse
that package-metal tolerance with the chosen board land.

CSD18540Q5B needs its **Q5B manufacturer land**, not a generic eight-pin QFN
chosen by package size. TI page9 shows a connected drain land with tabs and
separate source/gate lands; local construction should use those dimensions
and the recommended segmented paste pattern. Exact source: primary PDF
SLPS488B, section7.2, visually inspected and rendered in ignored reference files.

Public/indexed LCSC evidence: C86513 reported4,418 units; C85049 reported
252,840 units. C2866319 reports679 units and exact TI TPS26631PWPR identity.
Fresh parent/BOM review found TPS26630RGER C1850276 and TPS26630RGET
unavailable in sufficient quantities; do not integrate those alternatives.
Do not substitute
same-number clones. These quantities are not allocated inventory or assembly
approval, and lifecycle/stock should be refreshed before purchase.

## U11 wider-package correction

Use **TI SN74LVC1G74DCTR / C840104**. Indexed evidence reports611 units,
adequate for110 pieces if current stock agrees. The function/pin map is the
same as DCUR; this is TI **DCT0008A**,0.65mm pitch.

The current primary TI DCT0008A drawing proposes eight **1.1x0.4mm** lands,
row centres X=+/-1.9mm, Y=-0.975,-0.325,+0.325,+0.975mm. Copper gap is
0.25mm. Build a local manufacturer land from that pattern to retain the
0.20mm rule. Pin1 is upper left, pins1-4 down left,5-8 up right.

Native `Package_SO:SSOP-8_2.95x2.8mm_P0.65mm` is the relevant generic
package family, but its lands differ (1.6x0.3mm, X=+/-1.7mm,0.35mm gap).
It should not be represented as identical to the latest manufacturer land.
The generic3x3 VSSOP package is also not the DCT part's controlled land.

## Integrated latch/placement review

The29October generator was independently read after DCTR integration:
U11 pin1=LED_ENABLE,2=+3V3,3=NC,4=GND,5=POWER_PERMIT,
6=POWER_CLEAR_N,7=+3V3,8=+3V3. The footprint constructor produces the
exact recommended DCT pad sizes, row centres, ordering and0.25mm gap above.
The placement resolver avoids bounding-box collisions and reserves the
mounting-hole/identification areas. That is a valid coarse separation step;
it does not establish short bypass/clear paths, switching-loop geometry or
high-current thermal layout.

## Conditional charge screen and concrete bulk-capacitor improvement

Retain the recommended TPS26631 architecture, grounded PGTH and all exact
pin mappings above. In addition, reserve a populated protected VIN_PD bulk
capacitor, rather than depend entirely on biased MLCC capacitance. One exact
candidate is **Panasonic EEHZA1H470P / LCSC C454653**,47uF50V hybrid,
initial tolerance+/-20%,8mm diameter,10.2mm height,30mohm maximum ESR at
100kHz and1.8Arms rated ripple at100kHz. The manufacturer confirms these
values; LCSC exact listing exists but available quantity remains unconfirmed.
Use a Panasonic-validated land/assembly profile. The initial37.6uF minimum
does not include temperature, lifetime or measurement-frequency changes;
those require the full capacitor specification and operating envelope.

This addition improves transient margin but does not certify the28V limit.
For the current177k/10k1% divider, the maximum DC trip screen plus input
leakage is approximately23.353V before resistor temperature drift. With
Ceff_min=20uF, assuming an already established5.860A current limit for14us
gives deltaV=I*t/C=4.102V, reaching27.455V. That leaves only0.545V for
everything omitted. Assuming instead17.579A for4.5us followed by5.860A
for9.5us gives134.775uC and deltaV=6.739V, reaching30.092V.

Adding the hybrid's initial minimum to the20uF assumption gives57.6uF.
The same two conditional screens become1.424V and2.340V respectively,
or24.777V and25.693V starting at23.353V. Include ESR/ESL and local ceramic
placement in the actual waveform analysis. The17.579A value is3xIOL trigger
level, **not a guaranteed overshoot ceiling**, so even the improved screen is
not a protection guarantee. The4.5us specification applies to its stated
soft-short conditions; it is not a universal current-limit settling bound.

The47uF addition adds56.4uF at its initial upper tolerance. With the previous
50uF maximum capacitance assumption, the fastest1.368V/ms slew would charge
about106.4uF at146mA before controller load. A single1.47k discharge path
would take about217ms ideally from20V to5V at106.4uF. Recalculate with
actual R4/internal discharge paths and full capacitance corners before
selecting the final dVdt capacitor and accepting PD transition timing.

## Release limits

TPS2663's table names an OVP switch-turnoff delay of14us maximum at its
specified20mV overdrive, but the stated measurement endpoint is **FLT low**,
not an explicit maximum time to zero pass-FET current.
The static22.44-V threshold does not alone bound transient voltage at the
28-V-limited PD controller. Source pulse impedance, internal current-limit
response, bypass capacitance and turnoff parasitics must be analysed and tested.
Likewise D1's nominal41-V clamp point is not a universal peak guarantee:
define the surge envelope and check both60-V external FET and67-V controller
absolute limits, including layout overshoot. No completed switching, SOA,
thermal or USB-PD physical qualification is claimed by this proposal.
The presently supportable input-protection claim is bounded DC OV cutoff,
with improved transient engineering margin. A41V TVS pulse is a separate
qualification condition, not evidence that the PD-controller pins stay below28V.

## References

- [TI TPS2663 primary datasheet](https://www.ti.com/lit/ds/symlink/tps2663.pdf), especially sections8.3.2/8.3.7.1.2, Figure8-7 and PWP0020T drawing
- [TI CSD18540Q5B primary datasheet](https://www.ti.com/lit/ds/symlink/csd18540q5b.pdf)
- [Diodes 2N7002 primary datasheet](https://www.diodes.com/datasheet/download/2N7002.pdf)
- [STUSB4500 primary datasheet](https://www.st.com/resource/en/datasheet/stusb4500.pdf)
- [TI SN74LVC1G74 primary datasheet](https://www.ti.com/lit/ds/symlink/sn74lvc1g74.pdf)
- [TI DCT0008A primary drawing](https://www.ti.com/lit/ml/mpds049e/mpds049e.pdf)
- [Panasonic EEHZA1H470P manufacturer specification](https://industrial.panasonic.com/ww/products/pt/hybrid-aluminum/models/EEHZA1H470P)
- [LCSC C454653 exact bulk-capacitor listing](https://www.lcsc.com/product-detail/C454653.html)
- LCSC: [C2866319](https://www.lcsc.com/product-detail/C2866319.html), [C86513](https://www.lcsc.com/product-detail/C86513.html), [C85049](https://www.lcsc.com/product-detail/C85049.html), [C840104](https://www.lcsc.com/product-image/C840104.html)
