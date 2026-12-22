#include <Arduino.h>
#include <Adafruit_NeoPixel.h>
#include <ESP_I2S.h>
#include <PN532_I2C.h>
#include <Wire.h>
#include "PresetAnimation.h"

#if !defined(CONFIG_IDF_TARGET_ESP32C3)
#error "Select the ESP32-C3 carrier configuration."
#endif

namespace Bench {
constexpr uint8_t Width = 16;
constexpr uint16_t PixelCount = Width * Width;
constexpr uint16_t ControllerReserve = 120; // radio-free 80 MHz bench estimate
constexpr uint16_t UsbCeiling = 400;
constexpr uint16_t MaxChannelSum = 256; // summed 8-bit RGB counts across frame
static_assert(ControllerReserve + PixelCount + (MaxChannelSum * 20 + 254) / 255 <= UsbCeiling);
constexpr uint8_t SdaPin = 8, SclPin = 9;
constexpr uint8_t MicClockPin = 7, MicWordPin = 10, MicDataPin = 20;
constexpr uint32_t SceneDurationMs = 8000;
constexpr uint8_t SceneCount = 5;

enum class Mode { Idle, Animation, Nfc, Microphone };
Mode mode = Mode::Idle;
Adafruit_NeoPixel matrix(PixelCount, Config::DATA_PIN, NEO_GRB + NEO_KHZ800);
I2SClass microphone;
PN532_I2C nfc(Wire);
Dragon::RGB frame[PixelCount];
const Dragon::DragonPreset* scenes[3] = {};
const char* const sceneIds[] = {"blue", "sundew", "firefly"};
uint32_t modeStarted = 0, lastFrame = 0, lastReport = 0, lastVoltage = 0;
uint32_t renderedFrames = 0;
uint16_t peakEstimate = 0;
int previousScene = -1;
float rail = 0;
bool nfcStarted = false;
bool micStarted = false;
uint32_t micWindowStarted = 0, micSampleCount = 0;
double micSum = 0, micSquareSum = 0;
int32_t micPeak = 0;

float readRail() {
  uint32_t sum = 0;
  for (int i = 0; i < 8; ++i) sum += analogReadMilliVolts(Config::VOLTAGE_PIN);
  return sum / 8.0f * 0.006f;
}

bool railValid() {
  return rail >= 4.3f && rail <= 5.6f;
}

void clearPanel() {
  matrix.clear();
  matrix.show();
}

int16_t nfcCommand(const uint8_t* command, uint8_t length, uint8_t* reply, uint8_t capacity,
                   uint16_t timeout = 300) {
  if (nfc.writeCommand(command, length) != 0) return -1;
  return nfc.readResponse(reply, capacity, timeout);
}

void stop() {
  clearPanel();
  if (micStarted) {
    microphone.end();
    micStarted = false;
  }
  if (nfcStarted) {
    // RFConfiguration, RF field OFF.
    const uint8_t rfOff[] = {0x32, 0x01, 0x00};
    uint8_t response[8];
    if (nfcCommand(rfOff, sizeof(rfOff), response, sizeof(response)) < 0) {
      Serial.println("NFC RF-off acknowledgement failed; power-cycle board before changing connections.");
    }
    Wire.end();
    nfcStarted = false;
  }
  mode = Mode::Idle;
  Serial.println("OFF: matrix cleared; test stopped");
}

uint16_t pixelIndex(uint8_t x, uint8_t y) {
  // Assumed row-serpentine front view, matching the existing mirrored default.
  x = Width - 1 - x;
  return y * Width + ((y & 1) ? Width - 1 - x : x);
}

void putPixel(uint8_t x, uint8_t y, Dragon::RGB color, uint8_t maxSum) {
  uint16_t sum = uint16_t(color.r) + color.g + color.b;
  if (!sum) return;
  // Distribute the few available channel counts proportionally. Give any
  // rounding remainder to the strongest component, preserving a visible hue.
  Dragon::RGB output = Dragon::scaled(color, maxSum, sum);
  uint8_t remainder = maxSum - output.r - output.g - output.b;
  if (color.r >= color.g && color.r >= color.b) output.r += remainder;
  else if (color.g >= color.b) output.g += remainder;
  else output.b += remainder;
  frame[pixelIndex(x, y)] = output;
}

void renderAnimation(uint32_t elapsed) {
  for (auto& pixel : frame) pixel = {0, 0, 0};
  uint8_t scene = elapsed / SceneDurationMs;
  uint32_t phase = elapsed % SceneDurationMs;
  if (scene != previousScene) {
    previousScene = scene;
    Serial.printf("SCENE %u: %s\n", scene + 1,
                  scene < 3 ? scenes[scene]->name : scene == 3 ? "Rainbow wave" : "Comet chase");
  }

  if (scene < 3) {
    const auto& preset = *scenes[scene];
    // Place one emissive pixel in each 2x2 block of the original 8x8 image.
    // Rotate through the four positions slowly; use up to four RGB counts per block.
    uint8_t offset = (phase / 500) % 4;
    for (uint8_t y = 0; y < 8; ++y) {
      for (uint8_t x = 0; x < 8; ++x) {
        auto c = Dragon::presetColor(preset, preset.pixels[y * 8 + x],
                                     Dragon::ZONES[y][x], x, y, phase);
        uint8_t peak = max(c.r, max(c.g, c.b));
        uint8_t level = peak ? max(1, (4 * peak + 127) / 255) : 0;
        putPixel(x * 2 + (offset & 1), y * 2 + (offset >> 1), c, level);
      }
    }
  } else if (scene == 3) {
    for (uint8_t x = 0; x < Width; ++x) {
      float wave = 7.5f + 6.5f * sinf(x * 0.45f - phase * 0.006f);
      uint8_t y = uint8_t(wave);
      auto color = Dragon::hueRgb(uint16_t(phase / 5 + x * 80));
      putPixel(x, y, color, 8);
      if (y + 1 < Width) putPixel(x, y + 1, color, 3);
    }
  } else {
    uint16_t head = (phase / 45) % PixelCount;
    for (uint8_t i = 0; i < 16; ++i) {
      uint16_t p = (head + PixelCount - i) % PixelCount;
      uint8_t y = p / Width, x = p % Width;
      if (y & 1) x = Width - 1 - x;
      auto color = Dragon::hueRgb(uint16_t(phase / 8 + i * 45));
      putPixel(x, y, color, uint8_t(12 - i / 2));
    }
  }

  uint32_t channelSum = 0;
  for (const auto& pixel : frame) channelSum += pixel.r + pixel.g + pixel.b;
  if (channelSum > MaxChannelSum) {
    Serial.println("STOP: animation frame exceeds USB estimate");
    stop();
    return;
  }
  uint16_t estimate = ControllerReserve + PixelCount + (channelSum * 20 + 254) / 255;
  peakEstimate = max(peakEstimate, estimate);
  for (uint16_t i = 0; i < PixelCount; ++i) {
    matrix.setPixelColor(i, frame[i].r, frame[i].g, frame[i].b);
  }
  matrix.show();
  ++renderedFrames;
}

void startAnimation() {
  if (!railValid()) {
    Serial.printf("START blocked: rail estimate %.2f V\n", rail);
    return;
  }
  for (auto* preset : scenes) {
    if (!preset) {
      Serial.println("START blocked: expected catalog preset missing");
      return;
    }
  }
  mode = Mode::Animation;
  modeStarted = millis();
  lastFrame = 0;
  previousScene = -1;
  renderedFrames = 0;
  peakEstimate = 0;
  Serial.println("START: 40-second low-power animation sequence");
}

void scanI2cBus() {
  pinMode(SdaPin, INPUT_PULLUP);
  pinMode(SclPin, INPUT_PULLUP);
  delay(20);
  Serial.printf("I2C idle levels: SDA GPIO8=%d SCL GPIO9=%d\n",
                digitalRead(SdaPin), digitalRead(SclPin));
  if (!Wire.begin(SdaPin, SclPin, 100000)) {
    Serial.println("I2C scan: bus initialization failed");
    return;
  }
  Wire.setTimeOut(25);
  uint8_t found = 0;
  for (uint8_t address = 0x08; address < 0x78; ++address) {
    Wire.beginTransmission(address);
    if (Wire.endTransmission() == 0) {
      ++found;
      Serial.printf("I2C address responding: 0x%02X\n", address);
    }
    delay(2);
  }
  Wire.end();
  Serial.printf("I2C scan complete: %u responding addresses\n", found);
}

void startNfc() {
  // NFC RF-field current is additional to matrix idle current. The command is
  // for bench testing with the matrix physically disconnected.
  clearPanel();
  if (!Wire.begin(SdaPin, SclPin, 100000)) {
    Serial.println("NFC: I2C initialization failed");
    return;
  }
  Wire.setTimeOut(25);
  nfcStarted = true;
  nfc.wakeup();

  uint8_t reply[64] = {};
  const uint8_t firmware[] = {0x02};
  int16_t length = nfcCommand(firmware, sizeof(firmware), reply, sizeof(reply));
  if (length != 4 || reply[0] != 0x32) {
    Serial.println("NFC: PN532 firmware response missing; check power/I2C mode");
    stop();
    return;
  }
  Serial.printf("PN532 detected: firmware %u.%u\n", reply[1], reply[2]);
  const uint8_t sam[] = {0x14, 0x01, 0x14, 0x00};
  const uint8_t retries[] = {0x32, 0x05, 0xFF, 0x01, 0x01};
  if (nfcCommand(sam, sizeof(sam), reply, sizeof(reply)) < 0 ||
      nfcCommand(retries, sizeof(retries), reply, sizeof(reply)) < 0) {
    Serial.println("NFC: SAM/RF configuration failed");
    stop();
    return;
  }
  mode = Mode::Nfc;
  modeStarted = millis();
  lastFrame = 0;
  Serial.println("NFC: scan ISO14443A tags now, test ends after 30 seconds");
}

void scanNfc() {
  uint8_t reply[64] = {};
  const uint8_t scan[] = {0x4A, 0x01, 0x00};
  int16_t length = nfcCommand(scan, sizeof(scan), reply, sizeof(reply), 300);
  if (length < 0) {
    Serial.println("NFC: scan command timed out or failed");
    stop();
    return;
  }
  if (length == 1 && reply[0] == 0) return;
  if (length < 6 || reply[0] != 1) {
    Serial.println("NFC: unexpected tag response");
    return;
  }
  uint8_t uidLength = reply[5];
  if ((uidLength != 4 && uidLength != 7 && uidLength != 10) || length < 6 + uidLength) {
    Serial.println("NFC: invalid UID length");
    return;
  }
  Serial.print("NFC UID: ");
  for (uint8_t i = 0; i < uidLength; ++i) Serial.printf("%02X", reply[6 + i]);
  Serial.println();
}

void startMic() {
  clearPanel();
  microphone.setPins(MicClockPin, MicWordPin, -1, MicDataPin);
  if (!microphone.begin(I2S_MODE_STD, 16000, I2S_DATA_BIT_WIDTH_32BIT,
                        I2S_SLOT_MODE_STEREO)) {
    Serial.println("MIC: I2S initialization failed");
    return;
  }
  micStarted = true;
  mode = Mode::Microphone;
  modeStarted = millis();
  lastFrame = 0;
  micWindowStarted = modeStarted;
  micSampleCount = 0;
  micSum = micSquareSum = 0;
  micPeak = 0;
  Serial.println("MIC: 16 kHz stereo 32-bit slots, measuring left-channel level for 30 seconds");
}

void measureMic() {
  int32_t samples[256];
  size_t bytesRead = 0;
  esp_err_t error = i2s_channel_read(microphone.rxChan(), samples, sizeof(samples),
                                      &bytesRead, 50);
  if (error != ESP_OK || bytesRead < 8) {
    Serial.println("MIC: no samples received");
    stop();
    return;
  }
  size_t count = bytesRead / (2 * sizeof(int32_t));
  for (size_t i = 0; i < count; ++i) {
    // Left slot, signed 24-bit sample occupying the top bits of 32-bit I2S word.
    int32_t sample = samples[i * 2] >> 8;
    micSum += sample;
    micSquareSum += double(sample) * sample;
    micPeak = max(micPeak, abs(sample));
  }
  micSampleCount += count;
  uint32_t now = millis();
  if (now - micWindowStarted >= 500) {
    double mean = micSum / micSampleCount;
    double variance = max(0.0, micSquareSum / micSampleCount - mean * mean);
    Serial.printf("MIC left samples=%lu RMS=%.1f peak=%ld\n",
                  (unsigned long)micSampleCount, sqrt(variance), (long)micPeak);
    micWindowStarted = now;
    micSampleCount = 0;
    micSum = micSquareSum = 0;
    micPeak = 0;
  }
}
}

void setup() {
  using namespace Bench;
  Serial.begin(115200);
  matrix.begin();
  clearPanel();
  analogReadResolution(12);
  analogSetPinAttenuation(Config::VOLTAGE_PIN, ADC_11db);
  pinMode(Config::TOUCH_PIN, INPUT_PULLDOWN);
  for (uint8_t i = 0; i < 3; ++i) {
    for (const auto& preset : Dragon::DRAGON_PRESETS) {
      if (strcmp(sceneIds[i], preset.id) == 0) {
        scenes[i] = &preset;
        break;
      }
    }
  }
}

void loop() {
  using namespace Bench;
  uint32_t now = millis();
  if (now - lastVoltage >= 250) {
    lastVoltage = now;
    rail = readRail();
    if (mode != Mode::Idle && !railValid()) {
      Serial.printf("STOP: invalid rail estimate %.2f V\n", rail);
      stop();
    }
  }
  if (Serial.available()) {
    char command = Serial.read();
    if (command == 'x') stop();
    if (command == 'i') {
      if (mode != Mode::Idle) stop();
      if (railValid()) scanI2cBus();
    }
    if (command == 'a' || command == 'n' || command == 'm') {
      if (mode != Mode::Idle) stop();
      if (command == 'a') startAnimation();
      else if (!railValid()) Serial.println("START blocked: invalid rail");
      else if (command == 'n') startNfc();
      else startMic();
    }
  }

  now = millis();
  if (mode == Mode::Animation) {
    uint32_t elapsed = now - modeStarted;
    if (elapsed >= SceneCount * SceneDurationMs) {
      Serial.printf("ANIMATION COMPLETE: frames=%lu peak estimate=%u mA\n",
                    (unsigned long)renderedFrames, peakEstimate);
      stop();
    } else if (now - lastFrame >= 50) {
      lastFrame = now;
      renderAnimation(elapsed);
    }
  } else if (mode == Mode::Nfc || mode == Mode::Microphone) {
    if (now - modeStarted >= 30000) stop();
    else if (mode == Mode::Microphone) measureMic();
    else if (now - lastFrame >= 500) {
      lastFrame = now;
      scanNfc();
    }
  }
  if (now - lastReport >= 2000) {
    lastReport = now;
    Serial.printf("STATUS mode=%u rail=%.2f V touch=%d LDR=%d frames=%lu\n",
                  unsigned(mode), rail, digitalRead(Config::TOUCH_PIN),
                  analogRead(Config::LIGHT_PIN), (unsigned long)renderedFrames);
    if (mode == Mode::Idle) Serial.println("a=animation, x=off; i=I2C scan, n=NFC, m=mic (disconnect matrix first)");
  }
  delay(5);
}



