# First-batch 8×8 matrix current calibration — 22 December 2026

## Physical bench observations

The owner tested the intended 8×8 panel on the ESP32-C3 carrier with the
normal rated 5 V / 3 A charger at the carrier main input. Computer USB was
disconnected during external measurements. NFC and microphone were omitted.
The inline meter measured matrix-only current. The controller's current was
not separately measured. The temporary 64-pixel calibration sketch retained
each attempted pattern and its carrier divider ADC voltage statistics. All
15 stages settled and passed in run 3; the owner stopped the test after the
final measurement. The ADC uses the raw divider conversion, matching the
earlier 16×16 results, and is not an independent meter voltage measurement.

| Pattern | Active pixels | RGB drive | Matrix current (A) | Rail mean (V) | Rail min (V) |
|---|---:|---|---:|---:|---:|
| Dark | 0 | 0/0/0 | 0.0212 | 5.094 | 5.090 |
| Red | 64 | 128/0/0 | 0.382 | 5.074 | 5.057 |
| Red | 64 | 255/0/0 | 0.718 | 5.030 | 5.025 |
| Green | 64 | 0/128/0 | 0.373 | 5.074 | 5.069 |
| Green | 64 | 0/255/0 | 0.705 | 5.031 | 5.015 |
| Blue | 64 | 0/0/128 | 0.377 | 5.074 | 5.068 |
| Blue | 64 | 0/0/255 | 0.710 | 5.031 | 5.025 |
| White | 16 | 255/255/255 | 0.530 | 5.056 | 5.036 |
| White | 32 | 255/255/255 | 0.990 | 5.014 | 5.006 |
| White | 64 | 128/128/128 | 1.007 | 5.012 | 5.007 |
| White | 64 | 160/160/160 | 1.210 | 4.997 | 4.976 |
| White | 48 | 255/255/255 | 1.385 | 4.963 | 4.955 |
| White | 64 | 204/204/204 | 1.462 | 4.954 | 4.948 |
| White | 64 | 224/224/224 | 1.570 | 4.946 | 4.943 |
| White | 64 | 255/255/255 | 1.733 | 4.942 | 4.937 |

At full white the minimum reported rail was 4.937 V, 3.08% below the 5.094 V
dark baseline. At the selected 204/255 channel ceiling, matrix current was
1.462 A and the minimum rail 4.948 V. Increasing white output from 204 to 255
added 271 mA; the owner observed little perceived improvement near the top.
The 204/255 setting avoids that extra load during normal use. The short
stages do not quantify LED lifetime or closed-enclosure thermal endurance.

## Calibrated firmware policy

Subtract the measured 21.2 mA idle current and divide the remaining current by
the sum of PWM channel counts expressed at full drive. The six primary-colour
tests yielded 10.68–11.23 mA per equivalent full-drive channel. The white
stages yielded 8.92–10.60 mA per equivalent full-drive channel. Use a uniform
13 mA/channel product model, exceeding every measured equivalent coefficient
by at least 15.7%. Keep 64 mA panel idle (1 mA/LED), 200 mA controller reserve
and the additional 50 mA network reserve. The conservative 20 mA/channel
model remains active at 300 and 400 mA, including computer USB.

The external startup load sweep uses the same 13 mA coefficient from 500 mA
upwards, so a passing result corresponds to the model used in rendering.
The 2400 mA estimated session ceiling and normal 204/255 per-channel limit
remain in force. The final 2400 mA startup probe briefly reaches up to 219/255
before the accepted indication is capped at 204/255. Normal rendering can
now produce a full 64-pixel white frame at 204/255 when both user and ambient
gain reach 100%, compared with 138/255 under the previous model. This is an
increase in digital drive of approximately 48%; perceived brightness was
not instrumented. The darkest gain curve, computer USB limit and startup-only
voltage sampling are unchanged.

The model applies to the tested first-batch 8×8 configuration. Actual current
does not follow a perfectly linear curve. The uniform envelope is deliberately
conservative, and the 2400 mA ceiling is estimated rather than measured in
firmware. The 8×8 panel lot, controller draw, intended cable, enclosure
temperature and sustained Wi-Fi behavior still need product acceptance.

## Calibrated candidate checks

Software checks passed 72 Python tests, 18 native C++ suites and both pinned
ESP32-C3/ESP32-S3 builds. Regression checks include a full-white 2400 mA
session at 204/255 and the original conservative USB model. The C3 candidate
was uploaded on COM3 after owner-confirmed laptop-only power. Flash hashes
verified, saved library initialized, the 300/400 mA test windows passed,
and firmware validation reached VALID. Serial status reported a 400 mA
computer-USB ceiling, 20 mA/channel, 204/255 output cap and stopped supply ADC
sampling. The production candidate's external-only web and lighting check is
pending.

## Setup network investigation

The owner reported the dragon displaying after external-only boot while its
setup network was absent from the phone. The problem also occurred after
returning to USB-only power. There were no saved startup power failures.
The driver reported the expected SSID, visible flag, channel 1 and a started
AP interface, with an idle STA interface and default 20 dBm transmit setting.
These driver status values alone did not establish over-air visibility.

A temporary Wi-Fi-only AP diagnostic on channel 6 at 8.5 dBm was visible on
the owner's phone. The product startup now opens AP-only on channel 6 and
applies the existing 8.5 dBm radio policy after the AP start event. Home Wi-Fi
connection continues to enable STA through its existing readiness path.
After restoring the product image, a fresh Windows WLAN scan detected
Dragon-Kingdom-b80880 at 100% signal on channel 6. Earlier netsh scans returned
cached results, so they cannot isolate which radio setting corrected
visibility. The laptop then associated using the setup password and fetched
the live `/api/state` response, confirming C3, AP active and 400 mA USB ceiling.
Reconnection to the laptop's prior Wi-Fi profile was requested afterward.
Both pinned board builds pass with the change. Phone page access and
external-only startup still need confirming.
Serial Wi-Fi status now includes driver mode, AP started/IP, channel, hidden
flag, SSID match and client count without exposing the password.

## External product lighting follow-up

The product became reachable on home Wi-Fi at its assigned address. Its live
state confirmed C3, external-power mode, a 2400 mA estimated ceiling and Glow
100%. The initial 0.06–0.10 A matrix reading occurred with Glitter active and
15% ambient gain. After selecting Snowfall and illuminating the sensor, the
owner reported 1.44 A, close to the earlier 1.462 A full-white 204/255 test.
The owner subsequently reported an initial range of 1.35–1.45 A, later
settling to 1.25–1.35 A. Snowfall's supplied animation breathes FACE/BODY
between 65% and 100% on a two-second period. The follow-up API check showed
990,548 ms uninterrupted uptime, VALID firmware and home Wi-Fi connected,
with ambient gain then at 15%. Confirmation of sensor illumination at the
time of the later meter reading, elapsed hold time and physical warmth is
pending. These observations do not establish a temperature-related current
change or a closed-enclosure thermal rating.

The owner subsequently reported that the matrix was hot, with no flickering.
Live Glow was set to zero through the product API and the zero brightness
response was confirmed. Main-power removal and cooling were requested.
Enclosure condition and measured surface temperature are pending.
Sustained use at the calibrated maximum has not passed thermal acceptance.
The improved current estimate describes electrical demand; a suitable
sustained brightness limit still requires thermal measurements.

Raw measurements and ADC captures are in the ignored local directory
`dragon-firmware/.tools/matrix8-calibration-20261222/`, including matched CSV.
The temporary calibrator has a separate NVS namespace and does not change
stored dragon profiles or hardware voltage calibration.
