Historical revision: see POWER-REVISION-A0-7.md for current F2, L2 and R29.

# A0 revision 5: 15 A-capable protection candidate and rail cutoff

The previous TPS259823LNRGER is superseded. Its 110-ohm setting would have
limited a nominal 12 A load; its fixed 7.6 V OVLO could not protect the 5 V
LED rail. The current schematic instead uses TPS259830LNRGER, a 20 A-class
active-current-limit eFuse with the same TI RGE0024M split-exposed-pad
package. The new part's pin 12 is OVLO; this is a functional pin-map change.
Its 82-ohm 1% ILIM resistor targets about 18 A. TI specifies a 16.3 A
minimum at 84 ohms over the stated conditions, and the 82-ohm resistor's
1% maximum is 82.82 ohms. This is a first-order monotonicity comparison,
not a guaranteed complete 82-ohm tolerance specification or thermal rating.
The device remains configured for active current limiting and latch-off.

R53/R54 (39.2k/10k, both 1%) set the eFuse's own OVLO to about 5.95 V
nominal. Including TI's 1.10–1.25 V threshold spread and the resistor
corners gives 5.33–6.25 V. This is gross-fault backup only.

U10 TPS3702CX50DDCR is a separate precision overvoltage supervisor powered
from 3.3 V. SET high selects its 5.20 V rising threshold (5.153–5.247 V
using the specified ±0.9% threshold accuracy). Its open-drain OV output
pulls the eFuse EN node low on a sensed fault. R55 is a 1k, 0.5 W series
sense resistor and D6 is a 6.2 V zener to limit U10's SENSE voltage during
a severe buck fault. The zener's leakage at the trip point, maximum clamp
voltage/current, supervisor delay and eFuse shutdown delay require specific
part and bench validation. A static threshold calculation cannot guarantee
the LED rail never overshoots the panel's actual maximum voltage.

R29 was reduced from 20k to 19.4k to target 4.863 V at the buck output
before the shunt, fuse, eFuse and cable drops. With the LM5145's ±1%
reference specification and assumed ±1% feedback resistors, the static
setpoint range is about 4.734–4.994 V. The smallest calculated gap to the
supervisor trip is 0.159 V before ripple, load-step overshoot, component
leakage or layout effects. The 32-case idealised CCM loop screen still has
about 65.2° minimum screened margin; this is not a switching simulation.

R22 was increased to 866 ohms. The simplified LM5145 shunt current-limit
corner screen now spans about 17.0–24.7 A average at the assumptions in
`checks/power-screen.json`. It excludes shunt TCR, switching-frequency
variation and dynamic fault behaviour. The high corner raises possible
fault energy; validate MOSFET/inductor thermal limits and coordinate with
F2 and the eFuse. The current sense shunt is still 5 milliohms.

F1 was changed to the Littelfuse 0453010.MR 10 A / 125 VDC backup fuse.
At the estimated 4.30 A input, nominal cold loss is about 0.10 W. Its
larger rating gives more hot continuous-operation margin than the former
6.3 A candidate, but the USB-PD source and connector still establish the
normal 5 A maximum. F1 is not intended to regulate normal current; available
fault current, opening energy and hot operation need verification. F2 remains
the 20 A candidate and has no established 15 A hot-operation margin.

Sources inspected:

- [TI TPS25983 datasheet Rev C](https://www.ti.com/lit/ds/symlink/tps25983.pdf), pin table, current-limit and OVLO specifications, RGE0024M drawing.
- [TI TPS3702 datasheet Rev A](https://www.ti.com/lit/ds/symlink/tps3702.pdf), pin table, CX50 SET-high threshold and accuracy.
- [TI LM5145 datasheet](https://www.ti.com/lit/ds/symlink/lm5145.pdf), feedback reference and shunt current-limit method.
- [Littelfuse 451/453 datasheet](https://www.littelfuse.com/assetdocs/fuse-451-and-453-datasheet?assetguid=533cd5cc-956c-4243-867f-6ab5a62f6ba1), electrical and temperature-derating data.

No fault injection, thermal test, switching simulation, fabrication or
physical panel test has been performed. The board is still unrouted.
