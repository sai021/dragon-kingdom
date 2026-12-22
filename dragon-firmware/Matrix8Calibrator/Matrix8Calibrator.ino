#include <Arduino.h>
#include <Adafruit_NeoPixel.h>
#include <Preferences.h>
#include <stddef.h>
#include <string.h>

#if !defined(CONFIG_IDF_TARGET_ESP32C3) || !ARDUINO_USB_MODE || !ARDUINO_USB_CDC_ON_BOOT
#error "Select ESP32-C3 with hardware USB CDC."
#endif

namespace Calibration {
constexpr uint8_t MatrixPin=3, TouchPin=2, VoltagePin=1;
constexpr uint8_t PixelCount=64;
constexpr uint32_t HoldMs=90000, SettleMs=2000;
constexpr uint16_t MinimumMv=4500, MaximumMv=5500;

struct Pattern { const char* name; uint8_t pixels,r,g,b; };
// Pure channels establish the current coefficients. White stages validate
// additivity and PWM scaling at several loads, in ascending white output.
constexpr Pattern patterns[]={
 {"dark",0,0,0,0},
 {"red 128",64,128,0,0}, {"red 255",64,255,0,0},
 {"green 128",64,0,128,0}, {"green 255",64,0,255,0},
 {"blue 128",64,0,0,128}, {"blue 255",64,0,0,255},
 {"white 16 pixels",16,255,255,255}, {"white 32 pixels",32,255,255,255},
 {"white 128",64,128,128,128}, {"white 160",64,160,160,160},
 {"white 48 pixels",48,255,255,255}, {"white 204",64,204,204,204},
 {"white 224",64,224,224,224}, {"white 255",64,255,255,255}
};
constexpr uint8_t StageCount=sizeof(patterns)/sizeof(patterns[0]);
enum class State : uint8_t { Empty, Active, Stopped, Fault, Interrupted };
struct Reading {
 uint32_t sum=0;
 uint16_t count=0, minimum=0, maximum=0;
 uint8_t settled=0;
 void add(uint16_t mv){
  if(!count)minimum=maximum=mv;
  else {minimum=min(minimum,mv);maximum=max(maximum,mv);}
  sum+=mv;++count;
 }
 uint16_t average() const {return count?(sum+count/2)/count:0;}
};
struct Record {
 uint32_t magic=0x38434131, run=0;
 State state=State::Empty;
 uint8_t attempted=0;
 uint16_t baseline=0;
 Reading readings[StageCount]{};
 uint32_t checksum=0;
};

Adafruit_NeoPixel matrix(PixelCount,MatrixPin,NEO_GRB+NEO_KHZ800);
Preferences store;
Record record{};
bool ready=false, active=false, recovery=false, usbSession=false, matrixStarted=false;
bool armed=false, touchRaw=false, touchStable=false, held=false;
uint32_t changed=0, pressed=0, stageStart=0, lastSample=0, lastReport=0, frames=0;
uint16_t rail=0;
uint8_t lowSamples=0;

uint32_t checksum(const Record& value){
 uint32_t hash=2166136261u;
 const auto* bytes=reinterpret_cast<const uint8_t*>(&value);
 for(size_t i=0;i<offsetof(Record,checksum);++i)hash=(hash^bytes[i])*16777619u;
 return hash;
}
bool valid(const Record& value){
 return value.magic==0x38434131&&value.run&&value.attempted<=StageCount&&
        uint8_t(value.state)<=uint8_t(State::Interrupted)&&value.checksum==checksum(value);
}
bool save(){
 Record check{};
 record.checksum=checksum(record);
 return ready&&store.putBytes("result",&record,sizeof(record))==sizeof(record)&&
        store.getBytes("result",&check,sizeof(check))==sizeof(check)&&valid(check)&&
        !memcmp(&record,&check,sizeof(record));
}
uint16_t readRail(){
 uint32_t sum=0;
 for(uint8_t i=0;i<8;++i)sum+=analogReadMilliVolts(VoltagePin);
 // The divider is 100k/20k. Report the raw carrier rail estimate, as in
 // RowLoadTester, so the new evidence is comparable with the matched sweeps.
 return (sum*6+4)/8;
}
bool validRail(uint16_t mv){return mv>=MinimumMv&&mv<=MaximumMv;}
bool sagging(uint16_t mv){return mv<MinimumMv||uint32_t(mv)*100<uint32_t(record.baseline)*90;}

void show(const Pattern& pattern){
 if(!matrixStarted){matrix.begin();matrixStarted=true;}
 matrix.clear();
 for(uint8_t i=0;i<pattern.pixels;++i)matrix.setPixelColor(i,pattern.r,pattern.g,pattern.b);
 matrix.show();++frames;
}
void report(){
 Serial.printf("CAL8 run=%lu state=%u attempted=%u baseline=%u mV\n",
  (unsigned long)record.run,unsigned(record.state),record.attempted,record.baseline);
 for(uint8_t i=0;i<record.attempted;++i){
  const auto& p=patterns[i];const auto& r=record.readings[i];
  Serial.printf("CAL_STAGE %u %s pixels=%u rgb=%u/%u/%u samples=%u min=%u mean=%u max=%u mV settled=%u\n",
   i+1,p.name,p.pixels,p.r,p.g,p.b,r.count,r.minimum,r.average(),r.maximum,r.settled);
 }
}
void stop(State state,const char* reason){
 // In a computer-USB boot this never starts a matrix output. If a host is
 // detected while a diagnostic load is already active, clear that load.
 if(active||matrixStarted||(!usbSession&&recovery))show(patterns[0]);
 active=false;recovery=false;
 if(record.run){record.state=state;if(!save())Serial.println("ERROR: result not saved");}
 Serial.printf("OFF: %s\n",reason);report();
}

void advance(){
 if(usbSession||HWCDC::isPlugged()){Serial.println("BLOCKED: external-only test");return;}
 if(!ready||!validRail(rail)){Serial.printf("BLOCKED: storage/rail (%u mV)\n",rail);return;}
 if(recovery){stop(State::Stopped,"interrupted run cleared; tap again to begin");return;}
 if(active&&!record.readings[record.attempted-1].settled){Serial.println("Wait for settling");return;}
 if(active&&record.attempted==StageCount){stop(State::Stopped,"all stages complete");return;}
 if(!active){
  uint32_t run=record.run+1;record=Record{};record.run=run;record.baseline=rail;
 }
 record.state=State::Active;
 ++record.attempted;record.readings[record.attempted-1]=Reading{};
 // Persist the exact attempted pattern before writing the frame.
 if(!save()){stop(State::Fault,"attempt record write failed");return;}
 const auto& p=patterns[record.attempted-1];
 show(p);active=true;lowSamples=0;stageStart=millis();
 Serial.printf("STEP %u/%u: %s pixels=%u rgb=%u/%u/%u\n",
  record.attempted,StageCount,p.name,p.pixels,p.r,p.g,p.b);
}
void sample(uint32_t now){
 rail=readRail();
 if(!active)return;
 if(usbSession){stop(State::Stopped,"computer USB detected");return;}
 auto& reading=record.readings[record.attempted-1];reading.add(rail);
 if(rail>MaximumMv||rail<4000){stop(State::Fault,"severe voltage fault");return;}
 if(sagging(rail)){
  if(++lowSamples>=3){stop(State::Fault,"supply sag");return;}
 }else lowSamples=0;
 if(!reading.settled&&now-stageStart>=SettleMs){
  if(sagging(reading.minimum)){stop(State::Fault,"settling voltage sag");return;}
  reading.settled=1;
  if(record.attempted==1)record.baseline=reading.average();
  if(!save()){stop(State::Fault,"settled record write failed");return;}
  report();
 }
 if(now-stageStart>=HoldMs)stop(State::Stopped,"90-second stage timeout");
}
void pollTouch(uint32_t now){
 bool raw=digitalRead(TouchPin)!=0;
 if(raw!=touchRaw){touchRaw=raw;changed=now;}
 if(now-changed<60)return;
 if(!armed){if(!raw&&now>=3000){armed=true;touchStable=false;}return;}
 if(raw!=touchStable){
  touchStable=raw;
  if(raw){pressed=now;held=false;}
  else if(!held)advance();
 }
 if(touchStable&&!held&&now-pressed>=1500){
  held=true;if(!usbSession&&(active||recovery))stop(State::Stopped,"long touch");
 }
}
}

void setup(){
 using namespace Calibration;
 // No frame is transmitted at boot, including after an interrupted test.
 pinMode(MatrixPin,OUTPUT);digitalWrite(MatrixPin,LOW);
 pinMode(TouchPin,INPUT_PULLDOWN);
 Serial.begin(115200);
 analogReadResolution(12);analogSetPinAttenuation(VoltagePin,ADC_11db);
 ready=store.begin("matrix8-cal",false);
 Record saved{};
 if(ready&&store.getBytesLength("result")==sizeof(saved)&&
    store.getBytes("result",&saved,sizeof(saved))==sizeof(saved)&&valid(saved)){
  record=saved;recovery=record.state==State::Active||record.state==State::Interrupted;
  if(recovery){record.state=State::Interrupted;if(!save())Serial.println("ERROR: interruption not saved");}
 }
 touchRaw=digitalRead(TouchPin);changed=millis();
 Serial.println("MATRIX8 CALIBRATOR: 64 LEDs, external-only, no startup frame");
 report();
}
void loop(){
 using namespace Calibration;
 uint32_t now=millis();usbSession=usbSession||HWCDC::isPlugged();
 if(now-lastSample>=50){lastSample=now;sample(now);}
 pollTouch(now);
 if(Serial.available()&&Serial.read()=='?')report();
 if(now-lastReport>=2000){
  lastReport=now;Serial.printf("STATUS USB=%u ready=%u armed=%u recovery=%u active=%u frames_sent=%lu rail=%u mV stage=%u/%u\n",
   usbSession,ready,armed,recovery,active,(unsigned long)frames,rail,record.attempted,StageCount);
 }
 delay(10);
}
