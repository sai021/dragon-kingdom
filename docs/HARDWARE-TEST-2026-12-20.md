# DragonV1SuperSimple carrier bench findings — December 2026

## First-batch decision

The owner confirmed after bench testing that the final first-batch firmware will target the **8×8 matrix, touch sensor, ambient-light sensor and supply-voltage divider**. The standard units omit the NFC reader and microphone. Each shipped unit has a fixed hardware configuration. Future firmware variants may support a 16×16 panel and fitted NFC/microphone peripherals, selected at build/programming time. The next development session will work on the standard product using the existing DragonPrototype firmware and its saved-data compatibility, rather than the diagnostic sketches.

## Physical bring-up

- The tested carrier uses the ESP32-C3 SuperMini (4 MB flash). After the owner made the loose header connection firmer, touch on GPIO2 and ambient light on GPIO0 responded and the GPIO1 supply estimate stabilized near 5.08 V. The owner measured 5.12 V at the matrix power input during the earlier dark-panel diagnosis.
- The matrix data path on GPIO3 initially failed. At the time, R3 was suspected to be 330 kΩ and a 330 Ω resistor was added in parallel; both panels subsequently worked. The owner later confirmed the original R3 is 330 Ω, removed the added parallel resistor, and reported that the matrix still works. The earlier 330 kΩ diagnosis is withdrawn. Recovery after adding the resistor did not isolate its resistance as the cause. Loose header contact was separately observed during bring-up; the exact cause of the matrix's earlier failure remains unresolved.
- The owner confirmed colour and position on the 16×16 one-pixel RGB test and even illumination of all 256 LEDs in separate red, green and blue tests at channel level 1/255. The 8×8 panel also worked. The 16×16 panel reportedly has no individual LED capacitors.
- The PN532 successfully read a tag in I²C mode (switch 1 ON, switch 2 OFF), address 0x24. INMP441 digital audio responded to claps. The owner confirmed an 8×8 dragon changed colour for successive tag presentations and responded visibly to deliberate loud sounds after ambient-noise tuning. These were experimental carrier demonstrations.

## External power and current measurements

Supply: normal rated 5 V / 3 A USB-C charger connected to the carrier main input. PC USB was disconnected during external load steps. A Zoyi ZT-703S meter in series with the positive matrix wire measured the **matrix current only**. The panel was the 16×16 unit; every lit pixel was full-white RGB. The controller's additional current was estimated with a 200 mA allowance, and was not directly measured. Recorded voltages are the carrier ADC rail estimates, not a simultaneous multimeter reading. Earlier DC multimeter observations and the ADC estimate were broadly consistent; the ADC is not a precision calibrated power instrument.

The original 5% sag guard passed 76 LEDs and stopped at 80 (baseline 5.084 V, 80-pixel minimum 4.821 V); matrix current was not measured during that sweep. The later matched sweeps used a 10% drop limit and 4.3 V absolute floor. For a 5.084 V baseline, the relative guard corresponds to approximately 4.576 V. The revised test starts at 60 lit LEDs, adds four per touch, and allows 60 seconds between steps. It retains eight runs and sends no matrix data frame at startup, verified on computer USB with zero frames sent. A computer USB session inhibits external load steps.

### Matched run 1 (4–64 pixels)

The dark matrix drew 0.1272 A. The 64-pixel stage was held for approximately 30 seconds until automatic timeout. All sixteen steps passed. Baseline 5.083 V, final minimum 4.886 V (3.88% drop). No reset or voltage fault.

| Full-white pixels | Matrix current (A) | Mean rail (V) | Min rail (V) |
|---:|---:|---:|---:|
| 4 | 0.2753 | 5.077 | 5.073 |
| 8 | 0.42 | 5.068 | 5.055 |
| 12 | 0.5612 | 5.042 | 5.033 |
| 16 | 0.7015 | 5.03 | 5.024 |
| 20 | 0.83 | 5.022 | 5.017 |
| 24 | 0.9727 | 5.015 | 5.009 |
| 28 | 1.1028 | 5.006 | 5.0 |
| 32 | 1.2283 | 4.993 | 4.974 |
| 36 | 1.354 | 4.969 | 4.959 |
| 40 | 1.472 | 4.956 | 4.948 |
| 44 | 1.5882 | 4.946 | 4.943 |
| 48 | 1.7012 | 4.943 | 4.94 |
| 52 | 1.8131 | 4.94 | 4.935 |
| 56 | 1.922 | 4.932 | 4.922 |
| 60 | 2.023 | 4.916 | 4.901 |
| 64 | 2.1214 | 4.896 | 4.886 |

### Matched run 3 (60–92 pixels)

The separate 60-pixel-start sweep reached its programmed endpoint of 92 pixels (five full rows and twelve pixels). All nine steps passed. The owner confirmed deliberately disconnecting power after the final reading. The retained record showed a power-on reset after confirming 92, with no voltage fault. The last stage retained 41 samples from settling, so this test does not establish a sustained 60-second hold at 92 pixels. Baseline 5.084 V.

| Full-white pixels | Matrix current (A) | Mean rail (V) | Min rail (V) |
|---:|---:|---:|---:|
| 60 | 2.0800 | 4.901 | 4.827 |
| 64 | 2.1580 | 4.891 | 4.883 |
| 68 | 2.2515 | 4.883 | 4.877 |
| 72 | 2.3507 | 4.878 | 4.874 |
| 76 | 2.4416 | 4.872 | 4.869 |
| 80 | 2.5392 | 4.868 | 4.864 |
| 84 | 2.617 | 4.863 | 4.856 |
| 88 | 2.702 | 4.854 | 4.840 |
| 92 | 2.781 | 4.840 | 4.826 |

At 92 pixels the matrix drew 2.781 A, with a mean rail of 4.840 V and minimum 4.826 V (5.07% drop). With the estimated controller allowance, total current was approximately 2.981 A, close to the charger's rating. An earlier approximate trial had readings of 2.653 A at 88, 2.74 A at 92 and 2.825 A at 96, with the pixel counts inferred from touches and the last readings difficult to obtain. These informed the current 92-pixel diagnostic cap (2.8 A estimated matrix ceiling). The firmware has no current sensor. The actual supply trip point was not reached in the matched run.

## Implications for the product firmware

The carrier and 5 V / 3 A supply successfully drove 64 full-white pixels on the 16×16 test panel. This provides a useful reference for the planned 8×8 product, but that separate panel's idle and active current need physical validation. A 16×16 full-white load, sustained temperatures, final enclosure operation, actual controller draw and charger/cable variation remain unqualified. Use these measured results when reviewing the first-batch brightness and power policy, and verify the assembled 8×8 product before selection of a production maximum. Retain the 400 mA estimated computer-USB session ceiling and the prohibition on simultaneous PC USB and external power in the current wiring.

The board currently has the RowLoadTester diagnostic image, which was compiled, uploaded and verified on COM3. It retains the previous run results. The next firmware session should check the live board and fitted matrix before flashing DragonPrototype. Production firmware has not yet been updated for these latest measurements.

Raw serial captures, matched CSV tables and detailed private test history are retained locally in the ignored `dragon-firmware/.tools/matrix16-live-20261220/` directory. These are physical observations; the earlier 18 native regression suites and successful C3 application build constitute separate software evidence.
