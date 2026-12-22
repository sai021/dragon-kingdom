"""Generate only the proposed TDK VLS5045EX-H fillet land (A0-12).

Independent transcription of TDK's manufacturer dimension data, millimetres:
https://product.tdk.com/en/system/files?file=dam/doc/product/inductor/inductor/smd/catalog/inductor_automotive_power_vls5045ex-h_en.pdf
VLS5045EX-H catalogue, page 3, recommended land: A=2 (fillet required),
inner gap=2.1, width=4. Body 5.3+/-0.3 by 5.0+/-0.3, height<=4.5.
TDK's document/notices remain TDK's; this is not a downloaded TDK CAD model.

This tool does not select the part electrically, change shared CAD or sourcing,
or generate a land for the different commercial non-H VLS5045EX series.
See COMPACT-INTERFACE-REVIEW-A0-12.md for the fault-current qualification hold.
"""
from pathlib import Path

NAME = "TDK_VLS5045EX_H_Fillet"
OUT = Path(__file__).resolve().parents[1] / "source-footprints"


def generate():
    # Board top view. Nonpolar two-terminal component; pad1 left, pad2 right.
    # Copper x limits +/-3.05; maximum body y limits +/-2.65.
    # Courtyard grants 0.25 clearance to the larger of maximum body and copper.
    lines = [
        f'(footprint "{NAME}" (version 20241229) (generator "dragon_v2_compact_logic")',
        '(layer "F.Cu") (attr smd)',
        '(descr "TDK VLS5045EX-H manufacturer p3 fillet land A=2; 2x4 pads, gap2.1; body5.3x5.0 max5.6x5.3 H4.5. Electrical adoption pending.")',
        '(fp_text reference "REF**" (at 0 -3.5) (layer "F.SilkS") (effects (font (size 0.8 0.8) (thickness 0.12))))',
        f'(fp_text value "{NAME}" (at 0 3.5) (layer "F.Fab") (effects (font (size 0.8 0.8) (thickness 0.12))))',
        '(fp_rect (start -2.65 -2.5) (end 2.65 2.5) (stroke (width 0.1) (type default)) (fill none) (layer "F.Fab"))',
        '(fp_rect (start -3.3 -2.9) (end 3.3 2.9) (stroke (width 0.05) (type default)) (fill none) (layer "F.CrtYd"))',
    ]
    for y in (-2.8, 2.8):
        lines.append(f'(fp_line (start -2.65 {y}) (end 2.65 {y}) (stroke (width 0.12) (type default)) (layer "F.SilkS"))')
    for number, x in ((1, -2.05), (2, 2.05)):
        lines.append(f'(pad "{number}" smd rect (at {x} 0) (size 2 4) (layers "F.Cu" "F.Paste" "F.Mask"))')
    lines.append(')')
    OUT.mkdir(exist_ok=True)
    target = OUT / (NAME + '.kicad_mod')
    target.write_text('\n'.join(lines) + '\n', encoding='utf-8')
    print(target)


if __name__ == '__main__':
    generate()
