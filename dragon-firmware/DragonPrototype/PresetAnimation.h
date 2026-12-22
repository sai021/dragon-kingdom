#pragma once
#include <math.h>
#include "DragonPresets.h"
#include "PowerPolicy.h"

namespace Dragon {
inline uint32_t hashPixel(uint32_t value) {
 value^=value>>16;value*=0x7feb352du;value^=value>>15;value*=0x846ca68bu;return value^(value>>16);
}
inline Dragon::RGB mixRgb(Dragon::RGB a,Dragon::RGB b,uint8_t amount) {
 return {uint8_t((uint16_t(a.r)*(255-amount)+uint16_t(b.r)*amount)/255),
         uint8_t((uint16_t(a.g)*(255-amount)+uint16_t(b.g)*amount)/255),
         uint8_t((uint16_t(a.b)*(255-amount)+uint16_t(b.b)*amount)/255)};
}
// Add sparkle light rather than blending away a bright base channel.
inline Dragon::RGB sparkleRgb(Dragon::RGB base,Dragon::RGB accent,uint8_t amount) {
 RGB light=scaled(accent,amount,255);
 return {clampByte(uint16_t(base.r)+light.r),clampByte(uint16_t(base.g)+light.g),clampByte(uint16_t(base.b)+light.b)};
}
inline Dragon::RGB hueRgb(uint16_t hue) {
 uint8_t region=(hue/256)%6,position=hue&255;
 switch(region){
  case 0:return {255,position,0};case 1:return {uint8_t(255-position),255,0};
  case 2:return {0,255,position};case 3:return {0,uint8_t(255-position),255};
  case 4:return {position,0,255};default:return {255,0,uint8_t(255-position)};
 }
}
inline bool wingZone(Dragon::Zone z){return z==LW||z==RW;}
inline bool fullWingZone(Dragon::Zone z){return wingZone(z)||z==LE||z==RE;}

// Per-dragon animation layers apply only to their selected regions.
inline Dragon::RGB presetColor(const DragonPreset& p,Dragon::RGB c,Dragon::Zone z,int x,int y,uint32_t now) {
 if(!(p.animatedZones&(1u<<z)))return c;
 const float phase=float(now%p.periodMs)/p.periodMs;
 if((p.effects&PRESET_CYCLE)&&(p.effectZones[0]&(1u<<z)))
  c=mixRgb(c,hueRgb(uint16_t(phase*1536+(x+y)*60)),180);
 if((p.effects&PRESET_SHIMMER)&&(p.effectZones[2]&(1u<<z))){
  float wave=.5f+.5f*sinf(phase*6.2831853f+x*.65f+y*.4f);
  c=mixRgb(c,p.accent,uint8_t(wave*p.shimmerAmount*255/100));
 }
 if((p.effects&PRESET_GLITTER)&&(p.effectZones[3]&(1u<<z))){
  // Smooth rise/fall at both ends of each sparkle; different pixel phases
  // avoid synchronised wing flashes when the random selection changes.
  uint32_t span=p.periodMs/2;
  uint32_t clock=now+hashPixel(y*8+x)%span;
  uint32_t key=hashPixel((clock/span)*131+y*8+x);
  float envelope=sinf(float(clock%span)/span*3.14159265f);
  if(key%100<p.glitterPercent)c=sparkleRgb(c,p.accent,uint8_t(envelope*envelope*255));
 }
 if((p.effects&PRESET_BREATHE)&&(p.effectZones[1]&(1u<<z))){
  uint16_t level=uint16_t(p.breatheMin+(100-p.breatheMin)*(.5f+.5f*sinf(phase*6.2831853f)));
  c=visibleScale(c,level,100);
 }
 return c;
}
}
