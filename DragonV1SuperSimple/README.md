# DragonV1SuperSimple — Rectangular ESP32-S3 / ESP32-C3 SuperMini Carrier PCB

**14 November order review:** Latest files: `manufacturing/order-50-reviewed-2026-11-14/`.
J2/J6 are direct-solder wire pads (no connector purchases). J4 keeps the specified
JST SM04B-GHS-TB(LF)(SN), with corrected LCSC code C189895. The pictured C3 fits
component-side up with its USB toward the carrier top; misleading C3:FLIP silk
has been replaced by CHECK PINOUT. CAD pitch is 2.54 mm, rows 15.24 mm apart.
Photo estimates do not establish fit tolerance. See [connection/order audit](checks/ORDER-50-2026-11-14.md).
Earlier packages below are historical; do not use their BOMs for this order.

**11 November 2026 antenna correction:** The saved PCB now has an exact
both-layer antenna rule area, corrected rectangular GND zone boundaries with
a 0.20 mm pour setback, and a targeted LIGHT_ADC routing repair. Native DRC/ERC
and independent saved-copper/Gerber checks pass. See the
[repair evidence and unresolved decisions](checks/ANTENNA-REPAIR-2026-11-11.md).
The corrected fabrication files are in
`manufacturing/antenna-clearance-candidate-2026-11-11/`; the previous bundle is
preserved. This is a CAD candidate, not production or assembly approval.
**12 November assembly revision:** C1 is ROQANG VT1A102M0810 / C311227;
J3 is XFCN PZ254R-11-03P / C492411 (right-angle). SuperMini pins 1/2/3 are
labelled 5V/GND/3.3V. Use the revised native-coordinate CPL and BOM in
`manufacturing/assembly-reviewed-2026-11-12/`. The earlier candidates remain
historical. See [assembly audit](checks/ASSEMBLY-REVIEW-2026-11-12.md).
The module and matching pins are customer-supplied, hand-fitted parts; enclosure
clearance with both rows supported remains to check.

`DragonV1SuperSimple` is a rectangular (`38.50 × 40.00 mm`), 2-layer SMD/THT carrier PCB that stays faithful to the original V1 Dragon Kingdom circuit (external ESP32-S3 SuperMini or ESP32-C3 SuperMini, external TTP223 touch sensor, direct-soldered LDR, and 8×8 WS2812B LED matrix) while cleanly partitioning the board into:
- **Right Side = Dedicated High-Current `+5V` Power & Matrix Stack (Bottom-to-Top)**:
  1. **Bottom-Right (`(106.50, 98.00 mm)`)**: USB-C 5 V receptacle (`J1`), `5.1 kΩ` `CC1`/`CC2` resistors (`R1, R2`), and V1 mounting holes (`H1, H2`, `16.50 mm` apart).
  2. **Above USB-C (`(118.20, 87.20 mm, rot=0)`)**: `1000 µF 10 V` SMD reservoir capacitor (`C1`) rotated horizontally (`Pad 1 = +5V` on the left at `X = 114.95 mm`, `Pad 2 = GND` on the right at `X = 121.45 mm`), completely clear of the left-shifted `U1` ESP32-S3 SuperMini outline (`X <= 110.62 mm`).
  3. **Above `C1` (`(118.20, 75.80..79.76 mm)`)**: Heavy-duty **`8–10 A` `5 V` through-hole injection pads (`J6`, `3.96 mm` pitch, `Ø1.70 mm` drill / `Ø3.20 mm` pad: `1=+5V` top, `2=GND` bottom)**.
  4. **Top-Right (`(118.20, 62.60..70.52 mm)`)**: Heavy-duty **`8–10 A` LED Matrix 3-pin through-hole pads/connector (`J2`, `3.96 mm` pitch, `Ø1.70 mm` drill / `Ø3.20 mm` pad for `16–18 AWG` wire: `1=GND` top, `2=DATA` mid, `3=+5V` bottom)**.
  - Arranged in **3 vertical lanes**: **Inside Lane (`X = 115.10 mm`) = `4.4 mm` dual-layer `+5V` bus straight into `C1.1`** + **direct `6.0 mm` (`3.0 mm F.Cu + 3.0 mm B.Cu`) vertical `+5V` bar between `J6.1` and `J2.3` (`10.4 mm` total `+5V` copper width)**, **Middle Lane (`X = 118.20 mm`) = `J2`, `J6`, & `C1`**, **Outside Lane (`X = 121.30 mm`) = `4.4 mm` dual-layer `GND` return bus (`6.9 mm` with `GND` pours) straight into `C1.2`**.
- **Left & Bottom-Left Side = Dedicated `3.3 V` Sensor Periphery**:
  - **Top-Left (`(86.80, 62.50..67.58 mm)`)**: TTP223 Touch 3-pin through-hole connector (`J3`: `1=VCC (+3V3)` top, `2=I/O` mid, `3=GND` bottom).
  - **Middle-Left (`(88.25, 75.50 mm)`)**: INMP441 I2S Microphone 6-pin JST-GH SMD connector (`J5`).
  - **Lower-Left (`(88.25, 86.00 mm)`)**: PN532 NFC 4-pin JST-GH SMD connector (`J4`).
  - **Bottom-Left Edge (`(88.50..91.04, 98.80 mm)`)**: Horizontal through-hole LDR (`LDR1`) along the bottom edge with local `R6` (`10 kΩ`) & `C3` (`100 nF`).

---

## 1. Key Specifications & Circuit Summary

| Feature | Specification |
|---|---|
| **Mechanical Outline** | Rectangular `38.50 × 40.00 mm` (`X = 85.05..123.55 mm`, `Y = 60.55..100.55 mm`), keeping the bottom edge fixed at `Y = 100.55 mm` and retaining the two `2.95 mm` NPTH mounting holes (`H1, H2`, `16.50 mm` spacing) on either side of `J1` (`USB-C`). |
| **Right-Side 3-Lane Power Stack (`J1, C1, J6, J2`)** | `J6` (`3.96 mm`-pitch `8–10 A` through-hole pads at `(118.20, 75.80..79.76)`) sits between `C1` (`1000 µF` below) and `J2` (`8–10 A` Matrix pads above), connected to `J2.3` via **`10.4 mm` combined `+5V` copper width** (`4.4 mm` Inside Lane at `X = 115.10 mm` + `6.0 mm` direct Middle Lane bar at `X = 118.20 mm`) and an **Outside `4.4 mm` (`6.9 mm` with `GND` pours) `GND` return bus (`X = 121.30 mm`)** straight into `C1.2` and `J1`'s `A1/B12`, `B1/A12`, and `SH` USB-C `GND` pins. |
| **USB-C 5 V Power Entry (5 A routing target; physical validation pending)** | 16-pin SMD USB-C receptacle (`J1`, `TYPE-C-31-M-12`, LCSC `C165948`) at bottom-right edge (`(106.50, 98.00)`), with dual `5.1 kΩ` `CC1`/`CC2` pulldowns (`R1, R2`, `0603WAF5101T5E`, LCSC `C23186`). On 1 oz copper, both VBUS pad exits are `0.60 mm` wide; after the two branches join, the CC2 clearance leaves a `0.25 mm`-long `0.60 mm` neck before the route widens to `1.20 mm` on both layers. Native DRC is clean; sustained 5 A voltage-drop and temperature tests on an assembled board remain necessary before claiming a 5 A board rating. The SuperMini is programmed via its own onboard USB-C or Wi-Fi OTA. |
| **5 V Bulk Reservoir (`C1`)** | `1000 µF 10 V` SMD aluminum electrolytic capacitor (`C1`, `8.0 × 10.2 mm`, ROQANG `VT1A102M0810`, LCSC `C311227`) rotated horizontally (`rot = 0`) at `(118.20, 87.20)`. Its lands follow the ROQANG 8 mm recommendation: `3.5 × 2.5 mm` each with `3.0 mm` inner gap. Pad 1 is `+5V`; pad 2 is `GND` and receives the capacitor's negative stripe. |
| **ESP32-S3 / C3 SuperMini Male Header (`U1`) & Antenna Keepout** | Two 1×8 `2.54 mm` male header strips (`15.24 mm` row spacing) at `(101.62, 73.39)`. Includes a dedicated **bare FR-4 antenna keepout zone (`X = 95.30..107.94 mm, Y = 78.60..87.20 mm`)** with zero components, zero traces, and a cutout in both `F.Cu` and `B.Cu` `GND` planes under and south of the ESP32 3D ceramic antenna. |
| **V1 Supply Voltage Sense (`VBUS_ADC`)** | Exact V1 divider: `100 kΩ` (`R4`, `C25803`) from `+5V` to `VBUS_ADC` and `20 kΩ` (`R5`, `C4184`) + `100 nF` (`C2`, `C14663`) to `GND` (`VBUS / 6 = 0.833 V` at `5.00 V`). |
| **V1 Ambient Light Sensor (`LIGHT_ADC`)** | Two plated through-holes horizontally along the **bottom edge at the bottom-left** (`LDR1`, `2.54 mm` pitch at `(88.50..91.04, 98.80)`) where the `GL5528` LDR is soldered directly (`+3V3 -> LDR1 -> LIGHT_ADC`), with `10 kΩ` (`R6`, `C25804`) and `100 nF` (`C3`, `C14663`) right above it (`X = 89.80 mm`). |
| **LED Matrix Connector (`J2`, `8–10 A`)** | 3-pin **`3.96 mm` pitch heavy-duty `8–10 A` through-hole connector/pads** (direct-solder wire termination; no purchased connector, **`Ø1.70 mm` drill / `Ø3.20 mm` pad**, accepts **16 AWG – 18 AWG** stranded wire directly) at the **top-right** (`(118.20, 62.60..70.52)`), ordered from top to bottom: **`1 = GND` (top), `2 = DATA (LED_DIN)` (middle), `3 = +5V` (bottom)**, fed via `330 Ω` (`R3`, `C23138`). |
| **TTP223 Touch Sensor (`J3`)** | 3-pin `2.54 mm` through-hole connector/pads (`PZ254R-11-03P` right-angle, LCSC `C492411`) at the **top-left** periphery (`(86.80, 62.50..67.58)`), ordered from top to bottom: **`1 = +3V3 (VCC)` (top), `2 = TOUCH_OUT (I/O)` (middle), `3 = GND` (bottom)**, with `100 nF` local bypass `C4` (`C14663`). |
| **Peripheral JST-GH SMD Connectors (`J4, J5`)** | Reused from `Dragon-V2-A0-12-ECO1` on the left periphery: `J4` (`SM04B-GHS-TB`, `C189895`) for PN532 I2C/UART with `4.7 kΩ` pull-ups `R7, R8` and `100 nF` `C5`; `J5` (`SM06B-GHS-TB`, `C133065`) for INMP441 I2S Mic with `100 kΩ` SD pulldown `R9` and `100 nF` `C6`. |

---

## 2. SuperMini Header (`U1`) Pin Mapping & S3 / C3 Orientation Note

> **Orientation check for the supplied SuperMini pinout images:**
> The S3 image contains views of both faces. A left/right pin-row comparison is valid only when both modules are viewed from the same face with USB-C at the same end. The illustrations alone do not establish which face of each physical module will point away from the carrier after headers are fitted.
> `U1` has `+5V`, `GND`, `+3V3` at its right-side top three header pins (`Pin 1 = 5V` at `(109.24, 64.50)`). Before inserting either module, align its actual marked `5V`, `GND`, and `3V3` pins with these header pins and check the remaining GPIO row. The S3's ninth pin pair (`GPIO7/GPIO8`) extends beyond the eight-position header and remains unused.

| `U1` Header Pin | Side & Position | Net Name | ESP32-S3 SuperMini Pin | ESP32-C3 SuperMini Pin | Function / Connected Component |
|---|---|---|---|---|---|
| **Pin 1** (Square) | Right Row, Pin 1 (Top) | `+5V` | `5V` | `5V` | Shared 5 V rail (`J1` USB-C, `C1` `1000 µF`, `J2.3` Matrix `+5V`) |
| **Pin 2** | Right Row, Pin 2 | `GND` | `GND` | `GND` | Common ground plane |
| **Pin 3** | Right Row, Pin 3 | `+3V3` | `3V3` (LDO out) | `3V3` (LDO out) | 3.3 V supply to `LDR1`, `J3` (Touch), `J4` (NFC), `J5` (Mic) |
| **Pin 4** | Right Row, Pin 4 | `NC` | `GPIO13` | `GPIO4` | Unconnected (matches original V1 `J1` Pin 4) |
| **Pin 5** | Right Row, Pin 5 | `LED_DATA` | `GPIO12` | `GPIO3` | `R3` (`330 Ω`) -> `J2.2` (`LED_DIN`) |
| **Pin 6** | Right Row, Pin 6 | `TOUCH_OUT` | `GPIO11` | `GPIO2` | `J3.2` (`TTP223` Touch I/O) |
| **Pin 7** | Right Row, Pin 7 | `VBUS_ADC` | `GPIO10` (`ADC1_CH9`) | `GPIO1` (`ADC1_CH1`) | `R4` (`100 kΩ`) / `R5` (`20 kΩ`) + `C2` (`100 nF`) 5 V sense |
| **Pin 8** | Right Row, Pin 8 (Bot) | `LIGHT_ADC` | `GPIO9` (`ADC1_CH8`) | `GPIO0` (`ADC1_CH0`) | `LDR1` / `R6` (`10 kΩ`) + `C3` (`100 nF`) ambient light sense |
| *(Overhang)* | Right Row, Pin 9 (S3) | *(Unused)* | `GPIO8` | *(Not present)* | Left unsoldered / overhanging in clear zone |
| **Pin 9** | Left Row, Pin 1 (Top) | `NC` | `TX` (`GPIO43`) | `GPIO5` | Unconnected (keeps S3 `UART0 TX` free) |
| **Pin 10** | Left Row, Pin 2 | `NC` | `RX` (`GPIO44`) | `GPIO6` | Unconnected (keeps S3 `UART0 RX` free) |
| **Pin 11** | Left Row, Pin 3 | `MIC_SCK` | `GPIO1` | `GPIO7` | `J5.3` (`INMP441 SCK`) |
| **Pin 12** | Left Row, Pin 4 | `NFC_SDA_TX` | `GPIO2` | `GPIO8` (`SDA`) | `J4.3` (`PN532 SDA/TX`) + `R7` (`4.7 kΩ` to `+3V3`) |
| **Pin 13** | Left Row, Pin 5 | `NFC_SCL_RX` | `GPIO3` | `GPIO9` (`SCL`/Boot) | `J4.4` (`PN532 SCL/RX`) + `R8` (`4.7 kΩ` to `+3V3`, pulls C3 `GPIO9` HIGH) |
| **Pin 14** | Left Row, Pin 6 | `MIC_WS` | `GPIO4` | `GPIO10` | `J5.4` (`INMP441 WS`) |
| **Pin 15** | Left Row, Pin 7 | `MIC_SD` | `GPIO5` | `GPIO20` (`RX`) | `J5.5` (`INMP441 SD`) + `R9` (`100 kΩ` to `GND`) |
| **Pin 16** | Left Row, Pin 8 (Bot) | `NC` | `GPIO6` | `GPIO21` (`TX`) | Unconnected (keeps C3 `UART0 TX` free) |
| *(Overhang)* | Left Row, Pin 9 (S3) | *(Unused)* | `GPIO7` | *(Not present)* | Left unsoldered / overhanging in clear zone |

---

## 3. Reproducible Build & Verification

- `kicad/DragonV1SuperSimple.kicad_pro` — Native KiCad 10 project
- `kicad/DragonV1SuperSimple.kicad_sch`, `01-power-usb.kicad_sch`, `02-supermini-sensors.kicad_sch`, `03-peripherals.kicad_sch` — Hierarchical schematics (**0 ERC violations**)
- `kicad/DragonV1SuperSimple.kicad_pcb` — Fully routed 2-layer rectangular PCB (**0 DRC violations, 0 unconnected items, 0 schematic parity issues**)
- `manufacturing/` — `DragonV1SuperSimple-PCBWay-Gerbers.zip`, `DragonV1SuperSimple-BOM-PCBWay.csv`, `DragonV1SuperSimple-CPL-PCBWay.csv`
- `preview/` — SVG previews of the schematics and routed PCB
