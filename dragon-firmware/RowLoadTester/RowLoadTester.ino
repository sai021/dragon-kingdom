#include <Arduino.h>
#include <Adafruit_NeoPixel.h>
#include <Preferences.h>
#include <esp_system.h>
#include <stddef.h>
#include <string.h>

#if !defined(CONFIG_IDF_TARGET_ESP32C3) || !ARDUINO_USB_MODE || !ARDUINO_USB_CDC_ON_BOOT
#error "Select ESP32-C3 with hardware USB CDC."
#endif

namespace LoadTest {
constexpr uint8_t Width = 16;
constexpr uint16_t PixelCount = Width * Width;
constexpr uint8_t MatrixPin = 3, TouchPin = 2, VoltagePin = 1;
constexpr uint8_t PixelsPerStep = 4;
constexpr uint16_t StartPixels = 60;
constexpr uint8_t StepCount = PixelCount / PixelsPerStep;
constexpr uint16_t ControllerReserveMa = 200;
constexpr uint16_t ExternalCurrentLimitMa = 3000;
#ifndef ROW_LOAD_BENCH_LIMITED
#define ROW_LOAD_BENCH_LIMITED 0
#endif
constexpr bool BenchCurrentLimited = ROW_LOAD_BENCH_LIMITED != 0;
constexpr uint16_t MatrixCurrentCapMa = 2800;
// Previous inline meter readings, including matrix idle: 92 pixels =
// approximately 2740 mA, 96 pixels = approximately 2825 mA.
constexpr uint16_t NormalSupplyMaxPixels = 92;
constexpr uint16_t NormalSupplyObservedMaxMa = 2740;
constexpr uint16_t MaximumPixels = BenchCurrentLimited ? PixelCount : NormalSupplyMaxPixels;
static_assert(NormalSupplyObservedMaxMa <= MatrixCurrentCapMa);
static_assert(ControllerReserveMa + MatrixCurrentCapMa <= ExternalCurrentLimitMa);
static_assert(StartPixels <= MaximumPixels && StartPixels % PixelsPerStep == 0);
constexpr uint32_t HoldTimeMs = 60000;
constexpr uint32_t PassTimeMs = 2000;
constexpr uint8_t SagLimitPercent = 10;
constexpr uint16_t MinimumRailMv = 4300;
constexpr uint8_t HistoryCapacity = 8;

// Reference worst-case model. The normal charger endpoint uses the
// previous inline meter readings; only the bench variant has an adjustable
// hardware current limit.
constexpr uint16_t estimatedMa(uint16_t pixels) {
  return ControllerReserveMa + PixelCount + pixels * 60;
}
static_assert(PixelCount % PixelsPerStep == 0);

enum class State : uint8_t { Empty, Attempted, Passed, Fault, Stopped, Interrupted, Cleared };

struct StageReading {
  uint32_t sumMv = 0;
  uint16_t samples = 0;
  uint16_t minMv = 0;
  uint16_t maxMv = 0;
  uint16_t lastMv = 0;

  void add(uint16_t mv) {
    if (!samples) minMv = maxMv = mv;
    else {
      minMv = min(minMv, mv);
      maxMv = max(maxMv, mv);
    }
    lastMv = mv;
    sumMv += mv;
    ++samples;
  }

  uint16_t meanMv() const {
    return samples ? uint16_t((sumMv + samples / 2) / samples) : 0;
  }
};

struct Record {
  uint32_t magic = 0x524F5733;
  uint32_t runId = 0;
  uint16_t version = 3;
  State state = State::Empty;
  uint8_t resetReason = 0;
  uint16_t attempted = 0;
  uint16_t confirmed = 0;
  uint16_t baselineMv = 0;
  uint8_t benchLimited = 0;
  uint8_t voltagePolicy = 1; // 0: original 5%/4.5 V, 1: 10%/4.3 V
  StageReading stages[StepCount] = {};
  uint32_t checksum = 0;
};

Adafruit_NeoPixel matrix(PixelCount, MatrixPin, NEO_GRB + NEO_KHZ800);
Preferences preferences;
Record record{};
uint32_t nextRunId = 1;
bool storageReady = false, recordPresent = false, recoveryRequired = false;
bool matrixStarted = false, usbSession = false, active = false, stepPassed = false;
bool touchArmed = false, touchRaw = false, touchStable = false, longHandled = false;
uint32_t touchChanged = 0, pressedAt = 0, stepStarted = 0;
uint32_t lastSample = 0, lastReport = 0, frameWrites = 0;
uint16_t pixels = 0, railMv = 0;
uint8_t lowSamples = 0;

uint32_t checksum(const Record& r) {
  uint32_t hash = 2166136261u;
  const auto* bytes = reinterpret_cast<const uint8_t*>(&r);
  for (size_t i = 0; i < offsetof(Record, checksum); ++i) hash = (hash ^ bytes[i]) * 16777619u;
  return hash;
}

bool validRecord(const Record& r) {
  return r.magic == 0x524F5733 && r.version == 3 && r.runId != 0 &&
         uint8_t(r.state) <= uint8_t(State::Cleared) && r.benchLimited <= 1 && r.voltagePolicy <= 1 &&
         r.attempted <= PixelCount && r.attempted % PixelsPerStep == 0 &&
         r.confirmed <= r.attempted && r.confirmed % PixelsPerStep == 0 &&
         r.checksum == checksum(r);
}

void runKey(uint8_t slot, char* key, size_t length) {
  snprintf(key, length, "run%u", unsigned(slot));
}

bool readRun(uint8_t slot, Record& value) {
  if (!storageReady) return false;
  char key[8];
  runKey(slot, key, sizeof(key));
  return preferences.getBytesLength(key) == sizeof(value) &&
         preferences.getBytes(key, &value, sizeof(value)) == sizeof(value) &&
         validRecord(value) && value.runId % HistoryCapacity == slot;
}

bool saveRecord() {
  if (!storageReady || !record.runId) return false;
  char key[8];
  runKey(record.runId % HistoryCapacity, key, sizeof(key));
  record.checksum = checksum(record);
  Record check{};
  bool ok = preferences.putBytes(key, &record, sizeof(record)) == sizeof(record) &&
            preferences.getBytes(key, &check, sizeof(check)) == sizeof(check) &&
            validRecord(check) && !memcmp(&record, &check, sizeof(record));
  if (ok) recordPresent = true;
  return ok;
}

const char* stateName(State state) {
  switch (state) {
    case State::Empty: return "empty";
    case State::Attempted: return "attempted";
    case State::Passed: return "passed";
    case State::Fault: return "voltage fault";
    case State::Stopped: return "stopped";
    case State::Interrupted: return "interrupted by reset/power cycle";
    case State::Cleared: return "cleared";
  }
  return "unknown";
}

uint16_t readRailMv() {
  uint32_t sum = 0;
  for (uint8_t i = 0; i < 8; ++i) sum += analogReadMilliVolts(VoltagePin);
  return uint16_t((sum * 6 + 4) / 8);
}

bool validRail(uint16_t mv) {
  return mv >= MinimumRailMv && mv <= 5500;
}

bool excessiveSag(uint16_t mv) {
  return mv < MinimumRailMv ||
         uint32_t(mv) * 100 < uint32_t(record.baselineMv) * (100 - SagLimitPercent);
}

uint16_t pixelIndex(uint8_t x, uint8_t y) {
  x = Width - 1 - x;
  return y * Width + ((y & 1) ? Width - 1 - x : x);
}

// This is the sole frame-writing path. It is called by touch or a safety
// stop during an active test. Startup and the idle loop never invoke it.
void sendFrame(uint16_t count) {
  if (!matrixStarted) {
    matrix.begin();
    matrixStarted = true;
  }
  matrix.clear();
  for (uint16_t i = 0; i < count; ++i) {
    uint8_t x = i % Width;
    uint8_t y = Width - 1 - i / Width;
    matrix.setPixelColor(pixelIndex(x, y), 255, 255, 255);
  }
  matrix.show();
  ++frameWrites;
}

void printSummary(const Record& value) {
  Serial.printf("RESULT run=%lu mode=%s state=%s attempted=%u confirmed=%u baseline=%u mV reset=%u sag_limit=%u%% floor=%u mV\n",
                (unsigned long)value.runId, value.benchLimited ? "bench-limited" : "normal-charger-cap",
                stateName(value.state), value.attempted,
                value.confirmed, value.baselineMv, value.resetReason,
                value.voltagePolicy ? 10u : 5u, value.voltagePolicy ? 4300u : 4500u);
}

void printResult(const Record& value) {
  printSummary(value);
  for (uint8_t i = 0; i < value.attempted / PixelsPerStep; ++i) {
    const auto& stage = value.stages[i];
    uint16_t count = (i + 1) * PixelsPerStep;
    // A higher-start sweep skips the earlier slots. Report only observed
    // stages and the pending final attempt, including an interrupted write.
    if (!stage.samples && count != value.attempted) continue;
    Serial.printf("ROW_STEP %u pixels=%u rows=%u partial=%u estimate=%u mA "
                  "samples=%u min=%u mV mean=%u mV max=%u mV last=%u mV %s\n",
                  i + 1, count, count / Width, count % Width, estimatedMa(count),
                  stage.samples, stage.minMv, stage.meanMv(), stage.maxMv, stage.lastMv,
                  count <= value.confirmed ? "passed settling" : "unconfirmed");
  }
}

void printHistory() {
  uint32_t first = nextRunId > HistoryCapacity ? nextRunId - HistoryCapacity : 1;
  Serial.println("HISTORY BEGIN");
  for (uint32_t id = first; id < nextRunId; ++id) {
    Record archived{};
    if (readRun(id % HistoryCapacity, archived) && archived.runId == id) {
      printResult(archived);
    }
  }
  Serial.println("HISTORY END");
}

void stopLoad(State state, const char* reason) {
  sendFrame(0);
  active = false;
  stepPassed = false;
  pixels = 0;
  recoveryRequired = false;
  record.state = state;
  if (record.runId && !saveRecord()) Serial.println("WARNING: diagnostic record write failed");
  Serial.printf("OFF: %s\n", reason);
  printSummary(record);
}

void beginStep() {
  if (usbSession || HWCDC::isPlugged()) {
    Serial.println("BLOCKED: load test requires the configured external-only supply.");
    return;
  }
  if (!storageReady || !validRail(railMv)) {
    Serial.printf("BLOCKED: storage or rail check failed (%u mV)\n", railMv);
    return;
  }
  if (active && !stepPassed) {
    Serial.println("Wait for the current step to settle.");
    return;
  }
  if (pixels == MaximumPixels) {
    Serial.println("Programmed safe test endpoint reached. Hold touch to clear.");
    return;
  }

  uint16_t next = pixels ? pixels + PixelsPerStep : StartPixels;
  if (!active) {
    record = Record{};
    record.runId = nextRunId++;
    record.benchLimited = BenchCurrentLimited;
    record.baselineMv = railMv;
  }
  // This save includes the completed prior stage and the next attempt.
  // If the supply limits or resets, the attempted count is retained.
  record.state = State::Attempted;
  record.attempted = next;
  record.stages[next / PixelsPerStep - 1] = StageReading{};
  record.resetReason = 0;
  if (!saveRecord()) {
    Serial.println("BLOCKED: failed to verify attempted-step record");
    return;
  }
  sendFrame(next);
  pixels = next;
  active = true;
  stepPassed = false;
  lowSamples = 0;
  stepStarted = millis();
  Serial.printf("STEP pixels=%u full_rows=%u partial=%u worst_case_estimate=%u mA\n",
                pixels, pixels / Width, pixels % Width, estimatedMa(pixels));
}

void onTap() {
  if (recoveryRequired) {
    stopLoad(State::Cleared, "recovery cleared by touch");
    return;
  }
  beginStep();
}

void pollTouch(uint32_t now) {
  bool value = digitalRead(TouchPin);
  if (value != touchRaw) {
    touchRaw = value;
    touchChanged = now;
  }
  if (now - touchChanged < 60) return;
  if (!touchArmed) {
    if (!value && now >= 3000) {
      touchArmed = true;
      touchStable = false;
    }
    return;
  }
  if (value != touchStable) {
    touchStable = value;
    if (value) {
      pressedAt = now;
      longHandled = false;
    } else if (!longHandled) {
      onTap();
    }
  }
  if (touchStable && !longHandled && now - pressedAt >= 1500) {
    longHandled = true;
    stopLoad(State::Cleared, "long touch");
  }
}

void checkLoad(uint32_t now) {
  if (!active) return;
  if (usbSession) {
    stopLoad(State::Stopped, "USB host detected");
    return;
  }
  auto& stage = record.stages[pixels / PixelsPerStep - 1];
  stage.add(railMv);
  if (railMv > 5500 || railMv < 4000) {
    stopLoad(State::Fault, "severe rail fault");
    return;
  }
  bool sag = excessiveSag(railMv);
  if (sag) {
    if (++lowSamples >= 3) {
      stopLoad(State::Fault, "rail sag");
      return;
    }
  } else {
    lowSamples = 0;
  }
  if (!stepPassed && now - stepStarted >= PassTimeMs && !sag) {
    if (excessiveSag(stage.minMv)) {
      stopLoad(State::Fault, "transient rail sag during settling");
      return;
    }
    record.state = State::Passed;
    record.confirmed = pixels;
    if (!saveRecord()) {
      stopLoad(State::Fault, "could not verify completed-step record");
      return;
    }
    stepPassed = true;
    Serial.printf("PASSED pixels=%u min=%u mean=%u max=%u mV\n",
                  pixels, stage.minMv, stage.meanMv(), stage.maxMv);
  }
  if (now - stepStarted >= HoldTimeMs) stopLoad(State::Stopped, "60-second step timeout");
}
}

void setup() {
  using namespace LoadTest;
  // Data is held low. There is no matrix.begin(), matrix.show(), boot
  // pattern or startup refresh, preserving any frame still held by the LEDs.
  pinMode(MatrixPin, OUTPUT);
  digitalWrite(MatrixPin, LOW);
  Serial.begin(115200);
  pinMode(TouchPin, INPUT_PULLDOWN);
  analogReadResolution(12);
  analogSetPinAttenuation(VoltagePin, ADC_11db);

  storageReady = preferences.begin("rowload", false);
  // Each test gets its own slot. The original result and sweep-j6 keys
  // are untouched; the ring keeps the eight newest version-3 runs.
  if (storageReady) {
    for (uint8_t slot = 0; slot < HistoryCapacity; ++slot) {
      Record previous{};
      if (readRun(slot, previous) && previous.runId > record.runId) record = previous;
    }
    if (record.runId) {
      nextRunId = record.runId + 1;
      recordPresent = true;
      recoveryRequired = record.state == State::Attempted || record.state == State::Passed ||
                         record.state == State::Interrupted;
    }
  }
  if (recoveryRequired && record.state != State::Interrupted) {
    record.state = State::Interrupted;
    record.resetReason = uint8_t(esp_reset_reason());
    if (!saveRecord()) Serial.println("WARNING: interrupted-step record not updated");
  }
  touchRaw = digitalRead(TouchPin);
  touchChanged = millis();
  Serial.printf("ROW LOAD TEST: mode=%s, max_pixels=%u, supply limit=%u mA, no boot frame.\n",
                BenchCurrentLimited ? "J6 current-limited bench" : "normal charger calibrated cap",
                MaximumPixels, ExternalCurrentLimitMa);
  printResult(record);
}

void loop() {
  using namespace LoadTest;
  uint32_t now = millis();
  usbSession = usbSession || HWCDC::isPlugged();
  if (now - lastSample >= 50) {
    lastSample = now;
    railMv = readRailMv();
    checkLoad(now);
  }
  pollTouch(now);
  if (Serial.available()) {
    char command = Serial.read();
    if (command == '?') printResult(record);
    if (command == 'h') printHistory();
  }
  if (now - lastReport >= 2000) {
    lastReport = now;
    Serial.printf("STATUS USB=%d ready=%d recovery=%d active=%d frames_sent=%lu rail=%u mV pixels=%u max_pixels=%u\n",
                  usbSession, touchArmed, recoveryRequired, active,
                  (unsigned long)frameWrites, railMv, pixels, MaximumPixels);
    if (recordPresent) printSummary(record);
  }
  delay(10);
}
