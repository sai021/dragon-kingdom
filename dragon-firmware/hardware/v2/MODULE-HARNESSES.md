# Module harness review - 28 October 2026

User-provided references identify Elechouse PN532 V3 as the NFC design reference
and an INMP441 breakout as the microphone reference. These document-level
findings do not prove that a purchased clone or sample matches the drawings.
Main-PCB pin numbers below are from the current native KiCad netlist.

## PN532 V3

Keep J7 at 3.3 V and use SPI. Elechouse specifies 3.3-5 V supply and 3.3 V
SPI signalling; set switch channel 1 OFF and channel 2 ON. Its main header
is module **J2**, not our controller J7. Its final pin is **RSTOUT_N**, an
output. The reset input **RSTPD_N** is module auxiliary **J1 pin 1**.

| Controller J7 pin | Controller net | Elechouse destination |
| --- | --- | --- |
| 1 | +3V3 | Module J2 pin 5, VCC |
| 2 | GND | Module J2 pin 6, GND |
| 3 | NFC_SCK | Module J2 pin 1, SCK |
| 4 | NFC_MOSI | Module J2 pin 3, MOSI |
| 5 | NFC_MISO | Module J2 pin 2, MISO |
| 6 | NFC_CS_N | Module J2 pin 4, SS |
| 7 | NFC_IRQ_N | Module J2 pin 7, IRQ |
| 8 | NFC_RESET_N | Module J1 pin 1, RSTPD_N |

Leave module J2 pin 8 (RSTO) unconnected. Do not wire MCU reset control to it.
The harness must branch: seven connections at the main header, one at the
auxiliary header. The latter has 1.27-mm pitch. Require factory-fitted mating
connectors or a factory-terminated, insulated and strain-relieved reset lead;
the user should not need to solder it. Connector housing/contact MPNs and
physical pin-1 orientation remain to be released with the actual sample.

The supplied drawing gives 42.70 x 40.40 mm outline and mounting-centre
separation 27.80 mm horizontally / 25.20 mm vertically. Its lower-right
centre is 7.50 mm from the right edge and 7.60 mm from the bottom edge.
Hole diameter is not specified there; do not infer it from the image.
These are NFC-module dimensions, not matrix dimensions. Reserve connector,
cable and antenna clearances separately and verify assembled fit/read range.

Sources: [Elechouse schematic and mechanical drawing](https://www.elechouse.com/elechouse/images/product/PN532_module_V3/PN532_shematic_drowing.pdf),
[Elechouse V3 manual](https://www.elechouse.com/elechouse/images/product/PN532_module_V3/PN532_%20Manual_V3.pdf).

## INMP441

| Controller J6 pin | Controller net | Breakout labelled pad |
| --- | --- | --- |
| 1 | +3V3 | VDD |
| 2 | GND | GND |
| 3 | MIC_BCLK | SCK |
| 4 | MIC_WS | WS |
| 5 | MIC_SD | SD |
| 6 | MIC_LR | L/R |

R41 pulls L/R low, selecting the left channel. Keep the microphone at 3.3 V.
The manufacturer data gives 2.5 mA maximum normal-mode current at 3.3 V;
budget any breakout extras separately. Require 100 nF local bypass at the
microphone; controller C44 is not a substitute across a cable. Verify the
module has an SD pulldown; manufacturer guidance specifies 100k because SD
is high impedance outside its active data interval. Verify CHIPEN is held high
on the selected breakout. Do not drive clocks into an unpowered microphone.

V2 firmware must receive 24-bit I2S in 32-bit slots, with 64 bit clocks per
stereo frame. A proposed 48-kHz frame rate gives 3.072-MHz bit clock. The right
slot is not a second microphone. Allow startup settling before using samples.
No legacy firmware changes are made here.

Factory wiring must map pad labels, not copy the PCB connector sequence to
the breakout's two rows. Verify purchased PCB outline, row spacing, mounting
holes and acoustic-port position before producing its mounting pocket. Keep
the acoustic opening unobstructed and test with converter and LEDs running.

The [user-provided breakout article](https://components101.com/modules/inmp441-mems-omnidirectional-microphone)
is a reference, not a controlled supplier drawing for the purchased module.
Electrical requirements above use its linked manufacturer document,
[InvenSense DS-INMP441-00 Rev 1.1](https://components101.com/sites/default/files/component_datasheet/INMP441.pdf),
pages 4, 10, 11 and 15. The manufacturer's current URL redirects to a download
landing page; the supplied mirror retains the identifiable manufacturer PDF.

## Harness release checks

`HARNESS-PINOUT-DRAFT.csv` is the signal mapping worklist, not an orderable
cable drawing. Before release, specify both-end contacts/housings, wire gauge,
length, branch length, pin-1 views, colours, retention and strain relief.
Require 100% continuity and short testing against this map, plus a sample
mate/functional test. Do not connect/disconnect peripheral harnesses under power.
Module RF/acoustic performance and cable signal integrity remain physical tests.
