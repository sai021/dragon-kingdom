#include <Arduino.h>
#include <Adafruit_NeoPixel.h>
#include <ESP_I2S.h>
#include <PN532_I2C.h>
#include <Wire.h>
#include <atomic>
#include "PresetAnimation.h"

#if !defined(CONFIG_IDF_TARGET_ESP32C3) || !ARDUINO_USB_MODE || !ARDUINO_USB_CDC_ON_BOOT
#error "Select ESP32-C3 with hardware USB CDC enabled."
#endif

namespace Live {
#ifndef CARRIER_LIVE_WIDTH
#define CARRIER_LIVE_WIDTH 16
#endif
constexpr uint8_t Width = CARRIER_LIVE_WIDTH;
constexpr uint16_t PixelCount = Width * Width;
constexpr uint16_t MaxChannelSum = 256;
constexpr uint8_t NfcSda = 8, NfcScl = 9;
constexpr uint8_t MicBclk = 7, MicWs = 10, MicSd = 20;
constexpr uint16_t ControllerAllowanceMa = 120;
constexpr uint16_t NfcAllowanceMa = 150;
constexpr uint16_t MicAllowanceMa = 5;
constexpr uint16_t EstimatedMaxMa = ControllerAllowanceMa + NfcAllowanceMa +
                                   MicAllowanceMa + PixelCount +
                                   (MaxChannelSum * 20 + 254) / 255;
static_assert(Width == 8 || Width == 16, "Use an 8x8 or 16x16 matrix.");
static_assert(Width != 8 || EstimatedMaxMa <= 400, "8x8 USB budget exceeded.");
constexpr bool UsbAllowed = EstimatedMaxMa <= 400;

Adafruit_NeoPixel matrix(PixelCount, Config::DATA_PIN, NEO_GRB + NEO_KHZ800);
I2SClass mic;
PN532_I2C reader(Wire);
QueueHandle_t tagEvents = nullptr;
std::atomic<bool> readerRunning(false), readerReady(false), readerFailed(false), readerStop(false);
Dragon::RGB frame[PixelCount];
bool running = false, micRunning = false;
bool touchArmed = false, touchStable = false, touchRaw = false;
uint32_t touchChanged = 0, started = 0, lastFrame = 0, lastRail = 0, lastReport = 0;
uint8_t dragonIndex = Dragon::DEFAULT_PRESET;
uint8_t reaction = 0;
float rail = 0, energy = 0, noiseFloor = 10000;
float audioRms = 0, audioPeak = 0, envelope = 0;
uint32_t noiseSamples = 0;

float readRail() {
  uint32_t sum = 0;
  for (uint8_t i = 0; i < 8; ++i) sum += analogReadMilliVolts(Config::VOLTAGE_PIN);
  return sum * 0.006f / 8;
}

bool railValid(float value) {
  return value >= 4.3f && value <= 5.5f;
}

void clearPanel() {
  matrix.clear();
  matrix.show();
}

int16_t commandNfc(const uint8_t* command, uint8_t length, uint8_t* reply, uint8_t capacity,
                   uint16_t timeout = 300) {
  if (reader.writeCommand(command, length) != 0) return -1;
  return reader.readResponse(reply, capacity, timeout);
}

void readerTask(void*) {
  bool busReady = Wire.begin(NfcSda, NfcScl, 100000);
  bool configured = false;
  if (busReady) {
    Wire.setTimeOut(25);
    reader.wakeup();
    uint8_t reply[64] = {};
    const uint8_t version[] = {0x02};
    const uint8_t sam[] = {0x14, 0x01, 0x14, 0x00};
    const uint8_t retries[] = {0x32, 0x05, 0xFF, 0x01, 0x01};
    if (commandNfc(version, sizeof(version), reply, sizeof(reply)) == 4 &&
        reply[0] == 0x32 &&
        commandNfc(sam, sizeof(sam), reply, sizeof(reply)) >= 0 &&
        commandNfc(retries, sizeof(retries), reply, sizeof(reply)) >= 0) {
      configured = true;
      readerReady.store(true);
    }
  }
  if (!configured) readerFailed.store(true);

  uint8_t lastUid[10] = {};
  uint8_t lastLength = 0, absentPolls = 0, failures = 0;
  bool present = false;
  while (configured && !readerStop.load()) {
    uint8_t reply[64] = {};
    const uint8_t scan[] = {0x4A, 0x01, 0x00};
    int16_t length = commandNfc(scan, sizeof(scan), reply, sizeof(reply));
    if (length == 1 && reply[0] == 0) {
      failures = 0;
      if (++absentPolls >= 2) {
        present = false;
        absentPolls = 2;
      }
    } else if (length >= 6 && reply[0] == 1 &&
               (reply[5] == 4 || reply[5] == 7 || reply[5] == 10) &&
               length >= 6 + reply[5]) {
      failures = absentPolls = 0;
      uint8_t uidLength = reply[5];
      if (!present || uidLength != lastLength || memcmp(lastUid, reply + 6, uidLength)) {
        const uint8_t event = 1;
        if (xQueueSend(tagEvents, &event, 0) == pdTRUE) {
          memcpy(lastUid, reply + 6, uidLength);
          lastLength = uidLength;
          present = true;
        }
      }
    } else if (++failures >= 3) {
      readerFailed.store(true);
      break;
    }
    delay(150);
  }
  if (busReady) {
    const uint8_t rfOff[] = {0x32, 0x01, 0x00};
    uint8_t reply[8] = {};
    if (configured && commandNfc(rfOff, sizeof(rfOff), reply, sizeof(reply)) < 0) {
      readerFailed.store(true);
      Serial.println("NFC RF-off acknowledgement missing; power-cycle.");
    }
    Wire.end();
  }
  readerReady.store(false);
  readerRunning.store(false);
  vTaskDelete(nullptr);
}

void stopLive(const char* reason) {
  running = false;
  clearPanel();
  readerStop.store(true);
  if (micRunning) {
    mic.end();
    micRunning = false;
  }
  Serial.printf("STOP: %s\n", reason);
}

void startLive() {
  if ((!UsbAllowed && HWCDC::isPlugged()) || millis() < 3000 || !railValid(rail) ||
      readerRunning.load() || !tagEvents) {
    Serial.println("Start requires valid rail, allowed power mode and idle NFC.");
    return;
  }
  clearPanel();
  mic.setPins(MicBclk, MicWs, -1, MicSd);
  if (!mic.begin(I2S_MODE_STD, 16000, I2S_DATA_BIT_WIDTH_32BIT, I2S_SLOT_MODE_STEREO)) {
    Serial.println("Microphone initialization failed.");
    return;
  }
  micRunning = true;
  xQueueReset(tagEvents);
  readerStop.store(false);
  readerReady.store(false);
  readerFailed.store(false);
  readerRunning.store(true);
  if (xTaskCreate(readerTask, "nfc-live", 4096, nullptr, 1, nullptr) != pdPASS) {
    readerRunning.store(false);
    stopLive("NFC task creation failed");
    return;
  }
  started = millis();
  lastFrame = 0;
  noiseSamples = 0;
  noiseFloor = 10000;
  energy = audioRms = audioPeak = envelope = 0;
  running = true;
  Serial.printf("Live mode: %s, max estimated %u mA, USB allowed=%d\n",
                Dragon::DRAGON_PRESETS[dragonIndex].name, EstimatedMaxMa, UsbAllowed);
}

void readAudio() {
  int32_t samples[256];
  size_t bytes = 0;
  if (i2s_channel_read(mic.rxChan(), samples, sizeof(samples), &bytes, 50) != ESP_OK || bytes < 8) {
    stopLive("microphone read failed");
    return;
  }
  size_t count = bytes / (2 * sizeof(int32_t));
  double sum = 0, squares = 0;
  int32_t smallest = INT32_MAX, largest = INT32_MIN;
  for (size_t i = 0; i < count; ++i) {
    int32_t sample = samples[2 * i] >> 8;
    sum += sample;
    squares += double(sample) * sample;
    smallest = min(smallest, sample);
    largest = max(largest, sample);
  }
  double mean = sum / count;
  audioRms = sqrt(max(0.0, squares / count - mean * mean));
  // Removing the DC component from peak detection prevents a fixed offset
  // from falsely saturating the response.
  audioPeak = max(float(largest - mean), float(mean - smallest));
  uint32_t age = millis() - started;
  if (age < 500) return;
  if (age < 2000) {
    noiseFloor += (audioRms - noiseFloor) / ++noiseSamples;
    envelope = noiseFloor;
    energy = 0;
    return;
  }
  float baseline = max(8000.0f, noiseFloor);
  envelope += (audioRms - envelope) * (audioRms > envelope ? 0.28f : 0.07f);

  // Ignore ordinary variations around the local background. Roughly
  // twice the baseline begins a reaction; eight times reaches full glow.
  float ratio = max(1.0f, envelope / baseline);
  float level = constrain((log2f(ratio) - 1.1f) / 1.9f, 0.0f, 1.0f);
  float peakRatio = max(1.0f, audioPeak / (baseline * 12.0f));
  float transient = ratio >= 1.4f ? constrain(log2f(peakRatio) / 3.0f, 0.0f, 0.70f) : 0.0f;
  float target = max(level, transient);
  // Moderate attack and a gradual release avoid short brightness flicker.
  energy += (target - energy) * (target > energy ? 0.085f : 0.018f);

  // Follow a quietening room quickly and a sustained louder room slowly.
  // This also recovers from an unrepresentative startup noise calibration.
  float adjustment = envelope < noiseFloor ? 0.005f : 0.0015f;
  noiseFloor = max(8000.0f, noiseFloor + adjustment * (envelope - noiseFloor));

}

void advanceDragon() {
  do {
    dragonIndex = (dragonIndex + 1) % Dragon::PRESET_COUNT;
  } while (Dragon::PRESET_RETIRED[dragonIndex]);
  reaction = (reaction + 1) % 3;
  Serial.printf("Dragon changed: %s, reaction=%u\n",
                Dragon::DRAGON_PRESETS[dragonIndex].name, reaction);
}

uint16_t pixelIndex(uint8_t x, uint8_t y) {
  x = Width - 1 - x;
  return y * Width + ((y & 1) ? Width - 1 - x : x);
}

Dragon::RGB dimColor(Dragon::RGB color, uint8_t count) {
  uint8_t values[] = {color.r, color.g, color.b};
  uint16_t sum = uint16_t(color.r) + color.g + color.b;
  if (!sum) return {0, 0, 0};
  uint8_t output[3] = {};
  uint16_t residual[3] = {};
  uint8_t used = 0;
  for (uint8_t i = 0; i < 3; ++i) {
    uint16_t scaled = uint16_t(values[i]) * count;
    output[i] = scaled / sum;
    residual[i] = scaled % sum;
    used += output[i];
  }
  // Largest-remainder quantization retains secondary colours at very low output.
  while (used < count) {
    uint8_t best = 0;
    for (uint8_t i = 1; i < 3; ++i) {
      if (residual[i] > residual[best]) best = i;
    }
    ++output[best];
    residual[best] = 0;
    ++used;
  }
  return {output[0], output[1], output[2]};
}

void render(uint32_t now) {
  if (!readerReady.load()) return; // wait dark until the reader is configured
  for (auto& pixel : frame) pixel = {0, 0, 0};
  const auto& preset = Dragon::DRAGON_PRESETS[dragonIndex];
  for (uint8_t y = 0; y < 8; ++y) {
    for (uint8_t x = 0; x < 8; ++x) {
      auto zone = Dragon::ZONES[y][x];
      auto base = preset.pixels[y * 8 + x];
      float wave;
      if (reaction == 0) {
        // Wings pulse with sound, with motion sweeping toward their edges.
        wave = Dragon::fullWingZone(zone) ?
               0.6f + 0.4f * sinf(now * 0.009f + fabsf(x - 3.5f)) : 0.25f;
      } else if (reaction == 1) {
        // Radial ripple spreads from the dragon's centre.
        float distance = hypotf(x - 3.5f, y - 3.5f);
        wave = 0.5f + 0.5f * sinf(now * 0.008f - distance * 1.5f);
      } else {
        // Sound-driven columns sweep upward through the palette.
        float height = energy * 7.5f + 0.8f * sinf(now * 0.006f + x * 0.8f);
        wave = (7 - y) <= height ? 1.0f : 0.15f;
      }
      float intensity = energy < 0.15f ? 0.0f : constrain(energy * wave, 0.0f, 1.0f);
      uint8_t counts = uint8_t(1 + roundf(3 * intensity));
      auto color = Dragon::mixRgb(base, preset.accent, uint8_t(128 * intensity));
      constexpr uint8_t scale = Width / 8;
      frame[pixelIndex(scale * x, scale * y)] = dimColor(color, counts);
    }
  }
  uint32_t sum = 0;
  for (const auto& c : frame) sum += c.r + c.g + c.b;
  if (sum > MaxChannelSum) {
    stopLive("frame exceeded channel budget");
    return;
  }
  for (uint16_t i = 0; i < PixelCount; ++i) {
    matrix.setPixelColor(i, frame[i].r, frame[i].g, frame[i].b);
  }
  matrix.show();
}

void pollTouch(uint32_t now) {
  bool value = digitalRead(Config::TOUCH_PIN);
  if (value != touchRaw) {
    touchRaw = value;
    touchChanged = now;
  }
  if (now - touchChanged < 50) return;
  if (!touchArmed) {
    if (!value && now >= 3000) touchArmed = true;
    touchStable = value;
    return;
  }
  if (value == touchStable) return;
  touchStable = value;
  if (!value) {
    if (running) stopLive("touch");
    else startLive();
  }
}
}

void setup() {
  using namespace Live;
  Serial.begin(115200);
  matrix.begin();
  clearPanel();
  pinMode(Config::TOUCH_PIN, INPUT_PULLDOWN);
  analogReadResolution(12);
  analogSetPinAttenuation(Config::VOLTAGE_PIN, ADC_11db);
  tagEvents = xQueueCreate(4, sizeof(uint8_t));
}

void loop() {
  using namespace Live;
  uint32_t now = millis();
  if (now - lastRail >= 250) {
    lastRail = now;
    rail = readRail();
  }
  if (running && ((!UsbAllowed && HWCDC::isPlugged()) || !railValid(rail) || readerFailed.load())) {
    stopLive("power or NFC fault");
  }
  pollTouch(now);
  if (Serial.available()) {
    char command = Serial.read();
    if (command == 'x') stopLive("serial stop");
    if (command == 'g' && !running) startLive();
  }
  if (running) {
    readAudio();
    uint8_t event;
    while (xQueueReceive(tagEvents, &event, 0) == pdTRUE) advanceDragon();
    if (running && now - lastFrame >= 40) {
      lastFrame = now;
      render(now);
    }
  }
  if (now - lastReport >= 2000) {
    lastReport = now;
    Serial.printf("LIVE running=%d USB=%d rail=%.2f NFC=%d energy=%.2f RMS=%.0f peak=%.0f floor=%.0f dragon=%s\n",
                  running, HWCDC::isPlugged(), rail, readerReady.load(), energy,
                  audioRms, audioPeak, noiseFloor, Dragon::DRAGON_PRESETS[dragonIndex].name);
  }
  delay(running ? 1 : 10);
}

