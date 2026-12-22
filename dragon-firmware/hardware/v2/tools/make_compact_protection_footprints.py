"""A0-12 manufacturer-dimensioned protection lands, no vias or shared CAD edits.

Sources visually checked in ignored reference renders:
YWP0012A TI4228640/A04-2022; RPW0010A4225183/A08-2019;
RSV0016A4220314/C02-2020; DRV0006A4222173/C11-2025.
All pad numbers use TOP view. No microvia/via-in-pad is required by pin escape.
Stencil/assembly acceptance remains required, especially PowerWCSP75um paste.
"""
from pathlib import Path
P=Path(__file__).resolve().parents[1]/'source-footprints'
P.mkdir(exist_ok=True)
def pad(n,x,y,w,h,layers='"F.Cu" "F.Mask" "F.Paste"',r=.05):
    return f'(pad "{n}" smd roundrect(at {x} {y})(size {w} {h})(layers {layers})(roundrect_rratio {min(r/min(w,h),.5)}))'
def rect(x,y,layer):
    return f'(fp_rect(start {-x} {-y})(end {x} {y})(stroke(width .05)(type default))(fill none)(layer "{layer}"))'
def write(name,body,desc):
    (P/(name+'.kicad_mod')).write_text(f'(footprint "{name}"(version 20241229)(generator "dragon_v2")(layer "F.Cu")(descr "{desc}")(attr smd){body})',encoding='utf-8')
def marker(x,y):
    return f'(fp_circle(center {x} {y})(end {x+.07} {y})(stroke(width .10)(type default))(fill none)(layer "F.SilkS"))'

# Power contacts5/12 are IN,6/11 OUT. Eight outer signals route outward.
body=rect(1.221,.864,'F.Fab')+rect(1.45,1.10,'F.CrtYd')+marker(-1.3,-.9)
ys=[-.675,-.225,.225,.675]
for i,y in enumerate(ys):
    h=.25 if i in [0,3] else .2
    body+=pad(i+1,-1.06,y,.2,h,r=.0275)
    body+=pad(10-i,1.06,y,.2,h,r=.0275)
for n,x,y in [(12,-.476,-.45),(5,-.476,.45),(11,.476,-.45),(6,.476,.45)]:
    body+=pad(n,x,y,.5,.5,r=.0275)
write('TI_YWP0012A_TPS25948',body,'TI YWP0012A example: outer0.2x0.20/0.25 atX+/-1.06,Y+/-0.225/0.675; inner0.5square atX+/-0.476,Y+/-0.45. 5+12IN,6+11OUT; noEP. 75umstencil reference. Min copper gap0.225mm.')

# HotRodRPW: no ground EP. Power leads5/6 are long vertical strips.
body=rect(1,1,'F.Fab')+rect(1.45,1.45,'F.CrtYd')+marker(-1.25,-1.25)
for n,x in [(5,-.25),(6,.25)]:body+=pad(n,x,0,.3,2.4,'"F.Cu" "F.Mask"')
for n,x,y in [(1,-.9,-.7),(4,-.9,.7),(7,.9,.7),(10,.9,-.7)]:
    body+=pad(n,x,y,.6,.3,'"F.Cu" "F.Mask"')
    body+=pad(n,x+(.175 if x<0 else -.175),y+(-.175 if y<0 else .175),.25,.65,'"F.Cu" "F.Mask"')
for n,x,y in [(2,-.9,-.225),(3,-.9,.225),(8,.9,.225),(9,.9,-.225)]:body+=pad(n,x,y,.6,.25)
# Manufacturer100um stencil; separate paste primitives preserve reduced L tips.
for n,x in [(5,-.25),(6,.25)]:body+=pad('',x,0,.25,1.8,'"F.Paste"')
for n,x,y in [(1,-.9,-.7),(4,-.9,.7),(7,.9,.7),(10,.9,-.7)]:
    body+=pad('',x,y,.6,.275,'"F.Paste"')
    body+=pad('',x+(.1875 if x<0 else -.1875),y+(-.1625 if y<0 else .1625),.225,.63,'"F.Paste"')
write('TI_RPW0010A_TPS25947',body,'TI RPW0010A example: strips5IN/6OUT0.3x2.4 atX+/-0.25; outer2/3/8/9 pads0.6x0.25 atX+/-0.9,Y+/-0.225; L-corner pads. No groundEP. 0.20 minimum native copper gap;100umstencil example.')

body=rect(.9,1.3,'F.Fab')+rect(1.35,1.75,'F.CrtYd')+marker(-1.2,-1.2)
for i in range(4):
    y=-.6+.4*i
    body+=pad(i+1,-.75 if i==0 else -.8,y,.7 if i==0 else .6,.2)
    body+=pad(12-i,.8,y,.6,.2)
    x=-.6+.4*i
    body+=pad(5+i,x,1.2,.2,.6)
    body+=pad(16-i,x,-1.2,.2,.6)
write('TI_RSV0016A_TMUX1511',body,'TI RSV0016A example:15lands0.6x0.2, pin1land0.7x0.2; rowcentresX+/-0.8,Y+/-1.2,pitch0.4; noEP. Pin1top-left lateral.0.20native copper gap.')

body=rect(1,1,'F.Fab')+rect(1.5,1.25,'F.CrtYd')+marker(-1.25,-1)
for i in range(3):
    body+=pad(1+i,-.975,-.65+.65*i,.45,.3)
    body+=pad(6-i,.975,-.65+.65*i,.45,.3)
body+=pad(7,0,0,1,1.6,'"F.Cu" "F.Mask"')
for y in [-.4,.4]:body+=pad('',0,y,.85,.65,'"F.Paste"')
write('TI_DRV0006A_TVS1800',body,'TI DRV0006A example dimensions:6lands0.45x0.30 atX+/-0.975,Y-0.65/0/+0.65; EP7GND1x1.6. IN4-6 GND1-3+7 perTVS1800pin table. EP kept isolated from IN; generic package drawing necks not electrical instructions. SegmentedEPpaste assembly-review item.')
print('Generated four compact-protection footprints; quote/stencil/physical validation pending.')
