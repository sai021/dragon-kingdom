"""Construct local land patterns from the cited manufacturer dimension drawings.
No thermal vias; via arrays and stencil review remain part of PCB release.
"""
from pathlib import Path
P=Path(__file__).resolve().parents[1]/'source-footprints'
P.mkdir(exist_ok=True)
def pad(n,x,y,w,h,layers='"F.Cu" "F.Paste" "F.Mask"'):
    return f'(pad "{n}" smd rect (at {x} {y})(size {w} {h})(layers {layers}))'
def write(name,body,description,attr='smd'):
    text=f'(footprint "{name}" (version 20241229)(generator "dragon_v2")(layer "F.Cu")(descr "{description}")(attr {attr}) '+body+')'
    (P/(name+'.kicad_mod')).write_text(text,encoding='utf-8')
def rectangle(x,y,layer):
    return f'(fp_rect (start {-x} {-y})(end {x} {y})(stroke(width 0.05)(type default))(fill none)(layer "{layer}"))'
write('ST_ESDA25P35_QFN2_1.6x1mm',
      pad(1,.625,0,.55,.8)+pad(2,-.625,0,.55,.8)+rectangle(.8,.5,'F.Fab')+rectangle(1.15,1.9,'F.CrtYd')+
      '(fp_circle (center 0.5 -0.3)(end 0.58 -0.3)(stroke(width 0.05)(type default))(fill none)(layer "F.Fab"))'+
      '(fp_text user "K"(at 0.55 -1.2)(layer "F.SilkS")(effects(font(size 0.8 0.8)(thickness 0.12))))',
      'ST DocID029556 Rev2 Fig10 preferred land pattern; Fig12 top-view pin1 right; pin1 cathode per Fig1 bottom view')
body=rectangle(2,2,'F.Fab')+rectangle(2.5,2.5,'F.CrtYd')
for i in range(6):
    body+=pad(1+i,-1.9125,-1.25+.5*i,.575,.24)
    body+=pad(7+i,-1.25+.5*i,1.9125,.24,.575)
    body+=pad(13+i,1.9125,1.25-.5*i,.575,.24)
    body+=pad(19+i,1.25-.5*i,-1.9125,.24,.575)
body+=pad(25,0,-.625,2.7,1.45,'"F.Cu" "F.Mask"')
body+=pad(26,0,.925,2.7,.85,'"F.Cu" "F.Mask"')
for x in [-.675,.675]:
    for y in [-.9875,-.2625]:body+=pad('',x,y,1.188,.694,'"F.Paste"')
    body+=pad('',x,.925,1.3,.76,'"F.Paste"')
body+='(fp_circle (center -1.65 -1.65)(end -1.55 -1.65)(stroke(width 0.05)(type default))(fill none)(layer "F.Fab"))'
body+='(fp_circle (center -2.25 -2.25)(end -2.13 -2.25)(stroke(width 0.12)(type default))(fill none)(layer "F.SilkS"))'
write('TI_RGE0024M_DualEP_4x4mm',body,
      'TI RGE0024M drawing4223975B03-2018: 24x0.575x0.24 pads span3.825 pitch0.5; pad25 INPUT2.7x1.45 atY-0.625; pad26 GND2.7x0.85 atY0.925; paste from example stencil')
write('Littelfuse_456_20to30A',
      pad(1,-4.675,0,3.25,3.43)+pad(2,4.675,0,3.25,3.43)+
      rectangle(5.04,1.525,'F.Fab')+rectangle(6.55,1.965,'F.CrtYd'),
      'Littelfuse456 20/25/30A recommended pads 3.25x3.43, inner gap6.10 overall12.60. Manufacturer thermal copper recommendation or validated alternative required.')
write('SHOUHAN_CYA1265_EngineeringLand',
      pad(1,-5.65,0,3.4,4.8)+pad(2,5.65,0,3.4,4.8)+
      rectangle(6.9,6.4,'F.Fab')+rectangle(7.6,6.8,'F.CrtYd'),
      'Engineering land from SHOUHAN CYA1265 terminal drawing: body13.8x12.8, terminal2.5x3.8. Pads add nominal0.45toe/heel and0.5side allowance. Validate stencil and terminal tolerances before release.')
body=rectangle(1.4,1.475,'F.Fab')+rectangle(2.7,1.725,'F.CrtYd')
for i in range(4):
    body+=pad(i+1,-1.9,-.975+.65*i,1.1,.4)
    body+=pad(8-i,1.9,-.975+.65*i,1.1,.4)
body+='(fp_circle (center -2.1 -1.55)(end -1.98 -1.55)(stroke(width 0.12)(type default))(fill none)(layer "F.SilkS"))'
write('TI_DCT0008A_8Pin',body,
      'TI DCT0008A land example Oct2025: pad1.1x0.4, centresX+/-1.9, Y+/-0.975,+/-0.325. 0.65pitch;0.25padgap. Pinmap same DCT SN74LVC1G74.')
write('Milliohm_HoJLR2512_1mR',
      pad(1,-3.1,0,2.1,4.0)+pad(2,3.1,0,2.1,4.0)+rectangle(3.2,1.6,'F.Fab')+rectangle(4.4,2.25,'F.CrtYd'),
      'Milliohm Ho-A8 2025-09-05:1mohm small electrodes;2.1x4.0 pads,4.1 innergap. Kelvin sense at inner pad edges.')
write('Vishay_WSLP2512_5mR',
      pad(1,-2.645,0,2.11,3.68)+pad(2,2.645,0,2.11,3.68)+rectangle(3.175,1.6,'F.Fab')+rectangle(3.95,2.09,'F.CrtYd'),
      'Vishay30122 rev09-Sep-2024 5-6.9mohm row:2.11x3.68 pads,3.18innergap,5.29centres. ComponentTCR110ppm includingterminals.')
write('TDK_SPM6530T',
      pad(1,-2.775,0,1.85,3.4)+pad(2,2.775,0,1.85,3.4)+rectangle(3.55,3.25,'F.Fab')+rectangle(3.95,3.6,'F.CrtYd'),
      'TDK SPM6530 commercial power catalog20260423p3:1.85x3.4 pads,3.70innergap,5.55centres;7.1x6.5x3.0maxbody.')
write('Panasonic_Hybrid_SizeF_8x10.2',
      pad(1,-3.55,0,4.0,2.0)+pad(2,3.55,0,4.0,2.0)+rectangle(4.25,4.25,'F.Fab')+rectangle(5.85,4.55,'F.CrtYd')+
      '(fp_line(start -3.5 -4.4)(end 3.5 -4.4)(stroke(width 0.12)(type default))(layer "F.SilkS"))'+
      '(fp_line(start -3.5 4.4)(end 3.5 4.4)(stroke(width 0.12)(type default))(layer "F.SilkS"))'+
      '(fp_text user "+"(at -4 -2)(layer "F.SilkS")(effects(font(size 1 1)(thickness 0.15))))',
      'Panasonic sizeF standardland DMD0000COL4 Jan2026:4.0x2.0pads innergap3.1. Pin1positiveleft;negativecanstripe right. Base8.3+/-0.2;maxheight10.5.')
write('Nichicon_PCR_D8_L12',
      pad(1,-3.25,0,3.5,2.0)+pad(2,3.25,0,3.5,2.0)+rectangle(4.25,4.25,'F.Fab')+rectangle(5.3,4.6,'F.CrtYd')+
      '(fp_line(start -3.5 -4.4)(end 3.5 -4.4)(stroke(width 0.12)(type default))(layer "F.SilkS"))'+
      '(fp_line(start -3.5 4.4)(end 3.5 4.4)(stroke(width 0.12)(type default))(layer "F.SilkS"))'+
      '(fp_text user "+"(at -3.5 -2)(layer "F.SilkS")(effects(font(size 1 1)(thickness 0.15))))',
      'Nichicon conductivepolymer aluminum solid standardD8 land:X2.0,Y3.5,a3.0mm. Pads3.5x2.0 centres+/-3.25;pin1positiveleft. PCR1V221MCL1GS8x12mm,base8.3+/-0.2,height12.2max.')
body=''
for n in range(3):
    body+=f'(pad "{n+1}" thru_hole {"rect" if n==0 else "circle"} (at 0 {2.54*n})(size 1.7 1.7)(drill 1.02)(layers "*.Cu" "*.Mask"))'
body+='(fp_rect(start -10.2 -1.47)(end -1.7 6.55)(stroke(width 0.1)(type default))(fill none)(layer "F.Fab"))'
body+='(fp_rect(start -10.3 -1.57)(end -1.6 6.65)(stroke(width 0.12)(type default))(fill none)(layer "F.SilkS"))'
body+='(fp_rect(start -10.7 -1.97)(end 1.35 7.05)(stroke(width 0.05)(type default))(fill none)(layer "F.CrtYd"))'
write('HCTL_PM254_1x03_RightAngle',body,
      'HCTL PM254-1-N-W-8.5-XX L10.2:1.02finishedholes2.54pitch;body8.02wide8.5deep;3.2tails. Squarepad1;samplematingcheckrequired.',attr='through_hole')
body=''
for n in range(2):
    body+=f'(pad "{n+1}" thru_hole circle(at {3.4*n} 0)(size 1.5 1.5)(drill 0.8)(layers "*.Cu" "*.Mask"))'
body+='(fp_rect(start -0.85 -1.2)(end 4.25 1.2)(stroke(width 0.1)(type default))(fill none)(layer "F.Fab"))'
body+='(fp_rect(start -1.05 -1.3)(end 4.45 1.3)(stroke(width 0.12)(type default))(fill none)(layer "F.SilkS"))'
body+='(fp_rect(start -1.3 -1.6)(end 4.7 1.6)(stroke(width 0.05)(type default))(fill none)(layer "F.CrtYd"))'
write('JCHL_GL5528_P3.4mm',body,
      'JCHL C10081 drawing:3.4leadpitch,0.5leads,5.1x4.3face2.4maxthickness. Factoryform/shield/calibrate;notSenba3mmpitch.',attr='through_hole')
body=rectangle(2.3,3.6,'F.CrtYd')
for n,(x,y) in enumerate([(-1.27,-2.54),(1.27,-2.54),(-1.27,0),(1.27,0),(-1.27,2.54),(1.27,2.54)],1):
    body+=pad(n,x,y,1.5,1.5,'"F.Cu" "F.Mask"')
write('Factory_UART_Pogo_2x03',body,
      'Factory fixture only six1.5mm exposed pads on2.54mmgrid;no fitted header,no paste. Pin1/2toprow,3/4middle,5/6bottom. Fixtureorientationmustbefollowed.')
# Preserve KiCad's controlled RGY peripheral pin positions; resize only EP and
# paste to the TI 1.7x2.7 thermal land. Paste is a 70% engineering stencil proposal.
root=Path(__file__).resolve().parents[4]
native=root/'.tools/KiCad/10.0/share/kicad/footprints/Package_DFN_QFN.pretty/Texas_RGY_R-PVQFN-N20_EP2.05x3.05mm.kicad_mod'
data=native.read_text(encoding='utf-8')
data=data.replace('Texas_RGY_R-PVQFN-N20_EP2.05x3.05mm','TI_RGY0020_LM514x_EP1.7x2.7')
for old,new in [('(size 2.05 3.05)','(size 1.7 2.7)'),('(size 0.92 1.33)','(size 0.7 1.15)'),('-0.56 -0.77','-0.425 -0.675'),('-0.56 0.77','-0.425 0.675'),('0.56 -0.77','0.425 -0.675'),('0.56 0.77','0.425 0.675')]:
    assert old in data,old
    data=data.replace(old,new)
(P/'TI_RGY0020_LM514x_EP1.7x2.7.kicad_mod').write_text(data,encoding='utf-8')
print('Generated 14 local footprints; review stencil, thermal copper and physical mating before release.')
