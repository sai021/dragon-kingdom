# Edge-mounted GL5528 ambient sensor

User selected the 5528 LDR used in the original circuit. Replace digital U8
LTR-303ALS-01 with LDR1 GL5528. Reuse R40 as 10k 1% to ground and C43 as
100nF from the divider junction to ground. The LDR connects to 3V3; more light
raises LIGHT_ADC, matching the original circuit's sensing direction.

LIGHT_ADC uses ESP32 module pad12, GPIO8 / ADC1_CH7. The microphone data input
moves from GPIO8 to module pad32 / GPIO39. This is a V2 pin-map revision;
existing firmware is not automatically compatible.

The proposed part is Senba GL5528, LCSC C125627, with 3mm lead pitch. LCSC's
page reported 8,530 pieces, minimum/multiple 10, during the sourcing review.
Other 5528 suppliers may have different pitches and bodies. Match the actual
purchase drawing and sample to the footprint before manufacture.

Place its pads at the right PCB edge, clear of the mounting holes and connectors.
Factory fit the through-hole part and form its leads so the sensing face looks
through an enclosure window. Final lead length, face orientation, body clearance
and printed support depend on the enclosure. Keep matrix light out of the window.
Through-hole assembly and forming must be included in the factory quote.

The divider output is 3.3 * 10k / (R_LDR + 10k). Nominal examples: 1M gives
33mV, 20k gives 1.10V and 10k gives 1.65V. Very bright illumination approaches
3V3 and can saturate the ADC's useful measurement range; firmware must clamp
brightness and calibrate dark/bright endpoints. This is relative ambient sensing,
not a calibrated lux measurement. The filter's time constant is at most about
1ms from a 10k Thevenin resistance and 100nF; firmware smoothing remains useful.

No physical V2 light-response test is claimed. Confirm cover/uncover response
and minimum/maximum brightness in the completed enclosure.

- [LCSC GL5528](https://www.lcsc.com/product-detail/Photoresistors_GL5528_C125627.html)
- [Espressif ADC and filter guidance](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32s3/schematic-checklist.html)
- Original project wiring: `../../HARDWARE-WIRING.md`
