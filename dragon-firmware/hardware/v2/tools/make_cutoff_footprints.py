"""Owned fast-cutoff lands; manufacturer drawings, no thermal vias.

Q3A: TI SLPS515A pp8-9, visually checked top icon p1: S1-3 G4 D5-9.
MSE: ADI LTC7001 RevG p16, drawing05-08-1664RevI. 0.30 pad width is
inside manufacturer's0.305+/-0.038 land range and preserves0.20 gap.
Assembly must approve paste and thermal vias before release.
"""
from pathlib import Path
P=Path(__file__).resolve().parents[1]/'source-footprints'
P.mkdir(exist_ok=True)

def pad(n,x,y,w,h,layers='"F.Cu" "F.Mask"',rounding=0):
    shape='roundrect' if rounding else 'rect'
    rr=f'(roundrect_rratio {rounding})' if rounding else ''
    return f'(pad "{n}" smd {shape}(at {x} {y})(size {w} {h})(layers {layers}){rr})'

def rect(x,y,layer):
    return f'(fp_rect(start {-x} {-y})(end {x} {y})(stroke(width 0.05)(type default))(fill none)(layer "{layer}"))'

def write(name,body,description):
    (P/(name+'.kicad_mod')).write_text(f'(footprint "{name}"(version 20241229)(generator "dragon_v2")(layer "F.Cu")(descr "{description}")(attr smd){body})',encoding='utf-8')

body=rect(1.65,1.65,'F.Fab')+rect(2.1,1.9,'F.CrtYd')
for i in range(4):
    y=-.975+.65*i
    body+=pad(1+i,-1.55,y,.6,.3,rounding=1/6)
    # Tabs are continuous with EP9; pin5 is lower right, pin8 upper right.
    body+=pad(8-i,1.5325,y,.635,.3,rounding=.05/.3)
    body+=pad('',-1.55,y,.6,.3,'"F.Paste"',1/6)
    body+=pad('',1.55,y,.6,.3,'"F.Paste"',1/6)
body+=pad(9,.3275,0,1.775,2.45,rounding=.05/1.775)
# Join the rounded tabs to EP without a manufactured sliver at each neck.
for i in range(4):body+=pad(9,1.215,-.975+.65*i,.12,.3)
for x in [-.208,.697]:
    for y in [-.6625,.6625]:body+=pad('',x,y,.705,1.125,'"F.Paste"',.05/.705)
body+='(fp_circle(center -1.55 -1.5)(end -1.45 -1.5)(stroke(width .12)(type default))(fill none)(layer "F.SilkS"))'
write('TI_Q3A_CSD17577Q3A',body,'TI SLPS515A Q3A exact example land: S1-3 G4 D5-8+EP9. Left pads0.6x0.3 atX-1.55; drain core1.775x2.45 atX0.3275 plus0.635 tabs; segmented paste. No vias; assembly review required.')

body=rect(1.5,1.5,'F.Fab')+rect(2.85,1.75,'F.CrtYd')
for i in range(5):
    y=-1+.5*i
    body+=pad(i+1,-2.125,y,.95,.3,'"F.Cu" "F.Paste" "F.Mask"',.05/.3)
    body+=pad(10-i,2.125,y,.95,.3,'"F.Cu" "F.Paste" "F.Mask"',.05/.3)
body+=pad(11,0,0,1.68,1.88)
for x in [-.42,.42]:
    for y in [-.47,.47]:body+=pad('',x,y,.7,.8,'"F.Paste"')
body+='(fp_circle(center -1.8 -1.5)(end -1.7 -1.5)(stroke(width .12)(type default))(fill none)(layer "F.SilkS"))'
write('ADI_LTC7001_MSE10',body,'ADI LTC7001RevG drawing05-08-1664RevI: lead pitch0.5, EP11GND1.68x1.88. Land0.95x0.30, rowX+/-2.125=>outer5.20 inner3.30 within drawing; 0.20gap. Paste segmentation engineering choice.')
print('Generated cutoff Q3A and LTC7001 MSE lands; physical assembly validation pending.')
