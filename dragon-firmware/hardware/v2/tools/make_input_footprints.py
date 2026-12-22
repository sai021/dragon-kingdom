"""Generate only the two A0-11 input-protection manufacturer lands.

Sources (Texas Instruments; dimension data transcribed, not a TI CAD download):
  TPS2663 SLVSE94G, PWP0020T drawing 4224598/A, 10/2018.
  https://www.ti.com/lit/ds/symlink/tps2663.pdf
  CSD18540Q5B SLPS488B, 7.2 PCB / 7.3 stencil, page 9.
  https://www.ti.com/lit/ds/symlink/csd18540q5b.pdf

All dimensions are millimetres, board top view. This file does not generate
vias, alter a PCB, or select an assembly process. See INPUT-FOOTPRINTS-A0-11.md.
"""
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "source-footprints"


def f(v):
    return f"{v:.6f}".rstrip("0").rstrip(".") or "0"


def pad(number, x, y, w, h, layers, function=None):
    extra = f' (pinfunction "{function}")' if function else ""
    return (f'(pad "{number}" smd rect (at {f(x)} {f(y)}) '
            f'(size {f(w)} {f(h)}) (layers {layers}){extra})')


def rect(x1, y1, x2, y2, layer, fill="none", width=.05):
    return (f'(fp_rect (start {f(x1)} {f(y1)}) (end {f(x2)} {f(y2)}) '
            f'(stroke (width {f(width)}) (type default)) '
            f'(fill {fill}) (layer "{layer}"))')


def marker(x, y):
    return (f'(fp_circle (center {f(x)} {f(y)}) (end {f(x+.12)} {f(y)}) '
            '(stroke (width 0.12) (type default)) (fill none) (layer "F.SilkS"))')


def write(name, description, body):
    text = (f'(footprint "{name}" (version 20241229) '
            '(generator "dragon_v2_input") (layer "F.Cu") '
            f'(descr "{description}") (attr smd)\n'
            '(fp_text reference "REF**" (at 0 -4.4) (layer "F.SilkS") '
            '(effects (font (size 1 1) (thickness 0.15))))\n'
            f'(fp_text value "{name}" (at 0 4.4) (layer "F.Fab") '
            '(effects (font (size 0.8 0.8) (thickness 0.12))))\n'
            + "\n".join(body) + "\n)\n")
    (OUT / (name + ".kicad_mod")).write_text(text, encoding="utf-8")


def pwp0020t():
    """20 signal pads, GND21 copper, independent SMD mask and paste."""
    body = [rect(-2.2, -3.25, 2.2, 3.25, "F.Fab"),
            rect(-3.9, -3.55, 3.9, 3.55, "F.CrtYd"),
            marker(-4.05, -2.925)]
    functions = {1:"IN", 2:"IN", 3:"IN", 4:"B_GATE", 5:"DRV",
                 6:"IN_SYS", 7:"UVLO", 8:"OVP", 9:"GND", 10:"dVdT",
                 11:"ILIM", 12:"MODE", 13:"SHDN", 14:"IMON", 15:"FLT",
                 16:"PGTH", 17:"PGOOD", 18:"OUT", 19:"OUT", 20:"OUT"}
    for i in range(10):
        y = -2.925 + .65*i
        body.append(pad(i+1, -2.9, y, 1.5, .45,
                        '"F.Cu" "F.Paste" "F.Mask"', functions[i+1]))
        body.append(pad(20-i, 2.9, y, 1.5, .45,
                        '"F.Cu" "F.Paste" "F.Mask"', functions[20-i]))
    # The dashed 3.4 x 6.5 rectangle is copper under mask, NOT a paste aperture.
    body.append(pad(21, 0, 0, 3.4, 6.5, '"F.Cu"', "GND"))
    body.append(rect(-1.48, -1.48, 1.48, 1.48, "F.Mask", "solid", 0))
    body.append(pad("", 0, 0, 2.96, 2.96, '"F.Paste"'))
    for y in [-3.5, 3.5]:
        body.append(f'(fp_line (start -2.2 {y}) (end 2.2 {y}) '
                    '(stroke (width 0.12) (type default)) (layer "F.SilkS"))')
    assert round(.65-.45, 9) == .20
    write("TI_PWP0020T_TPS26631", "TI TPS2663 SLVSE94G; PWP0020T "
          "4224598/A 10-2018 board/stencil example. Pin21 GND copper3.4x6.5; "
          "SMD mask2.96x2.96; paste2.96x2.96 for125um stencil. No vias.", body)


def q5b():
    """Rotate TI page9 pattern 180 degrees to page1 top-view orientation.

    Page9 copper datum: drain outer left=-3.456; drain inner right=+0.984.
    Body coordinate center is the printed CL. The small terminal at upper
    right of page9 is gate4; after rotation gate4 is bottom left.
    """
    cu = '"F.Cu" "F.Mask"'
    body = [rect(-3, -2.5, 3, 2.5, "F.Fab"),
            rect(-3.8, -2.8, 3.8, 2.8, "F.CrtYd"), marker(-3.7, -1.905)]
    # Connected drain: main metal (pad9) and the four numbered external tabs.
    # Union extent x[-.984,3.456], y[-2.260,2.260]; notches .590 x .560.
    body.append(pad(9, .941, 0, 3.850, 4.520, cu, "D"))
    copper_rects = [(-.984, -2.260, 2.866, 2.260)]
    for i in range(4):
        y = -1.905 + 1.270*i
        body.append(pad(i+1, -2.770, y, 1.372, .710, cu,
                        "G" if i == 3 else "S"))
        body.append(pad(8-i, 3.161, y, .590, .710, cu, "D"))
        copper_rects.extend([(-3.456, y-.355, -2.084, y+.355),
                             (2.866, y-.355, 3.456, y+.355)])
    # TI stencil printed CL passes through the center of the right central
    # column before rotation. Columns: widths1.294, gap.350 => centers0,-1.644.
    # Left tabs: .766 wide, .286 gap to central => center-2.960 before rotation.
    # Source/gate: central edge.647 + gap1.525 + halfwidth.536 => center2.708.
    # Full width .766+.286+1.294+.350+1.294+1.525+1.072 = 6.587 (drawing6.586
    # rounded dimensions). Use its chained dimension locations, not scaling.
    paste_rects = []
    for i in range(4):
        y = -1.905 + 1.270*i
        paste_rects.extend([(2.960, y, .766, .508),
                            (-2.708, y, 1.072, .562)])
    # Inner edge gap .300, each height .746; outer rows separated by .300 too.
    for x in [0, 1.644]:
        for y in [-1.569, -.523, .523, 1.569]:
            paste_rects.append((x, y, 1.294, .746))
    # Check every stencil rectangle against the union of copper rectangles.
    # Partition at all copper edges, so checking each cell center is exact for
    # this rectangular geometry and catches paste spanning uncovered notches.
    for x, y, w, h in paste_rects:
        xs = sorted({x-w/2, x+w/2} | {z for r in copper_rects for z in [r[0], r[2]]
                     if x-w/2 < z < x+w/2})
        ys = sorted({y-h/2, y+h/2} | {z for r in copper_rects for z in [r[1], r[3]]
                     if y-h/2 < z < y+h/2})
        for xa, xb in zip(xs, xs[1:]):
            for ya, yb in zip(ys, ys[1:]):
                cx, cy = (xa+xb)/2, (ya+yb)/2
                assert any(a <= cx <= c and b <= cy <= d
                           for a,b,c,d in copper_rects), (x,y,w,h,cx,cy)
        body.append(pad("", x, y, w, h, '"F.Paste"'))
    for y in [-2.7, 2.7]:
        body.append(f'(fp_line (start -3 {y}) (end 3 {y}) '
                    '(stroke (width 0.12) (type default)) (layer "F.SilkS"))')
    write("TI_CSD18540Q5B_ManufacturerLand", "TI SLPS488B page9 sections7.2/7.3 "
          "rotated180deg to page1 top view. S1/2/3,G4,D5/6/7/8,D9thermal. "
          "Manufacturer copper and16 paste apertures; stencil dimension chain "
          "rounding1um. No vias; assembly approval required.", body)


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    pwp0020t()
    q5b()
    print("Generated only TI_PWP0020T_TPS26631 and TI_CSD18540Q5B_ManufacturerLand")
