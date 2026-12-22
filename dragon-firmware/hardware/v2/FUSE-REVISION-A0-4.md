# A0 revision 4: candidate one-time fuses

F1 and F2 now have selected candidate parts and a matching manufacturer land
pattern. This is a circuit/BOM/placement change, not a released protection
design. Both use the official KiCad `Fuse_Littelfuse-NANO2-451_453` footprint,
whose 1.96 x 3.15 mm pads and 2.455 mm half-spacing correspond to the
manufacturer's recommended copper pattern. Confirm the exact ordering suffix
and assembly-house land-pattern preference before purchasing.

| Location | Candidate | Rated current / voltage | DC interrupt rating | Nominal cold resistance | 8 ms nominal melting I²t |
| --- | --- | --- | --- | --- | --- |
| F1, USB/PD input (revision 4 candidate, superseded by revision 5) | 045306.3MR | 6.3 A / 125 VDC | 400 A at 32 VDC; 50 A at 125 VDC | 9.6 mΩ | 9.17 A²s |
| F2, buck output before eFuse | 0453020.MR | 20 A / 65 VDC | 400 A at 32 VDC; 150 A at 65 VDC | 2.44 mΩ | 154 A²s |

The first-order 75 W calculation gives about 4.30 A at 20 V before these fuse
losses are folded into the power budget. F1's 25% standard continuous-current
derating leaves 4.725 A at 25 °C, only about 0.42 A above that estimate. The
manufacturer specifies *additional* derating with temperature. The enclosure,
adapter tolerance, actual converter efficiency and power draw may eliminate
that margin. At 15 A, F2 is exactly at 75% of its 20 A rating at 25 °C, with
no hot margin. These candidates therefore do not justify a 75 W continuous
rating. Initial 12 A / 60 W operation is still only a proposed pilot setting;
F1 must also be rechecked at that setting using measured efficiency and ambient.

Cold-resistance arithmetic suggests ~0.18 W at F1 for the estimated 4.30 A
and ~0.55 W at F2 for 15 A. These are not thermal predictions: the published
resistance is measured at 10% of rated current and 25 °C. Hot resistance and
heat flow into nearby PCB copper and the enclosure remain to be measured.

The 20 A fuse is backup protection, not a precise 15 A electronic limit.
The manufacturer's 200% opening specification allows up to 20 seconds for
12–20 A parts, and it does not establish opening time at a smaller overload.
The eFuse is the proposed current limiter. Fault-energy coordination between
the source, PMOS input switches, buck converter, eFuse, fuse, connector and
wiring remains open. Available fault current must be checked against the
interrupt ratings for the actual USB-PD source and PCB conditions.

Source: [Littelfuse 451/453 Series datasheet, rev GD, 1 Dec 2025](https://www.littelfuse.com/assetdocs/fuse-451-and-453-datasheet?assetguid=533cd5cc-956c-4243-867f-6ab5a62f6ba1),
pp. 1–4 (part table, derating note, time/current curves and footprint drawing).

No sample has been measured or powered.

Revision 5 changed F1 to 0453010.MR (10 A, 125 VDC) to increase hot
continuous-operation margin; its coordination remains open. The table and
calculations above document the earlier revision 4 decision, not the current
BOM. Read `PROTECTION-REVISION-A0-5.md` for the current part.
