# A0 circuit revision 2 - analytical design iteration

## Implemented in the native KiCad circuit

The converter now uses LM5145 external-shunt sensing (datasheet Figure 8-9),
instead of low-side MOSFET Rds(on). Q4 sources return through R47, a proposed
5 milliohm / 1% / 3 W WSLP25125L000FEA. R22 is 750 ohms and connects to the
shunt's source-side Kelvin node. C25 is 8.2 pF (about 6.15 ns RC).
Do not reconnect R22 to the switching node: that selects a different sense mode.

Nominal average current limit is now about 17.9 A. The selected datasheet
current-source/comparator/resistor corners give roughly 14.9-22.1 A before
shunt TCR and switching-frequency uncertainty. This is overload protection,
not an accurate 15 A limit. At some corners full 15 A operation can be limited.
An output eFuse/current monitor must be designed if a tighter hardware limit is
required. The existing F2 placeholder does not resolve this.

R47 dissipates about 0.84 W at a 15 A output and 20 V input, excluding ripple
contribution and temperature-dependent resistance. The resistor's 3 W catalogue
rating is subject to its mounting and derating requirements. Include this extra
loss in the final converter efficiency model; do not add it twice if a measured
efficiency already includes the resistor.

## Compensation screening

An averaged continuous-conduction analytical model uses the actual compensation
branch impedances, TI's 15 V/V feedforward gain, an LC power train and half-cycle
PWM delay. It sweeps 32 combinations of inductance, effective ceramic capacitance,
polymer capacitance/ESR and 5 A/15 A loads. The inherited network gave a minimum
screened phase margin around -15 degrees. This is a model warning, not measured
oscillation.

The circuit was retuned: R27 = 1.5k, C27 = 100n, R31 = 220 ohms, C29 = 2.7n.
Re-run tools/loop_screen.py for the current result. Its ideal-amplifier screen
gives about 66 degrees minimum margin and 6.6-17.2 kHz crossover across those
assumed cases. This does NOT establish stability: finite amplifier response,
component tolerances, real capacitor bias curves, layout parasitics, input filter,
light-load discontinuous operation and eFuse interaction remain unmodelled.
Do a switching simulation and pilot load-step/loop-injection measurements.

## PCB construction candidate

JLCPCB's published JLC04161H-3313, four-layer, 1.6mm construction is recorded in
checks/impedance-screen.json. It has 35um outer and 15.2um inner copper and
0.0994mm outer prepreg. The preliminary 0.15mm width/0.15mm gap estimate is close
to the USB 90-ohm target before soldermask and fabrication effects. This is a
starting geometry only. Native project default dimensions are not validated
USB impedance rules. No purchase or fabricator submission has been made.

For current capacity, do not confuse this one-ounce proposal with the earlier
two-ounce resistance example. Wider pours, parallel layers and reviewed via
arrays are needed. Stackup/fab confirmation is pending before final routing.

## Protection candidate reviewed but not fitted

TPS259823LNRGER provides a 7.6 V OVLO/current-limiting eFuse option for a 5 V
rail. TI lists current-limit min/max of 12.85/15.99 A at 100 ohms across the
specified temperature range. Its headline typical accuracy is not a guaranteed
15 A cap. Its package has separate INPUT and GND thermal pads: a generic
single-exposed-pad QFN footprint is incompatible. Do not add it with a guessed
footprint. Complete its land pattern, current-limit tolerance/derating, latch-off,
inrush/SOA and output-capacitance design before integrating it.

All D1/F1/F2 manufacturing holds remain. No routed copper, manufacturing package
or physical acceptance is claimed by this revision.

References:

- https://www.ti.com/lit/ds/symlink/lm5145.pdf
- https://www.vishay.com/docs/30122/wslp.pdf
- https://www.ti.com/lit/ds/symlink/tps25982.pdf
- https://jlcpcb.com/impedance
