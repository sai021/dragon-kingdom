"""A0-12 manufacturer lands. No board/rules edits; no generic QFN substitution.

TPS5683x: TI RPA0010A 4224047/A, copper p32 and stencil p33 in RevB
datasheet. XAL7070: Coilcraft Doc856-1 Rev02/25/26. Coordinates in mm.
Use --output for an isolated inspection library; default source-footprints.
"""
from pathlib import Path
import argparse
import math


def rect(x, y, w, h, layer, width=.05):
    return (f'(fp_rect(start {x-w/2:g} {y-h/2:g})(end {x+w/2:g} {y+h/2:g})'
            f'(stroke(width {width})(type default))(fill none)(layer "{layer}"))')


def pad(n, x, y, w, h, layers='"F.Cu" "F.Paste" "F.Mask"', radius=.05):
    return (f'(pad "{n}" smd roundrect(at {x:g} {y:g})(size {w:g} {h:g})'
            f'(layers {layers})(roundrect_rratio {radius/min(w,h):.9f}))')


def rounded_polygon(x, y, w, h, r=.05):
    # 0.05mm radius in the TI example; 6 chords per quadrant.
    pts = []
    for cx, cy, start in [(x+w/2-r,y+h/2-r,0), (x-w/2+r,y+h/2-r,90),
                          (x-w/2+r,y-h/2+r,180), (x+w/2-r,y-h/2+r,270)]:
        for k in range(7):
            a = math.radians(start+k*90/6)
            pts.append((cx+r*math.cos(a), cy+r*math.sin(a)))
    return '(gr_poly(pts '+''.join(f'(xy {a:.6f} {b:.6f})' for a,b in pts)+')(width 0)(fill yes))'


def generate(output):
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    def write(name, body, desc, height):
        text = (f'(footprint "{name}"(version 20241229)(generator "dragon_v2_a0_12")'
                f'(layer "F.Cu")(descr "{desc}")(attr smd)'
                f'(property "Reference" "REF**"(at 0 {-height/2-1:g})(layer "F.SilkS")'
                '(effects(font(size 1 1)(thickness .15))))'
                f'(property "Value" "{name}"(at 0 {height/2+1:g})(layer "F.Fab")'
                '(effects(font(size .8 .8)(thickness .12))))'+body+')\n')
        (output/(name+'.kicad_mod')).write_text(text, encoding='utf-8')

    body = rect(0,0,3,3,'F.Fab')+rect(0,0,3.95,3.95,'F.CrtYd')
    for n, y in enumerate([-.75,-.25,.25,.75],1):
        body += pad(n,-1.4,y,.6,.25)
    body += pad(5,-.93,1.4,.25,.6)
    # SW6 and PGND9 have segmented paste per TI p33; copper remains continuous.
    body += pad(6,.37,.85,.25,1.7,'"F.Cu" "F.Mask"')
    body += pad(7,.87,1.4,.25,.6)
    # VIN8 is ONE custom pad: vertical trunk plus three rounded fingers.
    primitives = rounded_polygon(0,0,.4,2.1)
    for y in [-.75,-.25,.25]:
        primitives += rounded_polygon(1.42-.95,y+.65,.56,.25)
    body += ('(pad "8" smd custom(at .95 -.65)(size .4 .4)'
             '(layers "F.Cu" "F.Paste" "F.Mask")'
             '(options(clearance outline)(anchor rect))'
             '(primitives '+primitives+'))')
    body += pad(9,-.21,-.65,.4,2.1,'"F.Cu" "F.Mask"')
    body += pad(10,-.93,-1.4,.25,.6)
    for y in [.375,1.325]:
        body += pad('',.37,y,.25,.75,'"F.Paste"')
    for y in [-1.225,-.075]:
        body += pad('',-.21,y,.4,.95,'"F.Paste"')
    body += ('(fp_circle(center -1.95 -.75)(end -1.84 -.75)'
             '(stroke(width .12)(type default))(fill none)(layer "F.SilkS"))')
    body += '(solder_mask_margin .07)'
    write('TI_RPA0010A_TPS5683x', body,
          'TI TPS5683x RevB RPA0010A4224047A p32 copper p33 splitpaste;6SW7BOOT8VIN9PGND;3x3max1mm',3.95)

    body = pad(1,-2.41,0,1.93,6.50,radius=.12)+pad(2,2.41,0,1.93,6.50,radius=.12)
    body += rect(0,0,7.7,8.0,'F.Fab')+rect(0,0,8.2,8.5,'F.CrtYd')
    body += '(fp_text user "SW"(at -4.5 0)(layer "F.Fab")(effects(font(size .7 .7)(thickness .1))))'
    write('Coilcraft_XAL7070_Exact',body,
          'Coilcraft Doc856-1Rev02-25-26 maxbody7.7x8.0x7.0;land1.93x6.50centres4.82;pin1SW startlead permanufacturer',8.5)
    body = pad(1,-2.65,0,2.50,7.20,radius=.12)+pad(2,2.65,0,2.50,7.20,radius=.12)
    body += rect(0,0,7.85,8.05,'F.Fab')+rect(0,0,8.35,8.55,'F.CrtYd')
    write('Coilank_APS0770',body,
          'Coilank APS-F APS0770 recommended land: gap2.8 total7.8 width7.2; pads2.50x7.20 centres5.30; maxbody7.85x8.05 height7; nonpolar',8.55)
    return ['TI_RPA0010A_TPS5683x','Coilcraft_XAL7070_Exact','Coilank_APS0770']


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--output', type=Path,
                    default=Path(__file__).resolve().parents[1]/'source-footprints')
    a = ap.parse_args()
    print('\n'.join(generate(a.output)))
