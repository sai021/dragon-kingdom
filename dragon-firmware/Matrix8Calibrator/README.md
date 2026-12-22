# 8×8 matrix current calibration

Temporary ESP32-C3 carrier diagnostic. It uses the 64-pixel production matrix,
touch input and voltage divider. NFC and microphone are disconnected. The
production firmware's current coefficients are not changed by this sketch.

With main power disconnected, upload via the controller's computer USB.
The sketch sends no startup frame and refuses to advance stages on a
computer-USB session. Disconnect computer USB before fitting the matrix or
connecting the normal 5 V / 3 A charger at the carrier main input. Never power
both inputs together. Use the inline meter in the matrix +5 V wire to read
matrix-only current. With power removed, check the meter connections and range.

After external-only boot, wait three seconds and release touch. A tap and
release starts the dark measurement. Another tap after at least two seconds
advances one stage. Record the current while the stage is displayed. Hold
touch 1.5 seconds to stop; a stage also clears after 90 seconds. The stored
record survives restart. If interrupted, the first touch clears the previous
frame and the following tap begins a new run.

| Stage | Pattern | Pixels | PWM per active channel |
|---:|---|---:|---:|
| 1 | Dark | 0 | 0 |
| 2 | Red | 64 | 128 |
| 3 | Red | 64 | 255 |
| 4 | Green | 64 | 128 |
| 5 | Green | 64 | 255 |
| 6 | Blue | 64 | 128 |
| 7 | Blue | 64 | 255 |
| 8 | White | 16 | 255 |
| 9 | White | 32 | 255 |
| 10 | White | 64 | 128 |
| 11 | White | 64 | 160 |
| 12 | White | 48 | 255 |
| 13 | White | 64 | 204 |
| 14 | White | 64 | 224 |
| 15 | White | 64 | 255 |

Advance only when the preceding meter reading leaves sufficient current
margin for the next pattern. The sketch cannot sense current. Use a maximum
matrix reading of 2.45 A for this characterization (allowing 250 mA for the
controller and 300 mA below the charger rating). Use the current readings to
decide whether the higher white stages can be attempted. Remove power if an
unexpected load persists.

The diagnostic monitors divider voltage during each active stage, stops on
excessive rail sag, and stores the attempted pattern and settled voltage
statistics. The rail estimate is the same raw divider conversion used by the
December 16×16 test. A successful stage is a brief voltage observation; it
does not establish a thermal rating. After removing external power, reconnect
computer USB and read the latest result with serial `?` at 115200 baud.

Build from `dragon-firmware` with the pinned Arduino core and NeoPixel library:

```powershell
$fqbn = 'esp32:esp32:esp32c3:CDCOnBoot=cdc,CPUFreq=80,FlashSize=4M'
.\.tools\arduino-cli\arduino-cli.exe compile --fqbn $fqbn --build-path build/matrix8-cal Matrix8Calibrator
```
