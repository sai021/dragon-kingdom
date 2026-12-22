# Dragon sound and NFC live demo

**Development option pack.** This is the experimental sound/NFC build for a
future optional fitted variant. The first production batch uses the standard
DragonPrototype firmware with both modules omitted.

This is an experimental 8×8 or 16×16 ESP32-C3 demo for the DragonV1SuperSimple
carrier. It reuses the product's palette catalog and preset animation
renderer with fixed pixel positions. The 16×16 build spaces the 8×8 logical positions across the larger panel.

## Power and start — 16×16 edition

1. For flashing, leave the matrix disconnected and power the ESP32 from
   PC USB only. The application starts dark and refuses live mode when a
   computer USB host is detected.
2. Unplug PC USB, connect the matrix, and connect a regulated 5 V external
   supply to the carrier's main USB power input. Never connect both
   sources at the same time.
3. After three seconds, tap and release touch. Keep the room reasonably
   quiet for the first two seconds so the microphone can establish its
   local noise level.
4. Sound controls the strength of the animated colours. The automatic noise floor rejects ordinary room noise and the reaction uses a gradual fade. Removing and
   re-presenting a tag advances to the next active Dragon preset. Holding
   the same tag in place produces one change, not a rapid succession.
5. Tap and release touch again to stop. The LEDs clear, the microphone
   clocks stop and the NFC task shuts its RF field off. Unplug external
   power before reconnecting a PC USB cable.

The low-output frame limit is 256 total RGB channel counts, the equivalent
of all 256 LEDs on one channel at level 1. Each frame uses at most 64 lit
pixels with at most four RGB counts each. The illustrative combined
16×16 current estimate is 552 mA (120 mA controller, 256 mA panel idle, 150 mA
NFC, 5 mA microphone, up to 21 mA LED output). Actual current and
transients have not been measured. This mode has no Wi-Fi or Bluetooth.

## 8×8 USB edition

Build with -DCARRIER_LIVE_WIDTH=8 in addition to the I2C and include
flags below. With the 64-pixel panel attached, the estimated combined
maximum is 360 mA (120 controller + 64 pixel idle + 150 NFC + 5 mic +
21 LED output). Power from the ESP32 USB only and leave the main input
disconnected. Tap touch or send g at 115200 to start; tap again or send
x to stop. Colours remain at their fixed original 8×8 positions.

## Live effects

- Wing pulse responds to audio amplitude with a moving accent.
- Radial ripple moves outward through the dragon palette.
- Rising columns grow with sound.

Each new NFC tag presentation cycles the preset and effect. The PN532
polls in a separate task; I2S capture continues while tag detection
waits. Audio stays in memory as derived level metrics and tag reads
do not write to the tag.

The existing CarrierBench application remains available for separate
USB-only electrical tests.

## Build

Use the same Arduino-ESP32 3.2.1, Adafruit NeoPixel 1.12.5 and Seeed PN532
v1.1.0 setup as [CarrierBench](../CarrierBench/README.md). From the
dragon-firmware directory:

```powershell
$root = (Get-Location).Path
$local = Join-Path $root '.tools/carrier-live'
New-Item -ItemType Directory -Force $local | Out-Null
$pn532 = Join-Path $local 'PN532'
git clone --depth 1 --branch v1.1.0 https://github.com/Seeed-Studio/PN532.git $pn532
$fqbn = 'esp32:esp32:esp32c3:CDCOnBoot=cdc,CPUFreq=80,FlashSize=4M'
$flags = "compiler.cpp.extra_flags=-I$root/DragonPrototype -DNFC_INTERFACE_I2C"
.\.tools\arduino-cli\arduino-cli.exe compile --fqbn $fqbn --library $pn532 --build-property $flags --build-path (Join-Path $local 'build') CarrierLive
.\.tools\arduino-cli\arduino-cli.exe board list
# Use the ESP32's actual detected port.
.\.tools\arduino-cli\arduino-cli.exe upload --fqbn $fqbn --port COM3 --input-dir (Join-Path $local 'build') CarrierLive
```


