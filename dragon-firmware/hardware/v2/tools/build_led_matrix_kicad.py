"""Build native KiCad 10.0 3D PCB representation and raytraced renders of the
16DX16D-256LED-115X115MM (16x16 WS2812B 5050 RGB LED Matrix) panel.

Generates:
1. Multi-color STEP component models using build123d:
   - output/local/models/led-matrix-16x16/kicad/models/WS2812B_5050.step
   - output/local/models/led-matrix-16x16/kicad/models/JST_3P_SMD_Horiz.step
2. KiCad 10.0 footprint library and PCB file using pcbnew:
   - output/local/models/led-matrix-16x16/kicad/Matrix16x16.pretty/*.kicad_mod
   - output/local/models/led-matrix-16x16/kicad/LED_Matrix_16x16_115x115mm.kicad_pcb
3. Full-board 3D exports via kicad-cli:
   - output/local/models/led-matrix-16x16/kicad/LED_Matrix_16x16_KiCad.glb
   - output/local/models/led-matrix-16x16/kicad/LED_Matrix_16x16_KiCad.step
4. High-resolution (1600x1600) photorealistic raytraced renders via kicad-cli:
   - output/local/models/led-matrix-16x16/renders/front_orthographic.png
   - output/local/models/led-matrix-16x16/renders/back_orthographic.png
   - output/local/models/led-matrix-16x16/renders/front_isometric.png
   - output/local/models/led-matrix-16x16/renders/back_isometric.png
   - output/local/models/led-matrix-16x16/renders/corner_detail_closeup.png
   - output/local/models/led-matrix-16x16/renders/comparison_photo_vs_3d.png
"""

from __future__ import annotations

import argparse
import json
import math
import os
import subprocess
import sys
import uuid
from pathlib import Path

# Resolve repository paths
SCRIPT_PATH = Path(__file__).resolve()
REPO_ROOT = SCRIPT_PATH.parents[4]
CAD_PYTHON_SITE = REPO_ROOT / ".tools" / "cad-python"
CAD_PYTHON_EXE = Path(r"C:\Users\sai02\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe")
KICAD_ROOT = REPO_ROOT / ".tools" / "KiCad" / "10.0"
KICAD_PYTHON_EXE = KICAD_ROOT / "bin" / "python.exe"
KICAD_CLI_EXE = KICAD_ROOT / "bin" / "kicad-cli.exe"

OUT_BASE = REPO_ROOT / "output" / "local" / "models" / "led-matrix-16x16"
KICAD_DIR = OUT_BASE / "kicad"
MODELS_DIR = KICAD_DIR / "models"
FP_LIB_DIR = KICAD_DIR / "Matrix16x16.pretty"
RENDERS_DIR = OUT_BASE / "renders"

SPEC_JSON = Path(r"C:\Users\sai02\.gemini\antigravity\brain\feed7c36-5e18-4d41-8bf3-71a15d36fcb4\scratch\matrix_dimensions.json")
REF_PHOTO_SIDE_BY_SIDE = Path(r"C:\Users\sai02\.gemini\antigravity\brain\feed7c36-5e18-4d41-8bf3-71a15d36fcb4\.user_uploaded\media_1793184097467_a4565198.jpg")


def det_uuid(name: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"dragon-led-matrix-16x16/{name}"))


# ---------------------------------------------------------------------------
# Phase 1: Generate multi-color STEP models with build123d
# ---------------------------------------------------------------------------
def build_step_models() -> None:
    if str(CAD_PYTHON_SITE) not in sys.path:
        sys.path.insert(0, str(CAD_PYTHON_SITE))
    import build123d as bd

    MODELS_DIR.mkdir(parents=True, exist_ok=True)

    # 1. WS2812B_5050.step
    # Exact 5.0 x 5.0 x 1.6 mm white PLCC-4 package with Ø4.0 mm circular optical
    # cavity, internal 4-quadrant silver reflector & central RGB/IC die, 4 gull-wing
    # metal leads ((±2.55, ±1.65) mm), and top/bottom leadframe tie-bar tabs.
    ws_parts: list[bd.Part] = []

    # Main white polyamide body (5.0 x 5.0 x 1.56 mm, sitting at z=0.04..1.60 mm)
    # Cavity floor at z=1.04 mm is white plastic so the pinwheel gaps between the 4 silver
    # leadframe quadrants show crisp white PPA plastic just like the real WS2812B package!
    body = bd.Pos(0, 0, 0.82) * bd.Box(5.0, 5.0, 1.56)
    cavity_cut = bd.Pos(0, 0, 1.04) * bd.Cone(
        bottom_radius=1.78, top_radius=2.02, height=0.60, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN)
    )
    body = body - cavity_cut
    body.label = "Package_Body_White"
    body.color = bd.Color(0.97, 0.97, 0.98)
    ws_parts.append(body)

    # Internal 4-quadrant silver leadframe reflector plates inside the circular cavity (z=1.04..1.10 mm)
    refl_disc = bd.Pos(0, 0, 1.07) * bd.Cylinder(radius=1.70, height=0.06)
    # Cut pinwheel slots to reveal the white plastic mold separation between the 4 silver quadrants
    slot_a = bd.Pos(0, 0, 1.07) * bd.Rot(0, 0, 12) * bd.Box(3.8, 0.30, 0.24)
    slot_b = bd.Pos(0, 0, 1.07) * bd.Rot(0, 0, 102) * bd.Box(3.8, 0.30, 0.24)
    center_clear = bd.Pos(0, 0, 1.07) * bd.Cylinder(radius=0.56, height=0.24)
    reflector = refl_disc - slot_a - slot_b - center_clear
    reflector.label = "Reflector_Silver"
    reflector.color = bd.Color(0.70, 0.73, 0.77)
    ws_parts.append(reflector)

    # Central WS2812B silicon controller IC + RGB LED die
    ic_die = bd.Pos(-0.06, 0.04, 1.14) * bd.Box(0.72, 0.72, 0.14)
    ic_die.label = "Silicon_Controller_Die"
    ic_die.color = bd.Color(0.18, 0.19, 0.23)
    ws_parts.append(ic_die)

    # Tiny RGB emitter / gold bondpad detail at the center of the cavity
    rgb_emit = bd.Pos(0.05, -0.04, 1.22) * bd.Box(0.32, 0.32, 0.06)
    rgb_emit.label = "RGB_Emitter_Spot"
    rgb_emit.color = bd.Color(0.88, 0.40, 0.32)
    ws_parts.append(rgb_emit)

    # 4 Gull-wing metal leads at (±2.55, ±1.65) mm, width 0.90 mm in Y
    lead_shapes = []
    for sx_sign in (-1.0, 1.0):
        for sy_sign in (-1.0, 1.0):
            y_c = sy_sign * 1.65
            # Foot on PCB pad (z = 0.00..0.18 mm, x from 2.25 to 2.68 mm)
            foot = bd.Pos(sx_sign * 2.465, y_c, 0.09) * bd.Box(0.43, 0.90, 0.18)
            # Vertical/sloped gull-wing riser (z = 0.12..0.68 mm, x from 2.38 to 2.58 mm)
            riser = bd.Pos(sx_sign * 2.48, y_c, 0.40) * bd.Box(0.20, 0.90, 0.56)
            # Upper shoulder entering plastic package at z = 0.52..0.70 mm
            shoulder = bd.Pos(sx_sign * 2.42, y_c, 0.61) * bd.Box(0.32, 0.90, 0.18)
            lead_shapes.append(foot + riser + shoulder)

    # Top and bottom metallic leadframe tie-bar tabs at (0, ±2.54) mm (~1.75 x 0.36 mm)
    for sy_sign in (-1.0, 1.0):
        tab = bd.Pos(0.0, sy_sign * 2.54, 0.38) * bd.Box(1.75, 0.36, 0.24)
        lead_shapes.append(tab)

    leads_part = lead_shapes[0]
    for s in lead_shapes[1:]:
        leads_part = leads_part + s
    leads_part.label = "Leads_Silver"
    leads_part.color = bd.Color(0.80, 0.82, 0.86)
    ws_parts.append(leads_part)

    ws_compound = bd.Compound(children=ws_parts)
    ws_step_path = MODELS_DIR / "WS2812B_5050.step"
    bd.export_step(ws_compound, str(ws_step_path))
    print(f"Generated {ws_step_path} ({ws_step_path.stat().st_size:,} bytes)")

    # 2. JST_3P_SMD_Horiz.step
    # In KiCad 3D coordinates for our footprint on F.Cu (before Flip(pos, True) to B.Cu):
    # - Footprint 2D origin (0, 0) corresponds to overall footprint center (25.95, 16.14).
    # - In 2D unflipped F.Cu coordinates:
    #   - Signal pads (1..3) are at y_2d = -3.69 mm, x_2d = [-2.50, 0.0, +2.50] mm
    #   - Wing pads (MP) are at y_2d = +3.30 mm, x_2d = [-5.48, +5.48] mm
    #   - Plastic housing center is at y_2d = +1.78 mm (spanning y_2d in [-1.91, +5.47] mm),
    #     with mating opening at y_2d = +5.47 mm.
    # - Since KiCad 3D uses y_3d = -y_2d:
    #   - Signal pads are at y_3d = +3.69 mm
    #   - Wing pads are at y_3d = -3.30 mm
    #   - Plastic housing center is at y_3d = -1.78 mm (spanning y_3d in [-5.47, +1.91] mm),
    #     with mating opening facing -Y_3d (at y_3d = -5.47 mm)!
    jst_parts: list[bd.Part] = []

    # Main shrouded ivory plastic housing: 8.66 x 7.38 x 3.50 mm centered at (0, -1.78, 1.80)
    housing = bd.Pos(0.0, -1.78, 1.80) * bd.Box(8.66, 7.38, 3.50)

    # Side step wings on housing body near mounting tabs
    wing_l = bd.Pos(-4.50, -2.85, 1.25) * bd.Box(0.65, 3.60, 2.40)
    wing_r = bd.Pos(4.50, -2.85, 1.25) * bd.Box(0.65, 3.60, 2.40)
    housing = housing + wing_l + wing_r

    # Recessed mating cavity opening from y_3d = -5.47 mm inward to y_3d = -0.10 mm
    cavity = bd.Pos(0.0, -2.85, 1.85) * bd.Box(7.20, 5.40, 2.35)
    # Two characteristic top U-slot guide cutouts on the top shroud wall (visible in rear photo)
    u_slot_l = bd.Pos(-2.15, -2.65, 3.30) * bd.Box(1.55, 5.60, 0.90)
    u_slot_r = bd.Pos(2.15, -2.65, 3.30) * bd.Box(1.55, 5.60, 0.90)
    # Front central notch on top wall
    center_notch = bd.Pos(0.0, -4.95, 3.30) * bd.Box(1.80, 1.20, 0.80)
    housing = housing - cavity - u_slot_l - u_slot_r - center_notch
    housing.label = "JST_Housing_Ivory"
    housing.color = bd.Color(0.92, 0.87, 0.76)
    jst_parts.append(housing)

    # Dark inner cavity floor contrast block so the U-slots and pin channels pop visually
    inner_shade = bd.Pos(0.0, -2.55, 0.75) * bd.Box(7.00, 4.90, 0.18)
    inner_shade.label = "JST_Inner_Floor"
    inner_shade.color = bd.Color(0.58, 0.54, 0.46)
    jst_parts.append(inner_shade)

    # 3 metal signal pins at x = [-2.50, 0.0, +2.50] mm
    # Sized so the surrounding ENIG gold solder pads remain clearly visible around each pin
    metal_items = []
    for px in (-2.50, 0.0, 2.50):
        # Mating post inside shroud (y_3d = -4.30..+1.91 mm, z = 1.55 mm)
        post = bd.Pos(px, -1.20, 1.55) * bd.Box(0.56, 6.20, 0.56)
        # Rear vertical bend down from housing back wall (y_3d = +2.10 mm, z = 0.15..1.83 mm)
        bend = bd.Pos(px, 2.10, 0.99) * bd.Box(0.56, 0.56, 1.68)
        # Horizontal SMD solder tail on signal pad (y_3d = +2.10..+4.45 mm, z = 0.16 mm)
        tail = bd.Pos(px, 3.28, 0.16) * bd.Box(0.56, 2.35, 0.32)
        metal_items.append(post + bend + tail)

    # 2 side mechanical SMD mounting tabs at x = ±5.15 mm, y_3d = -3.30 mm
    # Leaving generous exposed gold ENIG margin on the outer/top/bottom of the 2.70 x 4.33 mm wing pads
    for sx_sign in (-1.0, 1.0):
        tab_base = bd.Pos(sx_sign * 5.05, -3.30, 0.16) * bd.Box(1.15, 2.30, 0.32)
        tab_wall = bd.Pos(sx_sign * 4.55, -3.30, 0.85) * bd.Box(0.40, 2.10, 1.40)
        metal_items.append(tab_base + tab_wall)

    pins_part = metal_items[0]
    for m in metal_items[1:]:
        pins_part = pins_part + m
    pins_part.label = "JST_Pins_Tabs_Metal"
    pins_part.color = bd.Color(0.84, 0.86, 0.90)
    jst_parts.append(pins_part)

    jst_compound = bd.Compound(children=jst_parts)
    jst_step_path = MODELS_DIR / "JST_3P_SMD_Horiz.step"
    bd.export_step(jst_compound, str(jst_step_path))
    print(f"Generated {jst_step_path} ({jst_step_path.stat().st_size:,} bytes)")


# ---------------------------------------------------------------------------
# Phase 2: Generate footprints & KiCad 10.0 PCB
# ---------------------------------------------------------------------------
def write_footprint_library() -> None:
    FP_LIB_DIR.mkdir(parents=True, exist_ok=True)

    # 1. WS2812B_5050.kicad_mod
    # Note: Keep F.SilkS free of per-LED bounding boxes because the real 16x16 panel has
    # pure matte-black 1.8 mm soldermask channels between LEDs without per-LED silkscreen.
    ws_mod = f"""(footprint "WS2812B_5050"
	(version 20260206)
	(generator "build_led_matrix_kicad")
	(generator_version "10.0")
	(layer "F.Cu")
	(descr "WS2812B 5050 PLCC-4 RGB LED 5.0x5.0x1.6mm")
	(tags "LED RGB WS2812B 5050 PLCC-4")
	(property "Reference" "REF**"
		(at 0 -3.2 0)
		(layer "F.Fab")
		(hide yes)
		(uuid "{det_uuid('ws_ref')}")
		(effects (font (size 0.8 0.8) (thickness 0.12)))
	)
	(property "Value" "WS2812B_5050"
		(at 0 3.2 0)
		(layer "F.Fab")
		(hide yes)
		(uuid "{det_uuid('ws_val')}")
		(effects (font (size 0.8 0.8) (thickness 0.12)))
	)
	(attr smd)
	(fp_line (start -2.5 -2.5) (end 2.5 -2.5) (stroke (width 0.1) (type solid)) (layer "F.Fab") (uuid "{det_uuid('ws_fab1')}"))
	(fp_line (start 2.5 -2.5) (end 2.5 2.5) (stroke (width 0.1) (type solid)) (layer "F.Fab") (uuid "{det_uuid('ws_fab2')}"))
	(fp_line (start 2.5 2.5) (end -2.5 2.5) (stroke (width 0.1) (type solid)) (layer "F.Fab") (uuid "{det_uuid('ws_fab3')}"))
	(fp_line (start -2.5 2.5) (end -2.5 -2.5) (stroke (width 0.1) (type solid)) (layer "F.Fab") (uuid "{det_uuid('ws_fab4')}"))
	(fp_circle (center 0 0) (end 0 -2.0) (stroke (width 0.1) (type solid)) (fill no) (layer "F.Fab") (uuid "{det_uuid('ws_fabc')}"))
	(pad "1" smd roundrect (at -2.45 -1.65) (size 1.40 0.95) (layers "F.Cu" "F.Mask") (roundrect_rratio 0.12) (uuid "{det_uuid('ws_p1')}"))
	(pad "2" smd roundrect (at -2.45 1.65) (size 1.40 0.95) (layers "F.Cu" "F.Mask") (roundrect_rratio 0.12) (uuid "{det_uuid('ws_p2')}"))
	(pad "3" smd roundrect (at 2.45 1.65) (size 1.40 0.95) (layers "F.Cu" "F.Mask") (roundrect_rratio 0.12) (uuid "{det_uuid('ws_p3')}"))
	(pad "4" smd roundrect (at 2.45 -1.65) (size 1.40 0.95) (layers "F.Cu" "F.Mask") (roundrect_rratio 0.12) (uuid "{det_uuid('ws_p4')}"))
	(embedded_fonts no)
	(model "${{KIPRJMOD}}/models/WS2812B_5050.step"
		(offset (xyz 0 0 0))
		(scale (xyz 1 1 1))
		(rotate (xyz 0 0 0))
	)
)
"""
    (FP_LIB_DIR / "WS2812B_5050.kicad_mod").write_text(ws_mod, encoding="utf-8")

    # 2. JST_3P_SMD_Horiz.kicad_mod
    # Authored on F.Cu so that when flipped to B.Cu via fp.Flip(pos, True) at (25.95, 16.14):
    # - Signal pads 1..3 (-2.50, 0, +2.50, y=-3.69) move to y = 16.14 + 3.69 = 19.83 mm
    # - Wing pads MP (±5.48, y=+3.30) move to y = 16.14 - 3.30 = 12.84 mm
    # - Silkscreen outline around connector matches the rear photo bracket silkscreen.
    jst_mod = f"""(footprint "JST_3P_SMD_Horiz"
	(version 20260206)
	(generator "build_led_matrix_kicad")
	(generator_version "10.0")
	(layer "F.Cu")
	(descr "3-pin 2.50mm pitch horizontal SMD shrouded wafer header")
	(tags "JST 3P SMD Horizontal Matrix")
	(property "Reference" "REF**"
		(at 0 -6.5 0)
		(layer "F.Fab")
		(hide yes)
		(uuid "{det_uuid('jst_ref')}")
		(effects (font (size 1 1) (thickness 0.15)))
	)
	(property "Value" "JST_3P_SMD_Horiz"
		(at 0 6.5 0)
		(layer "F.Fab")
		(hide yes)
		(uuid "{det_uuid('jst_val')}")
		(effects (font (size 1 1) (thickness 0.15)))
	)
	(attr smd)
	(fp_line (start -4.50 5.58) (end -3.20 5.58) (stroke (width 0.22) (type solid)) (layer "F.SilkS") (uuid "{det_uuid('jst_s1')}"))
	(fp_line (start 4.50 5.58) (end 3.20 5.58) (stroke (width 0.22) (type solid)) (layer "F.SilkS") (uuid "{det_uuid('jst_s2')}"))
	(fp_line (start -6.95 0.85) (end -4.50 0.85) (stroke (width 0.22) (type solid)) (layer "F.SilkS") (uuid "{det_uuid('jst_s3')}"))
	(fp_line (start -4.50 0.85) (end -4.50 -2.05) (stroke (width 0.22) (type solid)) (layer "F.SilkS") (uuid "{det_uuid('jst_s4')}"))
	(fp_line (start -4.50 -2.05) (end -3.65 -2.05) (stroke (width 0.22) (type solid)) (layer "F.SilkS") (uuid "{det_uuid('jst_s5')}"))
	(fp_line (start 6.95 0.85) (end 4.50 0.85) (stroke (width 0.22) (type solid)) (layer "F.SilkS") (uuid "{det_uuid('jst_s6')}"))
	(fp_line (start 4.50 0.85) (end 4.50 -2.05) (stroke (width 0.22) (type solid)) (layer "F.SilkS") (uuid "{det_uuid('jst_s7')}"))
	(fp_line (start 4.50 -2.05) (end 3.65 -2.05) (stroke (width 0.22) (type solid)) (layer "F.SilkS") (uuid "{det_uuid('jst_s8')}"))
	(pad "1" smd roundrect (at -2.50 -3.69) (size 1.80 3.56) (layers "F.Cu" "F.Mask") (roundrect_rratio 0.10) (uuid "{det_uuid('jst_p1')}"))
	(pad "2" smd roundrect (at 0.00 -3.69) (size 1.80 3.56) (layers "F.Cu" "F.Mask") (roundrect_rratio 0.10) (uuid "{det_uuid('jst_p2')}"))
	(pad "3" smd roundrect (at 2.50 -3.69) (size 1.80 3.56) (layers "F.Cu" "F.Mask") (roundrect_rratio 0.10) (uuid "{det_uuid('jst_p3')}"))
	(pad "MP1" smd roundrect (at -5.48 3.30) (size 2.65 4.33) (layers "F.Cu" "F.Mask") (roundrect_rratio 0.10) (uuid "{det_uuid('jst_mp1')}"))
	(pad "MP2" smd roundrect (at 5.48 3.30) (size 2.65 4.33) (layers "F.Cu" "F.Mask") (roundrect_rratio 0.10) (uuid "{det_uuid('jst_mp2')}"))
	(embedded_fonts no)
	(model "${{KIPRJMOD}}/models/JST_3P_SMD_Horiz.step"
		(offset (xyz 0 0 0))
		(scale (xyz 1 1 1))
		(rotate (xyz 0 0 0))
	)
)
"""
    (FP_LIB_DIR / "JST_3P_SMD_Horiz.kicad_mod").write_text(jst_mod, encoding="utf-8")

    # 3. NPTH Hole footprints (3.00 mm corner mounting holes and 1.50 mm alignment holes)
    for diam_str, diam_val in [("3.0mm", 3.00), ("1.5mm", 1.50)]:
        hole_mod = f"""(footprint "NPTH_{diam_str}"
	(version 20260206)
	(generator "build_led_matrix_kicad")
	(generator_version "10.0")
	(layer "F.Cu")
	(descr "Non-plated through hole {diam_str}")
	(attr exclude_from_pos_files exclude_from_bom)
	(property "Reference" "REF**"
		(at 0 -2.5 0)
		(layer "F.Fab")
		(hide yes)
		(uuid "{det_uuid('hole_ref_' + diam_str)}")
		(effects (font (size 0.8 0.8) (thickness 0.12)))
	)
	(property "Value" "NPTH_{diam_str}"
		(at 0 2.5 0)
		(layer "F.Fab")
		(hide yes)
		(uuid "{det_uuid('hole_val_' + diam_str)}")
		(effects (font (size 0.8 0.8) (thickness 0.12)))
	)
	(pad "" np_thru_hole circle (at 0 0) (size {diam_val:.2f} {diam_val:.2f}) (drill {diam_val:.2f}) (layers "*.Cu" "*.Mask") (uuid "{det_uuid('hole_pad_' + diam_str)}"))
	(embedded_fonts no)
)
"""
        (FP_LIB_DIR / f"NPTH_{diam_str}.kicad_mod").write_text(hole_mod, encoding="utf-8")

    # 4. Exposed Gold Fiducial / Solder Pad helper footprints
    for fid_name, diam in [("Fiducial_1.98mm", 1.98), ("Fiducial_1.91mm", 1.91), ("Fiducial_1.00mm", 1.00), ("Fiducial_0.99mm", 0.99)]:
        fid_mod = f"""(footprint "{fid_name}"
	(version 20260206)
	(generator "build_led_matrix_kicad")
	(generator_version "10.0")
	(layer "F.Cu")
	(attr smd exclude_from_pos_files exclude_from_bom)
	(property "Reference" "REF**"
		(at 0 -1.5 0)
		(layer "F.Fab")
		(hide yes)
		(uuid "{det_uuid(fid_name + '_ref')}")
		(effects (font (size 0.6 0.6) (thickness 0.1)))
	)
	(property "Value" "{fid_name}"
		(at 0 1.5 0)
		(layer "F.Fab")
		(hide yes)
		(uuid "{det_uuid(fid_name + '_val')}")
		(effects (font (size 0.6 0.6) (thickness 0.1)))
	)
	(pad "1" smd circle (at 0 0) (size {diam:.2f} {diam:.2f}) (layers "F.Cu" "F.Mask") (uuid "{det_uuid(fid_name + '_pad')}"))
	(embedded_fonts no)
)
"""
        (FP_LIB_DIR / f"{fid_name}.kicad_mod").write_text(fid_mod, encoding="utf-8")

    for pad_name, w, h in [
        ("SolderPad_Edge_IN", 1.55, 3.15),
        ("SolderPad_Edge_OUT", 1.55, 3.39),
        ("SolderPad_Center_Pwr", 1.78, 4.33),
    ]:
        pad_mod = f"""(footprint "{pad_name}"
	(version 20260206)
	(generator "build_led_matrix_kicad")
	(generator_version "10.0")
	(layer "F.Cu")
	(attr smd exclude_from_pos_files exclude_from_bom)
	(property "Reference" "REF**"
		(at 0 -2.5 0)
		(layer "F.Fab")
		(hide yes)
		(uuid "{det_uuid(pad_name + '_ref')}")
		(effects (font (size 0.6 0.6) (thickness 0.1)))
	)
	(property "Value" "{pad_name}"
		(at 0 2.5 0)
		(layer "F.Fab")
		(hide yes)
		(uuid "{det_uuid(pad_name + '_val')}")
		(effects (font (size 0.6 0.6) (thickness 0.1)))
	)
	(pad "1" smd roundrect (at 0 0) (size {w:.2f} {h:.2f}) (layers "F.Cu" "F.Mask") (roundrect_rratio 0.10) (uuid "{det_uuid(pad_name + '_pad')}"))
	(embedded_fonts no)
)
"""
        (FP_LIB_DIR / f"{pad_name}.kicad_mod").write_text(pad_mod, encoding="utf-8")

    # Write fp-lib-table
    (KICAD_DIR / "fp-lib-table").write_text(
        '(fp_lib_table\n  (version 7)\n  (lib (name "Matrix16x16")(type "KiCad")(uri "${KIPRJMOD}/Matrix16x16.pretty")(options "")(descr "16x16 WS2812B 5050 LED Matrix Footprints"))\n)\n',
        encoding="utf-8",
    )


def build_kicad_pcb() -> Path:
    import pcbnew as pcb

    write_footprint_library()
    spec = json.loads(SPEC_JSON.read_text(encoding="utf-8"))

    b = pcb.BOARD()
    b.SetCopperLayerCount(2)
    b.GetDesignSettings().SetBoardThickness(pcb.FromMM(1.60))

    # Nets
    nets: dict[str, pcb.NETINFO_ITEM] = {}
    for net_name in ["+5V", "GND", "DIN", "DOUT"]:
        ni = pcb.NETINFO_ITEM(b, net_name)
        b.Add(ni)
        nets[net_name] = ni

    def vec(x: float, y: float) -> pcb.VECTOR2I:
        return pcb.VECTOR2I(pcb.FromMM(float(x)), pcb.FromMM(float(y)))

    def add_seg(p1: tuple[float, float], p2: tuple[float, float], layer: int, width: float = 0.15) -> None:
        s = pcb.PCB_SHAPE(b)
        s.SetShape(pcb.SHAPE_T_SEGMENT)
        s.SetStart(vec(*p1))
        s.SetEnd(vec(*p2))
        s.SetLayer(layer)
        s.SetWidth(pcb.FromMM(width))
        b.Add(s)

    def add_arc(start: tuple[float, float], mid: tuple[float, float], end: tuple[float, float], layer: int, width: float = 0.15) -> None:
        s = pcb.PCB_SHAPE(b)
        s.SetShape(pcb.SHAPE_T_ARC)
        s.SetStart(vec(*start))
        s.SetArcGeometry(vec(*start), vec(*mid), vec(*end))
        s.SetLayer(layer)
        s.SetWidth(pcb.FromMM(width))
        b.Add(s)

    # 1. Board outline (Edge.Cuts): 115.0 x 115.0 mm square with 0.5 mm corner fillets
    W, H, R = 115.0, 115.0, 0.5
    k = R * (1.0 - math.sqrt(0.5))
    add_seg((R, 0.0), (W - R, 0.0), pcb.Edge_Cuts, 0.15)
    add_arc((W - R, 0.0), (W - k, k), (W, R), pcb.Edge_Cuts, 0.15)
    add_seg((W, R), (W, H - R), pcb.Edge_Cuts, 0.15)
    add_arc((W, H - R), (W - k, H - k), (W - R, H), pcb.Edge_Cuts, 0.15)
    add_seg((W - R, H), (R, H), pcb.Edge_Cuts, 0.15)
    add_arc((R, H), (k, H - k), (0.0, H - R), pcb.Edge_Cuts, 0.15)
    add_seg((0.0, H - R), (0.0, R), pcb.Edge_Cuts, 0.15)
    add_arc((0.0, R), (k, k), (R, 0.0), pcb.Edge_Cuts, 0.15)

    def place_fp(fp_name: str, ref: str, val: str, x: float, y: float, rot: float = 0.0, back: bool = False) -> pcb.FOOTPRINT:
        fp = pcb.FootprintLoad(str(FP_LIB_DIR), fp_name)
        assert fp is not None, f"Failed to load footprint {fp_name}"
        fp.SetReference(ref)
        fp.SetValue(val)
        fp.SetFPID(pcb.LIB_ID("Matrix16x16", fp_name))
        fp.SetUuid(pcb.KIID(det_uuid(f"fp/{ref}")))
        fp.Reference().SetVisible(False)
        fp.Value().SetVisible(False)
        b.Add(fp)
        fp.SetPosition(vec(x, y))
        if back:
            fp.Flip(fp.GetPosition(), True)
        if rot != 0.0:
            fp.SetOrientationDegrees(rot)
        return fp

    # 2. 4 Corner NPTH mounting holes (Ø3.00 mm)
    corner_coords = [
        ("H1", 2.25, 2.25),
        ("H2", 112.75, 2.25),
        ("H3", 2.25, 112.75),
        ("H4", 112.75, 112.75),
    ]
    for ref, cx, cy in corner_coords:
        place_fp("NPTH_3.0mm", ref, "M3_NPTH", cx, cy)

    # 3. 2 Top NPTH alignment/tooling holes (Ø1.50 mm)
    place_fp("NPTH_1.5mm", "H_ALIGN_L", "ALIGN_1.5MM", 26.24, 2.15)
    place_fp("NPTH_1.5mm", "H_ALIGN_R", "ALIGN_1.5MM", 101.14, 1.79)

    # 4. Exposed Gold Fiducial pads on Front and Back
    place_fp("Fiducial_1.98mm", "FID_F1", "FID_TOP_RIGHT_LG", 107.50, 1.19, back=False)
    place_fp("Fiducial_0.99mm", "FID_F2", "FID_TOP_RIGHT_SM", 104.24, 1.26, back=False)
    place_fp("Fiducial_1.91mm", "FID_F3", "FID_BOT_LEFT_LG", 6.99, 113.48, back=False)
    place_fp("Fiducial_1.00mm", "FID_B1", "FID_REAR_TOP_LEFT", 104.67, 1.64, back=True)

    # 5. 256 x WS2812B 5050 LEDs on F.Cu (16x16 grid at 6.80 mm pitch, 6.50..108.50 mm)
    grid_coords = [round(6.5 + 6.8 * i, 3) for i in range(16)]
    led_idx = 1
    for row_i, y_c in enumerate(grid_coords):
        for col_i, x_c in enumerate(grid_coords):
            ref = f"D{led_idx}"
            fp = place_fp("WS2812B_5050", ref, "WS2812B", x_c, y_c, rot=0.0, back=False)
            for pad in fp.Pads():
                if pad.GetNumber() == "1":
                    pad.SetNet(nets["+5V"])
                elif pad.GetNumber() == "3":
                    pad.SetNet(nets["GND"])
            led_idx += 1

    # 6. Front Silkscreen: Top center model label "16DX16D-256LED-115X115MM"
    def add_pcb_text(
        text_str: str,
        x: float,
        y: float,
        layer: int,
        w_mm: float = 1.35,
        h_mm: float = 1.15,
        thick_mm: float = 0.18,
        mirrored: bool = False,
        bold: bool = False,
    ) -> pcb.PCB_TEXT:
        t = pcb.PCB_TEXT(b)
        t.SetText(text_str)
        t.SetPosition(vec(x, y))
        t.SetLayer(layer)
        t.SetTextSize(vec(w_mm, h_mm))
        t.SetTextThickness(pcb.FromMM(thick_mm))
        t.SetMirrored(mirrored)
        if bold:
            t.SetBold(True)
        b.Add(t)
        return t

    add_pcb_text(
        "16DX16D-256LED-115X115MM",
        57.5,
        2.12,
        pcb.F_SilkS,
        w_mm=1.28,
        h_mm=1.35,
        thick_mm=0.20,
        mirrored=False,
    )

    # 7. Rear JST connectors on B.Cu
    # Upper-right (in rear view): x_front = 115.0 - 89.05 = 25.95 mm, y = 16.14 mm
    # Mating opening faces y = 0 (top edge), signal pads at y = 19.83 mm
    j_in = place_fp("JST_3P_SMD_Horiz", "J_IN", "JST_3P_IN", 25.95, 16.14, rot=0.0, back=True)
    for pad in j_in.Pads():
        n = pad.GetNumber()
        if n == "3":
            pad.SetNet(nets["+5V"])
        elif n == "2":
            pad.SetNet(nets["GND"])
        elif n == "1":
            pad.SetNet(nets["DIN"])

    # Lower-left (in rear view): x_front = 115.0 - 20.88 = 94.12 mm, y = 96.94 mm
    # Rotated 180 deg so mating opening faces y = 115 (bottom edge), signal pads at y = 93.25 mm
    j_out = place_fp("JST_3P_SMD_Horiz", "J_OUT", "JST_3P_OUT", 94.12, 96.94, rot=180.0, back=True)
    for pad in j_out.Pads():
        n = pad.GetNumber()
        if n == "3":
            pad.SetNet(nets["DOUT"])
        elif n == "2":
            pad.SetNet(nets["GND"])
        elif n == "1":
            pad.SetNet(nets["+5V"])

    # 8. Rear edge solder pads and center power injection pads on B.Cu
    # Top-right (in rear view): x_front = [12.33, 10.16, 8.00], y = 2.00 mm ("+ - IN")
    for idx, (xf, net_key) in enumerate([(12.33, "+5V"), (10.16, "GND"), (8.00, "DIN")], 1):
        fp = place_fp("SolderPad_Edge_IN", f"PAD_IN_{idx}", net_key, xf, 2.00, back=True)
        for p in fp.Pads():
            p.SetNet(nets[net_key])

    # Bottom-left (in rear view): x_front = [107.03, 104.99, 102.70], y = 113.05 mm ("DO - +")
    for idx, (xf, net_key) in enumerate([(107.03, "DOUT"), (104.99, "GND"), (102.70, "+5V")], 1):
        fp = place_fp("SolderPad_Edge_OUT", f"PAD_OUT_{idx}", net_key, xf, 113.05, back=True)
        for p in fp.Pads():
            p.SetNet(nets[net_key])

    # Center power injection pads: x_front = [55.09, 50.77], y = 39.05 mm ("+ -")
    for idx, (xf, net_key) in enumerate([(55.09, "+5V"), (50.77, "GND")], 1):
        fp = place_fp("SolderPad_Center_Pwr", f"PAD_PWR_{idx}", net_key, xf, 39.05, back=True)
        for p in fp.Pads():
            p.SetNet(nets[net_key])

    # 9. Rear Silkscreen (B.SilkS, mirrored=True so text reads naturally when viewing B.Cu)
    # Upper-right JST labels: "+  -  DI" below signal pads (at y = 22.85 mm)
    add_pcb_text("+", 28.45, 22.85, pcb.B_SilkS, 1.35, 1.35, 0.22, mirrored=True)
    add_pcb_text("-", 25.95, 22.85, pcb.B_SilkS, 1.35, 1.35, 0.22, mirrored=True)
    add_pcb_text("DI", 23.25, 22.85, pcb.B_SilkS, 1.25, 1.35, 0.22, mirrored=True)

    # Lower-left JST labels: "DO  -  +" above signal pads (at y = 90.25 mm)
    add_pcb_text("DO", 96.75, 90.25, pcb.B_SilkS, 1.25, 1.35, 0.22, mirrored=True)
    add_pcb_text("-", 94.12, 90.25, pcb.B_SilkS, 1.35, 1.35, 0.22, mirrored=True)
    add_pcb_text("+", 91.62, 90.25, pcb.B_SilkS, 1.35, 1.35, 0.22, mirrored=True)

    # Top-right edge pad labels: "+  -  IN" below pads (at y = 4.90 mm)
    add_pcb_text("+", 12.33, 4.90, pcb.B_SilkS, 1.25, 1.25, 0.20, mirrored=True)
    add_pcb_text("-", 10.16, 4.90, pcb.B_SilkS, 1.25, 1.25, 0.20, mirrored=True)
    add_pcb_text("IN", 7.80, 4.90, pcb.B_SilkS, 1.15, 1.25, 0.20, mirrored=True)

    # Bottom-left edge pad labels: "DO  -  +" above pads (at y = 109.65 mm)
    add_pcb_text("DO", 107.20, 109.65, pcb.B_SilkS, 1.15, 1.25, 0.20, mirrored=True)
    add_pcb_text("-", 104.99, 109.65, pcb.B_SilkS, 1.25, 1.25, 0.20, mirrored=True)
    add_pcb_text("+", 102.70, 109.65, pcb.B_SilkS, 1.25, 1.25, 0.20, mirrored=True)

    # Center power pad labels: "+   -" below pads (at y = 42.10 mm)
    add_pcb_text("+", 55.09, 42.10, pcb.B_SilkS, 1.15, 1.15, 0.20, mirrored=True)
    add_pcb_text("-", 50.77, 42.10, pcb.B_SilkS, 1.15, 1.15, 0.20, mirrored=True)

    # 10. Two vertical columns of 16 diagonal via pairs (64 through-vias total)
    def add_via(x: float, y: float, net_name: str, diam: float = 0.55, drill: float = 0.30) -> None:
        v = pcb.PCB_VIA(b)
        v.SetPosition(vec(x, y))
        v.SetWidth(pcb.FromMM(diam))
        v.SetDrill(pcb.FromMM(drill))
        v.SetNet(nets[net_name])
        b.Add(v)

    left_col_pairs = spec["rear_pcb_layout"]["vertical_via_columns"]["left_via_column"]["measured_pair_centers"]
    for item in left_col_pairs:
        _, y_c = item["front_top_left_mm"]
        # Diagonal pair at x_front = 110.48 and 109.65 mm
        add_via(110.48, y_c - 0.22, "+5V")
        add_via(109.65, y_c + 0.22, "GND")

    center_col_ys = spec["rear_pcb_layout"]["vertical_via_columns"]["center_via_column"]["measured_pair_y_centers_top_left_origin_mm"]
    for row_idx, y_c in enumerate(center_col_ys):
        # Row 5 via sits just below the "+" silkscreen of the center power pad
        y_adj = 43.45 if row_idx == 5 else y_c
        # Diagonal pair at x_front = 55.09 and 54.53 mm
        add_via(55.09, y_adj - 0.22, "+5V")
        add_via(54.53, y_adj + 0.22, "GND")

    # 11. Subtle copper tracks on B.Cu and F.Cu (visible as realistic copper relief under matte black soldermask)
    def add_track(p1: tuple[float, float], p2: tuple[float, float], layer: int, width: float, net_name: str) -> None:
        t = pcb.PCB_TRACK(b)
        t.SetStart(vec(*p1))
        t.SetEnd(vec(*p2))
        t.SetLayer(layer)
        t.SetWidth(pcb.FromMM(width))
        t.SetNet(nets[net_name])
        b.Add(t)

    # Rear vertical bus tracks along the two via columns and connecting to JST & edge pads
    add_track((110.48, 8.5), (110.48, 112.0), pcb.B_Cu, 1.6, "+5V")
    add_track((109.65, 8.5), (109.65, 112.0), pcb.B_Cu, 1.6, "GND")
    add_track((55.09, 8.0), (55.09, 110.5), pcb.B_Cu, 1.6, "+5V")
    add_track((50.77, 8.0), (50.77, 110.5), pcb.B_Cu, 1.6, "GND")
    # Traces from top-right edge pads to J_IN
    add_track((12.33, 2.00), (12.33, 15.50), pcb.B_Cu, 0.8, "+5V")
    add_track((12.33, 15.50), (28.45, 19.83), pcb.B_Cu, 0.8, "+5V")
    add_track((10.16, 2.00), (10.16, 17.00), pcb.B_Cu, 0.8, "GND")
    add_track((10.16, 17.00), (25.95, 19.83), pcb.B_Cu, 0.8, "GND")
    add_track((8.00, 2.00), (8.00, 18.50), pcb.B_Cu, 0.5, "DIN")
    add_track((8.00, 18.50), (23.45, 19.83), pcb.B_Cu, 0.5, "DIN")
    # Traces from bottom-left edge pads to J_OUT
    add_track((107.03, 113.05), (107.03, 97.50), pcb.B_Cu, 0.5, "DOUT")
    add_track((107.03, 97.50), (96.62, 93.25), pcb.B_Cu, 0.5, "DOUT")
    add_track((104.99, 113.05), (104.99, 96.00), pcb.B_Cu, 0.8, "GND")
    add_track((104.99, 96.00), (94.12, 93.25), pcb.B_Cu, 0.8, "GND")
    add_track((102.70, 113.05), (102.70, 94.50), pcb.B_Cu, 0.8, "+5V")
    add_track((102.70, 94.50), (91.62, 93.25), pcb.B_Cu, 0.8, "+5V")

    pcb_path = KICAD_DIR / "LED_Matrix_16x16_115x115mm.kicad_pcb"
    pcb.SaveBoard(str(pcb_path), b)

    # Inject explicit KiCad 10 stackup colors (Black solder mask #111111, White silkscreen #F5F5F5, ENIG gold finish)
    # and un-tent vias so the 64 via annular rings & holes are visible on front and back.
    pcb_text = pcb_path.read_text(encoding="utf-8")
    pcb_text = pcb_text.replace(
        "(tenting\n\t\t\t(front yes)\n\t\t\t(back yes)\n\t\t)",
        "(tenting\n\t\t\t(front no)\n\t\t\t(back no)\n\t\t)",
    )
    stackup_sexp = """		(stackup
			(layer "F.SilkS"
				(type "Top Silk Screen")
				(color "#F5F5F5")
			)
			(layer "F.Paste"
				(type "Top Solder Paste")
			)
			(layer "F.Mask"
				(type "Top Solder Mask")
				(thickness 0.01)
				(color "#111111")
			)
			(layer "F.Cu"
				(type "copper")
				(thickness 0.035)
			)
			(layer "dielectric 1"
				(type "core")
				(thickness 1.51)
				(material "FR4")
				(epsilon_r 4.5)
				(loss_tangent 0.02)
			)
			(layer "B.Cu"
				(type "copper")
				(thickness 0.035)
			)
			(layer "B.Mask"
				(type "Bottom Solder Mask")
				(thickness 0.01)
				(color "#111111")
			)
			(layer "B.Paste"
				(type "Bottom Solder Paste")
			)
			(layer "B.SilkS"
				(type "Bottom Silk Screen")
				(color "#F5F5F5")
			)
			(copper_finish "ENIG")
			(dielectric_constraints no)
		)
"""
    pcb_text = pcb_text.replace("\t(setup\n", "\t(setup\n" + stackup_sexp, 1)
    pcb_path.write_text(pcb_text, encoding="utf-8")

    # Validate round-trip with pcbnew.LoadBoard
    b_check = pcb.LoadBoard(str(pcb_path))
    assert b_check is not None
    print(f"Generated and verified {pcb_path} ({len(list(b_check.GetFootprints()))} footprints, {len(list(b_check.GetTracks()))} tracks/vias)")

    # Write minimal .kicad_pro
    pro_path = KICAD_DIR / "LED_Matrix_16x16_115x115mm.kicad_pro"
    pro_path.write_text(
        json.dumps(
            {
                "meta": {"filename": "LED_Matrix_16x16_115x115mm.kicad_pro", "version": 1},
                "board": {
                    "design_settings": {
                        "rules": {
                            "min_clearance": 0.15,
                            "min_track_width": 0.15,
                            "min_via_diameter": 0.5,
                            "min_through_hole_diameter": 0.25,
                        }
                    }
                },
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    return pcb_path


# ---------------------------------------------------------------------------
# Phase 3: Export 3D STEP/GLB and Raytraced Renders via kicad-cli
# ---------------------------------------------------------------------------
def run_exports_and_renders(pcb_path: Path) -> None:
    RENDERS_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Export full-board GLB and STEP
    glb_out = KICAD_DIR / "LED_Matrix_16x16_KiCad.glb"
    step_out = KICAD_DIR / "LED_Matrix_16x16_KiCad.step"

    for fmt, out_file in [("glb", glb_out), ("step", step_out)]:
        cmd = [
            str(KICAD_CLI_EXE),
            "pcb",
            "export",
            fmt,
            "--force",
            "--subst-models",
            "--include-pads",
            "--include-tracks",
            "--include-silkscreen",
            "--include-soldermask",
            "-o",
            str(out_file),
            str(pcb_path),
        ]
        print(f"Running kicad-cli pcb export {fmt} -> {out_file.name} ...")
        subprocess.run(cmd, check=True)
        print(f"Exported {out_file} ({out_file.stat().st_size:,} bytes)")

    # 2. Render 1600x1600 photorealistic 3D views
    renders = [
        (
            "front_orthographic.png",
            [
                "--side", "top",
                "--width", "1600",
                "--height", "1600",
                "--quality", "high",
                "--use-board-stackup-colors",
                "--background", "opaque",
                "--zoom", "1.0",
            ],
        ),
        (
            "back_orthographic.png",
            [
                "--side", "bottom",
                "--width", "1600",
                "--height", "1600",
                "--quality", "high",
                "--use-board-stackup-colors",
                "--background", "opaque",
                "--zoom", "1.0",
            ],
        ),
        (
            "front_isometric.png",
            [
                "--side", "top",
                "--perspective",
                "--rotate", "-35,0,30",
                "--width", "1600",
                "--height", "1600",
                "--quality", "high",
                "--use-board-stackup-colors",
                "--background", "opaque",
                "--zoom", "0.72",
            ],
        ),
        (
            "back_isometric.png",
            [
                "--side", "bottom",
                "--perspective",
                "--rotate", "-35,0,-30",
                "--width", "1600",
                "--height", "1600",
                "--quality", "high",
                "--use-board-stackup-colors",
                "--background", "opaque",
                "--zoom", "0.72",
            ],
        ),
        (
            "corner_detail_closeup.png",
            [
                "--side", "top",
                "--width", "1600",
                "--height", "1600",
                "--quality", "high",
                "--use-board-stackup-colors",
                "--background", "opaque",
                "--pivot", "4.3,4.3,0",
                "--zoom", "4.2",
            ],
        ),
    ]

    for filename, extra_args in renders:
        out_png = RENDERS_DIR / filename
        cmd = [
            str(KICAD_CLI_EXE),
            "pcb",
            "render",
            "-o",
            str(out_png),
            *extra_args,
            str(pcb_path),
        ]
        print(f"Rendering {filename} ...")
        subprocess.run(cmd, check=True)
        print(f"Rendered {out_png} ({out_png.stat().st_size:,} bytes)")


def build_comparison_image() -> None:
    if str(CAD_PYTHON_SITE) not in sys.path:
        sys.path.insert(0, str(CAD_PYTHON_SITE))
    from PIL import Image, ImageDraw, ImageFont

    front_png = RENDERS_DIR / "front_orthographic.png"
    back_png = RENDERS_DIR / "back_orthographic.png"
    out_comp = RENDERS_DIR / "comparison_photo_vs_3d.png"

    photo = Image.open(REF_PHOTO_SIDE_BY_SIDE).convert("RGB")
    front_3d = Image.open(front_png).convert("RGB")
    back_3d = Image.open(back_png).convert("RGB")

    # Crop the front and rear PCBs from the reference side-by-side photo
    # From matrix_dimensions.json:
    # front_pcb_left_half: x in [25, 500], y in [265, 745]
    # rear_pcb_right_half: x in [500, 975], y in [265, 745]
    photo_front = photo.crop((25, 265, 500, 740)).resize((720, 720), Image.Resampling.LANCZOS)
    photo_back = photo.crop((500, 265, 975, 740)).resize((720, 720), Image.Resampling.LANCZOS)

    # Crop any excess margin around the rendered 1600x1600 orthographic views so the PCB fills ~680x680 inside 720x720
    def tight_crop_pcb(img: Image.Image, target_size: int = 720, pad: int = 18) -> Image.Image:
        # Background of kicad-cli opaque render is light/grayish; PCB is dark (#111111)
        gray = img.convert("L")
        # Threshold dark pixels (< 80) to find PCB bounding box
        mask = gray.point(lambda p: 255 if p < 80 else 0)
        bbox = mask.getbbox()
        if bbox:
            x0, y0, x1, y1 = bbox
            m = max(0, int((x1 - x0) * 0.025))
            cropped = img.crop((max(0, x0 - m), max(0, y0 - m), min(img.width, x1 + m), min(img.height, y1 + m)))
            return cropped.resize((target_size, target_size), Image.Resampling.LANCZOS)
        return img.resize((target_size, target_size), Image.Resampling.LANCZOS)

    render_front_crop = tight_crop_pcb(front_3d, 720)
    render_back_crop = tight_crop_pcb(back_3d, 720)

    canvas_w = 1560
    canvas_h = 1620
    canvas = Image.new("RGB", (canvas_w, canvas_h), (248, 249, 250))
    draw = ImageDraw.Draw(canvas)

    try:
        font_title = ImageFont.truetype("arialbd.ttf", 28)
        font_sub = ImageFont.truetype("arialbd.ttf", 22)
    except Exception:
        font_title = ImageFont.load_default()
        font_sub = ImageFont.load_default()

    draw.text(
        (canvas_w // 2, 28),
        "16DX16D-256LED-115X115MM — Reference Photograph (Top) vs. KiCad 10.0 3D Raytrace (Bottom)",
        fill=(20, 24, 30),
        anchor="mm",
        font=font_title,
    )

    # Top row: Reference Photograph (Front & Rear)
    draw.text((400, 72), "Reference Photo — Front (16x16 WS2812B 5050)", fill=(50, 55, 65), anchor="mm", font=font_sub)
    draw.text((1160, 72), "Reference Photo — Rear (JST 3P, Edge/Center Pads, 64 Vias)", fill=(50, 55, 65), anchor="mm", font=font_sub)
    canvas.paste(photo_front, (40, 95))
    canvas.paste(photo_back, (800, 95))

    # Bottom row: KiCad 10.0 Raytraced 3D Renders (Front & Rear)
    draw.text((400, 852), "KiCad 10.0 3D Render — Front (--side top)", fill=(20, 90, 160), anchor="mm", font=font_sub)
    draw.text((1160, 852), "KiCad 10.0 3D Render — Rear (--side bottom)", fill=(20, 90, 160), anchor="mm", font=font_sub)
    canvas.paste(render_front_crop, (40, 875))
    canvas.paste(render_back_crop, (800, 875))

    canvas.save(out_comp, quality=95)
    print(f"Saved comparison image {out_comp} ({out_comp.stat().st_size:,} bytes)")


def main() -> None:
    parser = argparse.ArgumentParser(description="Build 16x16 LED matrix KiCad 10 PCB, 3D STEP/GLB models, and raytraced renders.")
    parser.add_argument("--step-only", action="store_true", help="Only build the 3D STEP component models using build123d.")
    parser.add_argument("--pcb-only", action="store_true", help="Only build the KiCad footprint library and .kicad_pcb using pcbnew.")
    parser.add_argument("--comp-only", action="store_true", help="Only build the side-by-side comparison image using Pillow.")
    args = parser.parse_args()

    if args.step_only:
        build_step_models()
        return
    if args.pcb_only:
        build_kicad_pcb()
        return
    if args.comp_only:
        build_comparison_image()
        return

    # Full pipeline orchestration across both Python runtimes if needed
    try:
        if str(CAD_PYTHON_SITE) not in sys.path:
            sys.path.insert(0, str(CAD_PYTHON_SITE))
        import build123d  # noqa: F401
        build_step_models()
    except ImportError:
        env = os.environ.copy()
        env["PYTHONPATH"] = str(CAD_PYTHON_SITE)
        subprocess.run([str(CAD_PYTHON_EXE), str(SCRIPT_PATH), "--step-only"], env=env, check=True)

    pcb_path = KICAD_DIR / "LED_Matrix_16x16_115x115mm.kicad_pcb"
    try:
        import pcbnew  # noqa: F401
        build_kicad_pcb()
    except ImportError:
        subprocess.run([str(KICAD_PYTHON_EXE), str(SCRIPT_PATH), "--pcb-only"], check=True)

    run_exports_and_renders(pcb_path)

    try:
        from PIL import Image  # noqa: F401
        build_comparison_image()
    except ImportError:
        env = os.environ.copy()
        env["PYTHONPATH"] = str(CAD_PYTHON_SITE)
        subprocess.run([str(CAD_PYTHON_EXE), str(SCRIPT_PATH), "--comp-only"], env=env, check=True)


if __name__ == "__main__":
    main()
