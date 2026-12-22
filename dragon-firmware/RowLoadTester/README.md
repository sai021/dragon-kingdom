# Touch-stepped 16×16 load test with retained run history

Dedicated ESP32-C3 diagnostic for DragonV1SuperSimple. The default build
supports the confirmed normal 5 V / 3 A main USB-C charger with a 92-pixel
full-white test endpoint. An explicitly selected current-limited bench
variant supports the complete matrix using J6 with the external bench
supply set to 5.0 V / 3.0 A. Use the 16×16 matrix with microphone and
NFC unplugged.

The normal-charger endpoint uses a 2.8 A matrix current ceiling with a
200 mA allowance for the controller. The owner's approximate inline meter
readings were 2.74 A at 92 full-white pixels and 2.825 A at 96 pixels.
The firmware caps the default four-pixel sweep at 92 pixels and still
reports the original 60 mA/pixel worst-case model for reference.
Actual supply current and board temperature are not sensed by firmware.

## Procedure

1. Flash with only the ESP32 PC USB port attached. The firmware inhibits
   load steps after detecting a computer USB host during that boot.
2. Unplug PC USB. With power removed, connect the 16×16 panel and disconnect
   NFC/mic. For the default build, use the rated 5 V / 3 A charger at the
   main USB-C input. For the bench build ONLY, set the supply to 5.0 V and
   an adjustable 3.0 A current limit, then connect J6 pin 1 +5 V (top)
   and pin 2 GND (bottom). Never connect external and PC power together.
3. Wait three seconds and release touch. Startup sends zero panel frames.
   The first short tap lights 60 full-white LEDs; subsequent taps add four from the bottom up. Wait at
   least three seconds between taps.
4. The firmware logs the minimum, average, maximum and last carrier ADC
   voltage and sample count at every step. Note actual matrix current
   using the meter in series with the matrix's positive wire, or actual
   total current using the bench supply display. The default build stops
   increasing after 92 lit LEDs. Stop if the actual matrix current reaches 2.8 A. The bench version can advance to 256
   only while connected to the verified current-limited supply.
5. A 10% drop from the unloaded rail estimate, voltage below 4.3 V, or
   overvoltage triggers a guarded stop. Hold touch for 1.5 seconds to clear.
   A healthy step automatically clears after 60 seconds without advancement.
   If the ESP32 resets, startup leaves the retained matrix frame untouched.
   Remove power if high load persists. First touch after interrupted
   operation clears the frame; a subsequent tap starts a fresh run.

After testing, disconnect external power before reconnecting PC USB.
The latest eight attempted runs are independently retained in the
rowload NVS namespace, with attempted and confirmed counts and a voltage
history for every step. Serial '?' prints the latest entry and 'h' prints
all retained runs in order. The previous version's result and sweep-j6
keys are preserved. Those older firmware versions retained one run each.

## Build

Arduino-ESP32 3.2.1 and Adafruit NeoPixel 1.12.5:

```powershell
$fqbn = 'esp32:esp32:esp32c3:CDCOnBoot=cdc,CPUFreq=80,FlashSize=4M'
.\.tools\arduino-cli\arduino-cli.exe compile --fqbn $fqbn --build-path build/row-load RowLoadTester
.\.tools\arduino-cli\arduino-cli.exe board list
# Use the actual detected port.
.\.tools\arduino-cli\arduino-cli.exe upload --fqbn $fqbn --port COM3 --input-dir build/row-load RowLoadTester
```

For the current-limited J6 bench-only build add
`--build-property 'compiler.cpp.extra_flags=-DROW_LOAD_BENCH_LIMITED=1'`
to compilation and use a separate build directory and matching input path.

