# DragonV1Simplified — Turnkey 2-Layer ESP32-S3 Controller PCB

`DragonV1Simplified` is the streamlined, low-cost, 2-layer SMD-assembled successor to the original V1 Dragon Kingdom controller PCB, designed for turnkey assembly at **PCBWay** (and compatible with JLCPCB/LCSC parts).

## 1. Key Specifications & Design Decisions

| Feature | Specification |
|---|---|
| **Mechanical Outline** | Drop-in match to the original V1 enclosure (`electronicsPlate.stl` & `BackCover 2.stl`), `29.80 × 38.10 mm` L-shaped outline with 2 × `2.95 mm` NPTH mounting boss holes (`H1, H2`). |
| **USB-C Power & Native USB** | 16-pin SMD USB-C receptacle (`J1`, `TYPE-C-31-M-12`, `C165948`) at bottom enclosure cutout (`(100.00, 100.00)`), dual `5.1 kΩ` `CC1`/`CC2` pulldowns (`R1, R2`) requesting `5 V` (up to ~2.4 A / 3 A), `3 A` `1206` PTC resettable polyfuse (`F1`, `C369159`), `USBLC6-2SC6` ESD array (`D1`, `C7519`), and `22 Ω` series resistors (`R3, R4`) to `ESP32-S3` native `USB_D-` (`GPIO19`) / `USB_D+` (`GPIO20`). |
| **5 V Bulk Reservoir** | `1000 µF 10 V` SMD aluminum electrolytic capacitor (`C1`, `8.0 × 10.2 mm`, `RVT1A102M0810`, `C72498`) across `+5V` and `GND` for the `8×8 WS2812B` LED matrix. |
| **3.3 V Regulation** | `AP2112K-3.3TRG1` (`U2`, `SOT-23-5`, `C51118`, `600 mA` low-dropout regulator) with `10 µF` input (`C2`) and `2 × 22 µF` output (`C3, C4`) 0805 MLCCs. |
| **MCU** | `ESP32-S3-WROOM-1-N16R8` (`U1`, 16 MB Flash / 8 MB Octal PSRAM, `C2913202`) soldered directly to the PCB with full antenna copper keepout at the top edge (`Y = 62.45..68.10 mm`). |
| **5 V LED Level Shifter** | `SN74LVC1T45DBVR` (`U3`, `SOT-23-6`, `C7843`) translating `3.3 V` `GPIO12` (`LED_DATA_3V3`) to `5 V` (`LED_DATA_5V`) through `330 Ω` (`R9`) to `J2` (`LED_DIN`). |
| **Ambient Light Sensor (LDR)** | `GL5528` photoresistor (`LDR1`, `C125627`) at the right PCB edge (`(115.40, 86.55)`) aligned with the enclosure's LDR groove (`+3V3 -> LDR1 -> LIGHT_ADC -> 10 kΩ R10 -> GND` + `100 nF C9`, brighter light = higher ADC voltage on `GPIO9`). |
| **USB Voltage Sense** | `100 kΩ` (`R7`) / `20 kΩ` (`R8`) divider from `+5V` to `VBUS_ADC` (`GPIO10`), with `100 nF` (`C7`) from `VBUS_ADC` to ground. |
| **Direct-Soldered Breakouts** | `INMP441` 6-pin 2.54 mm header (`M1`: `SCK=GPIO42`, `WS=GPIO41`, `SD=GPIO39`, `L/R=GND`, `VDD=+3V3`) and `TTP223` 3-pin 2.54 mm header (`M2`: `VCC=+3V3`, `I/O=GPIO11`, `GND=GND`). |
| **Off-Board Connectors** | `J2` (`3-pin 2.0 mm PH` for `8×8 WS2812B Matrix`: `1=+5V, 2=GND, 3=LED_DIN`) and `J3` (`4-pin 2.0 mm PH` for `PN532 NFC`: `1=GND, 2=+3V3, 3=SDA/TX (GPIO17), 4=SCL/RX (GPIO18)` with `4.7 kΩ` pull-ups `R12, R13`). |

## 2. GPIO & Pin Mapping Summary

| Net Name | ESP32-S3 Pin | Module Pad | Connected Component / Header | Notes |
|---|---|---|---|---|
| `LIGHT_ADC` | `GPIO9` (`ADC1_CH8`) | Pad 17 | `LDR1.2`, `R10.1` (`10 kΩ`), `C9.1` (`100 nF`) | Matches V1 S3 firmware (`GPIO9`) |
| `VBUS_ADC` | `GPIO10` (`ADC1_CH9`) | Pad 18 | `R7.2` (`100 kΩ`), `R8.1` (`20 kΩ`), `C7.1` (`100 nF`) | Matches V1 S3 firmware (`GPIO10`) |
| `TOUCH_OUT` | `GPIO11` | Pad 19 | `M2` (`TTP223` Pad 2) | Matches V1 S3 firmware (`GPIO11`) |
| `LED_DATA_3V3` | `GPIO12` | Pad 20 | `U3.3` (`SN74LVC1T45` A input) | Matches V1 S3 firmware (`GPIO12`) |
| `NFC_SDA_TX` | `GPIO17` | Pad 10 | `J3.3` (`PN532`), `R12.2` (`4.7 kΩ` to `+3V3`) | Supports I2C `SDA` or HSU `TXD` |
| `NFC_SCL_RX` | `GPIO18` | Pad 11 | `J3.4` (`PN532`), `R13.2` (`4.7 kΩ` to `+3V3`) | Supports I2C `SCL` or HSU `RXD` |
| `USB_DM` | `GPIO19` (`USB_D-`) | Pad 13 | `R3.2` (`22 Ω` from `D1`/`J1`) | Native USB Serial/JTAG & DFU |
| `USB_DP` | `GPIO20` (`USB_D+`) | Pad 14 | `R4.2` (`22 Ω` from `D1`/`J1`) | Native USB Serial/JTAG & DFU |
| `MIC_SD` | `GPIO39` | Pad 32 | `M1.4` (`INMP441 SD`), `R11.1` (`100 kΩ` to `GND`) | I2S Data In |
| `MIC_WS` | `GPIO41` | Pad 34 | `M1.1` (`INMP441 WS`) | I2S Word Select |
| `MIC_SCK` | `GPIO42` | Pad 35 | `M1.3` (`INMP441 SCK`) | I2S Bit Clock |
| `BOOT_N` | `GPIO0` | Pad 27 | `SW2.1` (`BOOT`), `R6.2` (`10 kΩ` pull-up) | Strapping / Boot button |
| `ESP_EN` | `EN` (`CHIP_PU`) | Pad 3 | `R5.2` (`10 kΩ`), `C6.1` (`1 µF`), `SW1.1` (`RESET`) | RC reset delay + Reset button |

## 3. Project Structure & Reproducible Build Commands

- `kicad/DragonV1Simplified.kicad_pro` — Native KiCad 10 project
- `kicad/DragonV1Simplified.kicad_sch`, `01-power-usb.kicad_sch`, `02-controller.kicad_sch`, `03-peripherals.kicad_sch` — Hierarchical schematics (0 ERC violations)
- `kicad/DragonV1Simplified.kicad_pcb` — Fully routed 2-layer PCB layout (0 DRC violations, 0 unconnected items, 0 schematic parity issues); `SW1/SW2` use XKB TS-2630-B (JLCPCB C1121888) four-terminal lands
- `kicad/DragonV1S.kicad_sym` & `kicad/DragonV1S.pretty/` — Self-contained local symbol and footprint libraries
- `tools/build_dragon_v1_simplified.py` — Generates symbols, footprints, schematics, and unrouted placement
- `tools/route_board.py` — Runs the 2-layer trace router (608 segments, 73 vias), copper zone filler, and DRC check (`checks/drc-routed.json`)
- `tools/export_manufacturing.py` — Exports PCBWay Gerber+Drill ZIP, BOM CSV, CPL CSV, and SVG previews
- `manufacturing/` — PCBWay manufacturing files; verify supplier part identity and physical fit before ordering (`DragonV1Simplified-PCBWay-Gerbers.zip`, `DragonV1Simplified-BOM-PCBWay.csv`, `DragonV1Simplified-CPL-PCBWay.csv`)




