# Compact protection engineering A0-12

30 October 2026. The accepted design is60x50mm maximum,15V3A/45W total
USB input and approximately7A LED output. This replaces the earlier100W,
20A-output architecture. Companion JSON contains37 explicit components with
references, exact MPN/LCSC, nets, pins and footprints for integration. No shared
CAD was edited by this review.

## Selected compact topology

USB VBUS ->4A Littelfuse0451004.MRL/C27515 F1 ->VBUS_FUSED.
**TI TVS1800DRVR/C2649846** D1 connects that fused bus toGND:
IN4/5/6, GND1/2/3 and EP7. Its18V stand-off accommodates the15.75V normal
PD maximum. Manufacturer maximum clamp is24.7V for the stated35A8/20us
pulse at125C, below the next device's28V absolute limit before PCB inductive
overshoot. This is an actual coordinated component choice, not a claim that
every USB transient is bounded to24.7V. The lower-voltage ESDA17P20 was
rejected because its actual stand-off is15V and the family was obsolete.

**TPS259470ARPWR/C3662799** U14 integrates input current limiting,
adjustableOVLO, slew control and true reverse blocking in2x2mm RPW.
Pins:1UVLO,2OVLO,3AUXOFF(NC),4FLT(NC),5IN(VBUS_FUSED),
6OUT(VIN_PD),7DVDT,8GND,9ILM,10ITIMER(NC for fastest response).
23.2k/10k1% UV divider gives3.984V nominal for5V USB boot.
137k/10k1% OV divider gives17.64V nominal; initial resistor/reference
screen is approximately17.06-18.33V including0.1uA leakage, before resistor
temperature drift. The15.75V normal maximum is below that window.
RILM=1.05k1%, loaded by telemetry, gives approximately3.205A nominal.
Use3.3nF50V DVDT and local1uF50V input/output bypass. This selects the
stocked auto-retry variant explicitly; it is not a latched front-end.

VIN_PD feeds the STUSB4500 supply and VBUS sensing/discharge paths, the
3V3 supply and the integrated main buck. STUSB4500 is configured for15V3A,
and firmware must validate the actual contract before enabling LEDs. Its
VBUS_EN_SNK need not operate a second redundant input switch. Reverse
blocking means retained local capacitance must discharge through the reviewed
PD discharge resistors during downshift/detach; source voltage falling does not
itself discharge the protected rail. Verify5V boot,15V negotiation,hard-reset,
downshift and reattachment with the actual adapter and cable.

The buck RAW rail feeds **TPS259480AYWPR/C22421991** U9 directly; F2
and external current shunt are omitted. U9 then feeds LED_5V and the matrix.
It supplies true reverse blocking, active current limiting, adjustableOVLO and
inrush control in2.43x1.74mm PowerWCSP. Pins1EN,2OVLO,3SPLYGD,
4FLT,5/12IN,6/11OUT,7DVDT,8GND,9ILM,10ITIMER(NC).
604ohm1% ILM resistor gives approximately8.003A before telemetry loading,
8.047A with the selected loaded network. TI's604ohm table minimum is7.2A
before added resistor tolerance. Normal7A therefore has modest current-limit
margin that must include temperature and load transients.

Use1k from LED_ENABLE to U9 EN with100k EN pulldown. The converter's
own default-off enable circuit follows the integrated compact power proposal;
no old external comparator, reference, fault latch or LTC7001 stage carries over.
Unexpected FLT/PG/current/voltage events require a firmware fault-off state and
explicit recovery. That policy is required future firmware behavior, not a claim
that it has been implemented or physically tested.

## Output OVP and behavior limits

Output OVLO top resistance is33.2k0.1%25ppm plus549ohm1%100ppm,
with10k0.1%25ppm bottom:5.24988V nominal at the1.2V reference.
TI's1.18-1.23V comparator limits give initial corners5.15384-5.39005V.
A conservative independent100C resistor excursion plus0.1uA input leakage
widens the engineering screen to approximately5.13-5.42V. Normal converter
maximum4.87V plus an assumed250mV load step is5.12V: nuisance-trip
margin is therefore tight at the pessimistic corner. Confirm actual load steps
and apply sensible brightness slew control; do not call250mV a measured bound.

U9's OVLO response is **1us typical, with no maximum in its table**. It cuts
power while overvoltage exists and automatically recovers after it clears.
Its short/overcurrent response is also not a manual hardware fault latch.
The selected A variant retries thermal faults. Do not describe this compact
circuit as latched protection or as a guaranteed5.5V LED-terminal limiter.

A simple sensitivity illustrates the limit. For15.75V stiff input,3.3uH minus20%
=2.64uH,4.7874V initial rail, and ideal constant30uF RAW capacitance,
the interval from5.25 to5.5V is0.54-0.63us for initial net capacitor current
7A or0A. One microsecond after5.25V, RAW reaches approximately5.67-5.74V.
For56.8uF the interval is0.80-0.87us and the1us result is5.54-5.57V.
These are lossless LC sensitivity results, not actual matrix-terminal waveforms,
and even use the nominal threshold rather than its upper corner. They show why
this design cannot inherit the old5.5V guarantee. Actual panel voltage limits
remain unverified; fault injection and stability testing remain pilot requirements.

Raw capacitors retain25/35/50V ratings. An unloaded high-side-short LC can
overshoot the15.75V source toward2Vin-Vinitial≈26.7V; that is why the20V
absolute TPS25981 was rejected despite its smaller low-loss package. The chosen
TPS25948 has23V operating/28V absolute limits. That improves the fault envelope
but does not qualify layout ringing or sustained operation above23V.

## Telemetry replaces INA226

**TMUX1511RSVR/C2673275** U6 safely gates three analog measurements
to the MCU when3V3 exists. Channels are outputILM, output voltage and inputILM;
fourth channel is disabled/unused. UQFN pins1/4/11=supervised ESP_EN enable channels,
15=GND disables channel4;16VDD=3V3,8GND,7/12NC.
S1=pin2,D1=3;S2=5,D2=6;S3=10,D3=9;S4=14,D4=13.
Do not use the TSSOP pin numbering. Supply bypass is100nF.

Each ILM pin has10k series resistance before the switch.100nF filters are on
the **mux source side**, after the10k resistors;100k pulldowns alone are on
the MCU side. This isolates the large filter capacitance
from ILM, for which TI requires local parasitic capacitance below50pF.
The resistor loading must be modeled:

| Channel | Effective ILM resistance | Nominal ADC scale |
|---|---:|---:|
| Output604ohm,133uA/A gain |604||(10k+100k)=600.702ohm|72.630mV/A|
| Input1.05k,182uA/A gain |1050||110k=1040.072ohm|172.085mV/A|

Both scales include the100k/110k attenuation, before switch resistance.
At initial charging, each100nF looks transiently like a short after the10k:
output604||10k=569.6ohm raises nominal limit to approximately8.49A,
and input1050||10k=950.2ohm raises nominal limit to approximately3.51A.
Steady limits return to8.047A/3.205A. This dynamic loading and millisecond
monitor settling must be included in startup/load-step validation; the telemetry
is not an instantaneous current-budget interlock. Keep ILM pad/trace parasitics
under50pF even though the larger capacitor is isolated through10k.
TPS25948 output gain is116-149uA/A over3-8A, about-12.8/+12.0%
around133. TPS25947 input gain is165-200uA/A over1-5.5A. Use conservative
budget margins and ADC calibration; neither is precision metering. Below those
current ranges the specified gain bounds do not apply. Disabled outputs tend
toward the grounded resistor network; firmware must treat disabled-state readings
as an offset/noise check rather than infer accurate low current from them.

LED voltage divider is150k/10k, with another100k ADC-side pulldown.
Powered ratio is17.5, not the unloaded16:4.7874V reads about0.274V.
When the switch is powered off, the100k ADC load is isolated and the input
reverts to the16 ratio. Even a30V sensitivity produces only1.875V nominal
at the unpowered mux input, below its3.6V protection range with tolerance.
TMUX specifies up to2uA powered-off leakage over its3.6V input range, so
100k MCU pulldowns limit static residual ADC voltage to about0.2V. Review
rail-collapse/filter-capacitor discharge waveforms separately; static Ioff does
not establish every power-down transient.

The accepted brownout improvement reuses **TLV803EA29VDBZR/C5797611**
U12 with V pinout RESET1=ESP_EN,VDD2=3V3,GND3. Its open-drain output
uses existing R18 pullup; old1uF C12 is removed because the supervisor already
provides130-270ms release delay. A large C12 would also slow its asserted
output and invalidate a fast-clear assumption. Three TMUX enables follow
ESP_EN rather than supply directly. Manual reset therefore also isolates ADCs.

This is an ordinary-brownout improvement, not an instantaneous disconnect:
the supervisor specifies50us maximum assertion only under its10% overdrive,
10pF output-load conditions. TMUX control-to-off is55ns maximum atVDD>=2.5V
and80ns below2.5V. Lowering the voltage measurement gives useful headroom
for controlled rail fall, for example10mV/us with a small RESET load. However,
the final circuit places all100nF filters on the mux **source** side, including
the voltage divider's filter. Opening the mux therefore isolates the retained
filter energy from ADC pins; ADC-side100k pulldowns discharge only small
pin/trace capacitance. This removes the earlier10ms ADC energy-retention gap.
Verify power-transition waveforms and charge injection, particularly abrupt3V3
shorts; do not convert this conditional measure into an absolute claim.

## Fuse, layout and sourcing decisions

F2 is omitted for the compact pilot because the output eFuse plus converter
OCP provides component protection and the harness/contacts are rated10A.
This saves area, resistance and roughly several tenths of a watt at7A.
F1 protects the input side; it does **not** independently protect the higher-current
post-conversion output. TPS25948 datasheet still lists UL2367 and IEC62368
recognition as **planned**, so this is not a certified-fuse-replacement claim.
If a certified/single-fault output-fuse requirement is later established, revisit
the populated output fuse and thermal budget explicitly.

Owned `tools/make_compact_protection_footprints.py` produces four controlled
lands; all loaded in KiCad. YWP0012A has eight outer signal pads and four
inner power pads. Merge IN5/12 vertically and OUT6/11 vertically and escape
those columns upward/downward; signals escape outward. No inner signal
ball, trace-between-ball, microvia or via-in-pad is required. Minimum native
copper gaps are0.225mm YWP,0.20mm RPW,0.20mm RSV and0.25mm DRV.
The PowerWCSP75um stencil and solder inspection still need factory acceptance.
TVS EP7 is GND; generic DRV outline necks must not short it to IN4/6.

7A output conduction loss is approximately0.60W using12.2mohm typical,
or0.98W using the20mohm hot-resistance screen (table test at3A).
Input3A loss is about0.25W typical/0.41W using45mohm hot maximum.
These add to converter, inductor and logic heat on the60x50mm board. Copper,
ambient temperature and enclosure thermal performance remain physical work.

The companion sourcing JSON records inventory timestamps, not reservations.
The selected protection and mux parts each had enough JLC available stock for
110 pieces at the recorded check. Exact passives now have explicit MPN/C codes
in this proposal; use those identities rather than a generic family name.

## Primary references

- [TPS25947 RevC](https://www.ti.com/lit/ds/symlink/tps25947.pdf): pin table, true reverse blocking, threshold/gain limits and RPW drawing.
- [TPS25948 RevD](https://www.ti.com/lit/ds/symlink/tps25948.pdf): pin table, auto-recovery, gain/current limits, typical-only timing and YWP drawing.
- [TVS1800](https://www.ti.com/lit/ds/symlink/tvs1800.pdf):18V stand-off, clamp conditions, pins and DRV drawing.
- [TMUX1511 RevB](https://www.ti.com/lit/ds/symlink/tmux1511.pdf): RSV pins, powered-off3.6V protection and leakage.
- [TLV803E RevJ](https://www.ti.com/lit/ds/symlink/tlv803e.pdf): V pinout, threshold, reset delay and assertion load/overdrive conditions.
- [Yageo RT primary series](https://yageogroup.com/content/datasheet/asset/file/PYU-RT_1-TO-0-01_ROHS_L): precision divider family.
- [Yageo3.3nF exact part](https://yageogroup.com/download/specsheet/CC0603KRX7R9BB332): C47/C58.

No order, hardware operation or physical qualification was performed. This is a
complete compact integration proposal with explicit performance limits.
