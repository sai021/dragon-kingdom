# Dragon carrier bench firmware

The ESP32-C3 SuperMini carrier (DragonV1SuperSimple, November order) supports a
16×16 WS2812 RGB panel on GPIO3, PN532 NFC over I2C, and a left-channel INMP441
digital I2S microphone. This bench application uses the released Dragon palette
catalog and shared preset-animation renderer on the 16×16 panel. It also
provides independent, serial-controlled peripheral bring-up tests. The released
8×8 phone/Wi-Fi firmware remains the product application.

## USB and operation

Use the PC USB cable in the ESP32-C3 module only. Disconnect the main/external
power port. Unplug USB before connecting or disconnecting any module.

The sketch starts with the matrix dark and is radio-free. Open a serial
terminal on its USB COM port at 115200. Commands are single characters:

| Command | Action |
| --- | --- |
| a | Run a 40-second animation sequence (Blue, Sundew, Firefly, rainbow wave and comet chase), then clear the matrix |
| i | Check I2C idle line levels and scan for responding addresses |
| n | Read PN532 firmware version, configure the reader and scan ISO14443A tag UIDs for 30 seconds |
| m | Read 16 kHz, 32-bit stereo I2S slots and print the continuous left-channel AC RMS and peak for 30 seconds |
| x | End the test and clear the panel |

The animation estimate allows 120 mA for the radio-free board, 256 mA for
pixel idle, and at most 256 summed RGB channel counts (21 mA estimated),
for a maximum 397 mA. The rail is checked every 250 ms. Physical current
and fast transients are unmeasured. The 16×16 panel was reported to have no
individual LED bypass capacitors.

For NFC or microphone tests on computer USB, physically disconnect the matrix
first. Its idle load consumes too much of the estimated allowance for
peripheral bring-up. Connect the peripheral with USB unplugged. Test one
peripheral at a time, leaving the other unplugged. The phone/Wi-Fi firmware
has separate USB power and saved-data policies.

The PN532 procedure uses 100 kHz I2C with status polling; IRQ/reset are not
required by this four-wire harness. The test prints UIDs only and does not
write tags. The microphone procedure continuously processes 500 ms level windows in memory;
it does not store or transmit audio samples. Physical test results are recorded in the ignored local device-check log.

## Connector wiring

Pin numbering is from the November carrier design. Viewed from the component
side with the main USB receptacle at the bottom and J4/J5 cable openings
facing left, both connector pin rows run pin 1 at the top to the last pin
at the bottom. Verify pin 1 and connector orientation against the real board.
Match the module's labelled pads, not its header order.

### NFC J4 — 4-pin JST-GH

| J4 pin | Carrier signal | ESP32-C3 | PN532 pad |
| --- | --- | --- | --- |
| 1 | GND | GND | GND |
| 2 | +3V3 | 3.3 V | VCC |
| 3 | NFC_SDA_TX | GPIO8 | SDA |
| 4 | NFC_SCL_RX | GPIO9 | SCL |

Use a PN532 module supporting 3.3 V supply and I2C levels. Set the Elechouse
V3 module to I2C (switch 1 ON, switch 2 OFF) before powering it. GPIO9 is a
boot strapping pin and must remain HIGH during reset. The carrier has 4.7 kΩ
pull-ups on SDA and SCL. The PN532 7-bit I2C address is 0x24. Do not connect
module reset or IRQ pins to this four-pin connector.

### Microphone J5 — 6-pin JST-GH

| J5 pin | Carrier signal | ESP32-C3 | INMP441 pad |
| --- | --- | --- | --- |
| 1 | +3V3 | 3.3 V | VDD or VCC |
| 2 | GND | GND | GND |
| 3 | MIC_SCK | GPIO7 | SCK / BCLK |
| 4 | MIC_WS | GPIO10 | WS / LRCLK |
| 5 | MIC_SD | GPIO20 | SD / DOUT |
| 6 | GND | GND | L/R (left-channel selection) |

The carrier has an SD pulldown. The microphone requires a 3.3 V supply and
local bypass capacitor. Verify the breakout's pad labels and keep its
acoustic opening unobstructed.

## Build

From the dragon-firmware directory, use Arduino-ESP32 3.2.1, Adafruit
NeoPixel 1.12.5 and Seeed-Studio PN532 v1.1.0. The PN532 library is BSD-licensed;
the source is retrieved into the ignored local tools directory.

```powershell
$root = (Get-Location).Path
$local = Join-Path $root '.tools/carrier-bench'
New-Item -ItemType Directory -Force $local | Out-Null
$pn532 = Join-Path $local 'PN532'
git clone --depth 1 --branch v1.1.0 https://github.com/Seeed-Studio/PN532.git $pn532
$fqbn = 'esp32:esp32:esp32c3:CDCOnBoot=cdc,CPUFreq=80,FlashSize=4M'
$flags = "compiler.cpp.extra_flags=-I$root/DragonPrototype -DNFC_INTERFACE_I2C"
.\.tools\arduino-cli\arduino-cli.exe compile --fqbn $fqbn --library $pn532 --build-property $flags --build-path (Join-Path $local 'build') CarrierBench
.\.tools\arduino-cli\arduino-cli.exe board list
# Use the actual detected port, and close any serial monitor first.
.\.tools\arduino-cli\arduino-cli.exe upload --fqbn $fqbn --port COM3 --input-dir (Join-Path $local 'build') CarrierBench
```

The ESP32-C3 build uses the default 4 MB Arduino partition layout, like the
previous bench matrix tester. Flashing replaces the running application; this
test does not access product profiles or network credentials.

## References

- Carrier PCB and BOM: [November order review](../../DragonV1SuperSimple/checks/ORDER-50-2026-11-14.md).
- [Elechouse PN532 V3 manual](https://www.elechouse.com/elechouse/images/product/PN532_module_V3/PN532_%20Manual_V3.pdf).
- [INMP441 manufacturer datasheet](https://components101.com/sites/default/files/component_datasheet/INMP441.pdf).
- [Seeed PN532 v1.1.0](https://github.com/Seeed-Studio/PN532/tree/v1.1.0).

