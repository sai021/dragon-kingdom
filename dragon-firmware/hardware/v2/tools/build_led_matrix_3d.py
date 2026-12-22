#!/usr/bin/env python3
"""
Reproducible Parametric 3D CAD & Multi-Format Mesh Builder for the
16DX16D-256LED-115X115MM (16x16 WS2812B 5050 RGB LED Matrix) Panel.

Generates:
1. Clean, documented dimensional specification JSON:
   - hardware/v2/models/led_matrix_16x16_spec.json
2. High-detail OpenCASCADE B-Rep (.step) and mesh (.glb, .stl) component models:
   - output/local/models/led-matrix-16x16/components/WS2812B_5050.{step,glb,stl}
   - output/local/models/led-matrix-16x16/components/Header_3P_SMD_Horiz.{step,glb,stl}
3. Complete 256-LED full-assembly 3D CAD & multi-material mesh models:
   - output/local/models/led-matrix-16x16/LED_Matrix_16x16_115x115mm.step
   - output/local/models/led-matrix-16x16/LED_Matrix_16x16_115x115mm.glb
   - output/local/models/led-matrix-16x16/LED_Matrix_16x16_115x115mm.stl
   - output/local/models/led-matrix-16x16/LED_Matrix_16x16_115x115mm.3mf
   - output/local/models/led-matrix-16x16/LED_Matrix_16x16_115x115mm.obj
   - output/local/models/led-matrix-16x16/LED_Matrix_16x16_115x115mm.mtl
4. High-resolution multi-view technical CAD sheet:
   - output/local/models/led-matrix-16x16/cad_multiview_sheet.png

Coordinate System (3D Front-Centered CAD Convention):
- Origin (0, 0, 0) is at the geometric center of the Front PCB surface.
- +X is Right in Front View (X in [-57.5, +57.5] mm).
- +Y is Up in Front View (Y in [-57.5, +57.5] mm).
- +Z points outward from the Front LED surface:
  - PCB substrate spans Z in [-1.60, 0.00] mm.
  - Front 256x WS2812B 5050 LEDs span Z in [0.00, +1.60] mm.
  - Rear 2x 3-pin horizontal SMD JST wafer headers span Z in [-5.10, -1.60] mm.
- Mapping from Front Top-Left image coordinates (x_front, y_front):
  - X_3d = x_front - 57.5
  - Y_3d = 57.5 - y_front
- Mapping from Rear Top-Left image coordinates (x_rear, y_rear):
  - Since Rear View is flipped horizontally across the vertical Y-axis,
    x_front = 115.0 - x_rear and y_front = y_rear:
  - X_3d = (115.0 - x_rear) - 57.5 = 57.5 - x_rear
  - Y_3d = 57.5 - y_rear
"""

from __future__ import annotations

import copy
import json
import math
import os
import sys
import time
from pathlib import Path
from typing import Dict, List, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
import numpy as np
import trimesh
from trimesh.exchange.obj import export_obj

from build123d import (
    Align,
    Axis,
    Box,
    Color,
    Compound,
    Cylinder,
    Location,
    Part,
    Rotation,
    Shape,
    Text,
    Vector,
    export_step,
    extrude,
)


# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
SCRIPT_PATH = Path(__file__).resolve()
V2_DIR = SCRIPT_PATH.parent.parent  # .../dragon-firmware/hardware/v2
FIRMWARE_DIR = V2_DIR.parent.parent  # .../dragon-firmware
REPO_ROOT = FIRMWARE_DIR.parent  # .../dragon

SCRATCH_SPEC_PATH = Path(
    r"C:\Users\sai02\.gemini\antigravity\brain\feed7c36-5e18-4d41-8bf3-71a15d36fcb4\scratch\matrix_dimensions.json"
)
SPEC_OUT_PATH = V2_DIR / "models" / "led_matrix_16x16_spec.json"
OUTPUT_DIR = REPO_ROOT / "output" / "local" / "models" / "led-matrix-16x16"
COMPONENTS_DIR = OUTPUT_DIR / "components"


# ---------------------------------------------------------------------------
# Material Palette (RGB 0..1 for STEP, RGBA 0..255 for glTF/OBJ)
# ---------------------------------------------------------------------------
MATERIALS = {
    "PCB_Substrate": {
        "rgb": (0.09, 0.10, 0.12),
        "rgba255": [23, 26, 31, 255],
        "metallic": 0.08,
        "roughness": 0.75,
    },
    "Gold_ENIG": {
        "rgb": (0.86, 0.69, 0.22),
        "rgba255": [220, 176, 56, 255],
        "metallic": 0.85,
        "roughness": 0.22,
    },
    "Silkscreen_White": {
        "rgb": (0.95, 0.96, 0.97),
        "rgba255": [242, 245, 248, 255],
        "metallic": 0.02,
        "roughness": 0.60,
    },
    "LED_Package_White": {
        "rgb": (0.96, 0.96, 0.95),
        "rgba255": [245, 245, 242, 255],
        "metallic": 0.04,
        "roughness": 0.35,
    },
    "LED_Lens_Diffused": {
        "rgb": (0.87, 0.90, 0.93),
        "rgba255": [222, 230, 237, 255],
        "metallic": 0.02,
        "roughness": 0.20,
    },
    "LED_Leadframe_Silver": {
        "rgb": (0.78, 0.81, 0.84),
        "rgba255": [199, 207, 214, 255],
        "metallic": 0.80,
        "roughness": 0.25,
    },
    "LED_IC_Die_Dark": {
        "rgb": (0.16, 0.18, 0.22),
        "rgba255": [41, 46, 56, 255],
        "metallic": 0.40,
        "roughness": 0.30,
    },
    "Tin_Lead_Silver": {
        "rgb": (0.82, 0.84, 0.86),
        "rgba255": [209, 214, 220, 255],
        "metallic": 0.85,
        "roughness": 0.25,
    },
    "Header_Housing_Ivory": {
        "rgb": (0.91, 0.88, 0.80),
        "rgba255": [232, 224, 204, 255],
        "metallic": 0.05,
        "roughness": 0.45,
    },
    "Header_Pin_BrassTin": {
        "rgb": (0.84, 0.82, 0.74),
        "rgba255": [214, 209, 189, 255],
        "metallic": 0.82,
        "roughness": 0.25,
    },
}


def b123d_color(mat_name: str) -> Color:
    r, g, b = MATERIALS[mat_name]["rgb"]
    return Color(r, g, b)


# ---------------------------------------------------------------------------
# Coordinate Transform Helpers
# ---------------------------------------------------------------------------
def front_tl_to_3d(x_front: float, y_front: float) -> Tuple[float, float]:
    """Convert Front View Top-Left (x_front, y_front) mm to 3D CAD (X_3d, Y_3d) mm."""
    return round(x_front - 57.5, 4), round(57.5 - y_front, 4)


def rear_tl_to_3d(x_rear: float, y_rear: float) -> Tuple[float, float]:
    """Convert Rear View Top-Left (x_rear, y_rear) mm to 3D CAD (X_3d, Y_3d) mm."""
    return round(57.5 - x_rear, 4), round(57.5 - y_rear, 4)


# ---------------------------------------------------------------------------
# 1. Specification Generation & Enrichment
# ---------------------------------------------------------------------------
def build_and_save_spec() -> dict:
    source_path = SCRATCH_SPEC_PATH if SCRATCH_SPEC_PATH.exists() else SPEC_OUT_PATH
    with open(source_path, "r", encoding="utf-8") as f:
        raw_spec = json.load(f)

    spec = copy.deepcopy(raw_spec)

    # Compute exact 64 through-via 3D coordinates (2 columns of 16 diagonal pairs)
    left_col_vias_3d = []
    for item in raw_spec["rear_pcb_layout"]["vertical_via_columns"]["left_via_column"]["measured_pair_centers"]:
        r_idx = item["row_index"]
        _, y_rear = item["rear_top_left_mm"]
        # Pair offsets in rear X: [4.52, 5.35] mm, diagonal Y offset: +-0.28 mm
        x1_3d, y1_3d = rear_tl_to_3d(4.52, y_rear - 0.28)
        x2_3d, y2_3d = rear_tl_to_3d(5.35, y_rear + 0.28)
        left_col_vias_3d.append(
            {
                "row_index": r_idx,
                "via_a_3d_mm": [x1_3d, y1_3d],
                "via_b_3d_mm": [x2_3d, y2_3d],
            }
        )

    center_col_vias_3d = []
    for r_idx, y_rear in enumerate(
        raw_spec["rear_pcb_layout"]["vertical_via_columns"]["center_via_column"][
            "measured_pair_y_centers_top_left_origin_mm"
        ]
    ):
        # Pair offsets in rear X: [59.91, 60.47] mm, diagonal Y offset: +-0.28 mm
        x1_3d, y1_3d = rear_tl_to_3d(59.91, y_rear - 0.28)
        x2_3d, y2_3d = rear_tl_to_3d(60.47, y_rear + 0.28)
        center_col_vias_3d.append(
            {
                "row_index": r_idx,
                "via_a_3d_mm": [x1_3d, y1_3d],
                "via_b_3d_mm": [x2_3d, y2_3d],
            }
        )

    spec["cad_3d_specification"] = {
        "coordinate_system": {
            "origin": "Geometric center of the Front PCB surface (0, 0, 0) mm",
            "x_axis": "+X is Right in Front View ([-57.5, +57.5] mm); in Rear View +X_3d points Left",
            "y_axis": "+Y is Up in Front View and Rear View ([-57.5, +57.5] mm)",
            "z_axis": "+Z points out of the Front PCB face; PCB is Z in [-1.60, 0.00] mm, Front LEDs in [0.00, +1.60] mm, Rear SMD headers in [-5.10, -1.60] mm",
            "transform_from_front_top_left_mm": {
                "X_3d": "x_front - 57.5",
                "Y_3d": "57.5 - y_front",
            },
            "transform_from_rear_top_left_mm": {
                "X_3d": "(115.0 - x_rear) - 57.5 = 57.5 - x_rear",
                "Y_3d": "57.5 - y_rear",
                "proof_from_alignment_holes": (
                    "Front top-left alignment hole is at x_front=26.24 mm (X_3d=-31.26 mm) and appears in "
                    "Rear View at x_rear=88.76 mm (above the + - DI header). Front top-right alignment hole "
                    "is at x_front=101.14 mm (X_3d=+43.64 mm) and appears in Rear View at x_rear=13.86 mm."
                ),
            },
        },
        "pcb_substrate": {
            "width_x_mm": 115.0,
            "height_y_mm": 115.0,
            "thickness_z_mm": 1.60,
            "z_bounds_mm": [-1.60, 0.00],
            "corner_mounting_holes_3d_mm": [
                {"id": "MH_TL", "center_xy_mm": [-55.25, 55.25], "diameter_mm": 3.00},
                {"id": "MH_TR", "center_xy_mm": [55.25, 55.25], "diameter_mm": 3.00},
                {"id": "MH_BL", "center_xy_mm": [-55.25, -55.25], "diameter_mm": 3.00},
                {"id": "MH_BR", "center_xy_mm": [55.25, -55.25], "diameter_mm": 3.00},
            ],
            "top_alignment_holes_3d_mm": [
                {"id": "ALIGN_TL", "center_xy_mm": [-31.26, 55.35], "diameter_mm": 1.50},
                {"id": "ALIGN_TR", "center_xy_mm": [43.64, 55.71], "diameter_mm": 1.50},
            ],
            "through_vias_64": {
                "drill_diameter_mm": 0.45,
                "annular_ring_diameter_mm": 0.80,
                "left_rear_column_pairs_3d": left_col_vias_3d,
                "center_rear_column_pairs_3d": center_col_vias_3d,
            },
        },
        "front_features_3d": {
            "led_grid_centers_xy_mm": [
                -51.0, -44.2, -37.4, -30.6, -23.8, -17.0, -10.2, -3.4,
                3.4, 10.2, 17.0, 23.8, 30.6, 37.4, 44.2, 51.0,
            ],
            "fiducials_3d_mm": [
                {"id": "FID_F_TR_LARGE", "center_xy_mm": [50.00, 56.31], "diameter_mm": 1.98},
                {"id": "FID_F_TR_SMALL", "center_xy_mm": [46.74, 56.24], "diameter_mm": 0.99},
                {"id": "FID_F_BL_LARGE", "center_xy_mm": [-50.51, -55.98], "diameter_mm": 1.91},
            ],
            "silkscreen_model_callout": {
                "text": "16DX16D-256LED-115X115MM",
                "center_xy_mm": [0.0, 55.55],
                "font_height_mm": 1.85,
            },
        },
        "rear_features_3d": {
            "component_local_convention": {
                "component_name": "Header_3P_SMD_Horiz",
                "housing_size_xyz_mm": [8.80, 7.38, 3.50],
                "local_origin": "Housing XY center (0,0), mounting plane at Z=0, body extending to Z=+3.50 mm",
                "mating_cavity_direction": "+Y (opening at Y=+3.69 mm)",
                "signal_pins_exit_direction": "-Y (3 gull-wing leads at X=-2.50, 0.00, +2.50 mm, solder feet centered at Y=-5.47 mm)",
                "side_anchor_tabs": "X=+-5.50 mm, Y=+1.52 mm (near mating opening end)",
            },
            "j_in_header_upper_right_rear": {
                "designator": "J_IN",
                "labels_left_to_right_in_rear_view": ["+", "-", "DI"],
                "housing_center_3d_mm": [-31.55, 43.14, -1.60],
                "placement_rotation_deg": {"Rx": 0.0, "Ry": 180.0, "Rz": 0.0},
                "mating_opening_faces_3d": "+Y_3d (toward top PCB edge Y=+57.5 mm)",
                "signal_pads_3d_mm": [
                    {"label": "+", "center_xy_mm": [-29.01, 37.67], "size_xy_mm": [2.04, 3.56]},
                    {"label": "-", "center_xy_mm": [-31.55, 37.67], "size_xy_mm": [2.04, 3.56]},
                    {"label": "DI", "center_xy_mm": [-34.10, 37.67], "size_xy_mm": [2.04, 3.56]},
                ],
                "mechanical_pads_3d_mm": [
                    {"label": "left_in_rear_view", "center_xy_mm": [-26.08, 44.66], "size_xy_mm": [2.80, 4.33]},
                    {"label": "right_in_rear_view", "center_xy_mm": [-37.03, 44.66], "size_xy_mm": [2.80, 4.33]},
                ],
            },
            "j_out_header_lower_left_rear": {
                "designator": "J_OUT",
                "labels_left_to_right_in_rear_view": ["DO", "-", "+"],
                "housing_center_3d_mm": [36.67, -41.10, -1.60],
                "placement_rotation_deg": {"Rx": 180.0, "Ry": 0.0, "Rz": 0.0},
                "mating_opening_faces_3d": "-Y_3d (toward bottom PCB edge Y=-57.5 mm)",
                "signal_pads_3d_mm": [
                    {"label": "DO", "center_xy_mm": [39.09, -35.75], "size_xy_mm": [1.78, 3.31]},
                    {"label": "-", "center_xy_mm": [36.54, -35.75], "size_xy_mm": [1.78, 3.82]},
                    {"label": "+", "center_xy_mm": [34.12, -35.88], "size_xy_mm": [1.53, 3.56]},
                ],
                "mechanical_pads_3d_mm": [
                    {"label": "left_in_rear_view", "center_xy_mm": [42.27, -42.75], "size_xy_mm": [2.55, 4.58]},
                    {"label": "right_in_rear_view", "center_xy_mm": [31.07, -42.62], "size_xy_mm": [2.04, 4.33]},
                ],
            },
            "top_right_rear_edge_pads_in_3d_mm": [
                {"label": "+", "center_xy_mm": [-45.17, 55.48], "size_xy_mm": [1.78, 3.05]},
                {"label": "-", "center_xy_mm": [-47.34, 55.61], "size_xy_mm": [1.53, 3.31]},
                {"label": "IN", "center_xy_mm": [-49.50, 55.48], "size_xy_mm": [1.78, 3.05]},
            ],
            "bottom_left_rear_edge_pads_out_3d_mm": [
                {"label": "DO", "center_xy_mm": [49.53, -55.60], "size_xy_mm": [1.78, 3.31]},
                {"label": "-", "center_xy_mm": [47.49, -55.60], "size_xy_mm": [1.78, 3.31]},
                {"label": "+", "center_xy_mm": [45.20, -55.47], "size_xy_mm": [1.78, 3.56]},
            ],
            "center_power_pads_3d_mm": [
                {"label": "+", "center_xy_mm": [-2.41, 18.45], "size_xy_mm": [1.78, 4.33]},
                {"label": "-", "center_xy_mm": [-6.73, 18.45], "size_xy_mm": [1.78, 4.33]},
            ],
            "rear_fiducial_3d_mm": {
                "id": "FID_R_TL_SMALL",
                "center_xy_mm": [47.17, 55.86],
                "diameter_mm": 1.00,
            },
        },
    }

    SPEC_OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(SPEC_OUT_PATH, "w", encoding="utf-8") as f:
        json.dump(spec, f, indent=2)
    return spec


# ---------------------------------------------------------------------------
# 2. B-Rep & Mesh Conversion Utilities
# ---------------------------------------------------------------------------
def shape_to_trimesh(shape: Shape, tol: float = 0.03, angular_tol: float = 0.2) -> trimesh.Trimesh:
    """Tessellate a build123d Shape into a trimesh.Trimesh."""
    verts, tris = shape.tessellate(tol, angular_tolerance=angular_tol)
    v_arr = np.array([[v.X, v.Y, v.Z] for v in verts], dtype=np.float64)
    f_arr = np.array(tris, dtype=np.int64)
    return trimesh.Trimesh(vertices=v_arr, faces=f_arr, process=False)


def apply_pbr_material(mesh: trimesh.Trimesh, mat_name: str) -> trimesh.Trimesh:
    """Assign a PBRMaterial to a Trimesh for GLB/3MF export."""
    m_info = MATERIALS[mat_name]
    mesh.visual = trimesh.visual.TextureVisuals(
        material=trimesh.visual.material.PBRMaterial(
            name=mat_name,
            baseColorFactor=m_info["rgba255"],
            metallicFactor=m_info["metallic"],
            roughnessFactor=m_info["roughness"],
        )
    )
    return mesh


def make_obj_scene(material_meshes: Dict[str, trimesh.Trimesh]) -> trimesh.Scene:
    """Create a Scene with SimpleMaterial assigned for clean Wavefront OBJ + MTL export."""
    sc = trimesh.Scene()
    for mat_name, mesh in material_meshes.items():
        m_copy = mesh.copy()
        rgba = MATERIALS[mat_name]["rgba255"]
        rgb_f = [c / 255.0 for c in rgba[:3]]
        m_copy.visual = trimesh.visual.TextureVisuals(
            material=trimesh.visual.material.SimpleMaterial(
                name=mat_name,
                ambient=[0.25, 0.25, 0.25],
                diffuse=rgba,
                specular=[0.35, 0.35, 0.35],
                glossiness=32.0 * (1.0 - MATERIALS[mat_name]["roughness"]),
            )
        )
        sc.add_geometry(m_copy, node_name=mat_name, geom_name=mat_name)
    return sc


def instance_mesh_xy(base_mesh: trimesh.Trimesh, xy_positions: List[Tuple[float, float]]) -> trimesh.Trimesh:
    """Fast vectorized instancing of a Trimesh across a list of (X, Y) translations."""
    n = len(xy_positions)
    v0 = base_mesh.vertices
    f0 = base_mesh.faces
    nv = len(v0)
    offsets = np.zeros((n, 1, 3), dtype=np.float64)
    offsets[:, 0, 0] = [p[0] for p in xy_positions]
    offsets[:, 0, 1] = [p[1] for p in xy_positions]
    all_v = (v0[None, :, :] + offsets).reshape(-1, 3)
    f_offsets = (np.arange(n, dtype=np.int64) * nv)[:, None, None]
    all_f = (f0[None, :, :] + f_offsets).reshape(-1, 3)
    return trimesh.Trimesh(vertices=all_v, faces=all_f, process=False)


def transform_mesh(
    base_mesh: trimesh.Trimesh,
    translation: Tuple[float, float, float],
    rx_deg: float = 0.0,
    ry_deg: float = 0.0,
    rz_deg: float = 0.0,
) -> trimesh.Trimesh:
    """Apply Euler rotation (in degrees) followed by translation to a Trimesh copy."""
    m = base_mesh.copy()
    mat = np.eye(4)
    if rx_deg != 0.0:
        mat = trimesh.transformations.rotation_matrix(math.radians(rx_deg), [1, 0, 0]) @ mat
    if ry_deg != 0.0:
        mat = trimesh.transformations.rotation_matrix(math.radians(ry_deg), [0, 1, 0]) @ mat
    if rz_deg != 0.0:
        mat = trimesh.transformations.rotation_matrix(math.radians(rz_deg), [0, 0, 1]) @ mat
    mat[:3, 3] = translation
    m.apply_transform(mat)
    return m


# ---------------------------------------------------------------------------
# 3. Component 1: WS2812B 5050 RGB LED (WS2812B_5050)
# ---------------------------------------------------------------------------
def build_ws2812b_5050_parts() -> Dict[str, Shape]:
    """
    Construct the WS2812B 5050 SMD RGB LED sub-parts centered at (0,0) in XY, Z in [0, 1.60] mm.
    Returns dictionary mapping material group name to build123d Shape.
    """
    # 1. White PPA/PCT package body (5.00 x 5.00 x 1.60 mm) with recessed Ø4.00 mm cavity (depth 0.35 mm)
    outer_box = Box(5.00, 5.00, 1.60, align=(Align.CENTER, Align.CENTER, Align.MIN))
    cavity_cut = Cylinder(
        radius=2.00,
        height=0.40,
        align=(Align.CENTER, Align.CENTER, Align.MIN),
    ).moved(Location((0.0, 0.0, 1.25)))
    # Subtle Pin-1 corner chamfer notch on top-left/bottom-right corner rim
    corner_notch = (
        Box(0.55, 0.55, 0.45, align=(Align.CENTER, Align.CENTER, Align.MIN))
        .moved(Location((0.0, 0.0, 1.20)))
        .moved(Location((-2.45, -2.45, 0.0)) * Rotation(0, 0, 45))
    )
    pkg_body = outer_box - cavity_cut - corner_notch
    pkg_body.label = "WS2812B_Package_Body"
    pkg_body.color = b123d_color("LED_Package_White")

    # 2. Silver 4-quadrant leadframe reflector inside cavity (Z = 1.25 .. 1.30 mm)
    ref_base = Cylinder(
        radius=1.84,
        height=0.05,
        align=(Align.CENTER, Align.CENTER, Align.MIN),
    ).moved(Location((0.0, 0.0, 1.25)))
    slot_x = Box(3.80, 0.22, 0.08, align=(Align.CENTER, Align.CENTER, Align.MIN)).moved(
        Location((0.0, 0.15, 1.24)) * Rotation(0, 0, 18)
    )
    slot_y = Box(0.22, 3.80, 0.08, align=(Align.CENTER, Align.CENTER, Align.MIN)).moved(
        Location((-0.15, 0.0, 1.24)) * Rotation(0, 0, 18)
    )
    leadframe_reflector = ref_base - slot_x - slot_y
    leadframe_reflector.label = "WS2812B_Reflector_4Quad"
    leadframe_reflector.color = b123d_color("LED_Leadframe_Silver")

    # 3. Central dark IC / RGB emitter die (0.90 x 0.90 x 0.15 mm at center, Z = 1.30 .. 1.45 mm)
    ic_die = Box(0.90, 0.90, 0.15, align=(Align.CENTER, Align.CENTER, Align.MIN)).moved(
        Location((0.0, 0.0, 1.30))
    )
    ic_die.label = "WS2812B_IC_RGB_Die"
    ic_die.color = b123d_color("LED_IC_Die_Dark")

    # 4. Translucent/pale-white diffused optical lens surface (Z = 1.45 .. 1.56 mm, Ø3.96 mm)
    lens = Cylinder(
        radius=1.98,
        height=0.11,
        align=(Align.CENTER, Align.CENTER, Align.MIN),
    ).moved(Location((0.0, 0.0, 1.45)))
    lens.label = "WS2812B_Diffused_Lens"
    lens.color = b123d_color("LED_Lens_Diffused")

    # 5. 4 gull-wing SMD metal leads (X = +-2.55 mm, Y = +-1.65 mm, X span +-2.30 to +-2.75 mm,
    #    width 0.95 mm, height Z = 0.00..0.65 mm stepped gull-wing profile)
    #    + 2 top/bottom leadframe tie-bar tabs (X = 0, Y = +-2.50 mm, size 1.60 x 0.25 x 0.35 mm)
    pin_solids = []
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            y_c = sy * 1.65
            # Upper gull-wing shoulder exiting package body (|X| in [2.30, 2.56], Z in [0.22, 0.65])
            upper_leg = Box(0.26, 0.95, 0.43, align=(Align.CENTER, Align.CENTER, Align.MIN)).moved(
                Location((sx * 2.43, y_c, 0.22))
            )
            # Lower solder foot resting on Z=0 pad (|X| in [2.42, 2.75], Z in [0.00, 0.26])
            lower_foot = Box(0.33, 0.95, 0.26, align=(Align.CENTER, Align.CENTER, Align.MIN)).moved(
                Location((sx * 2.585, y_c, 0.00))
            )
            pin_solids.append(upper_leg + lower_foot)

    for sy in (-1.0, 1.0):
        # Tie-bar tab at X=0, Y=+-2.50 mm, size 1.60 x 0.25 x 0.35 mm
        tie_tab = Box(1.60, 0.25, 0.35, align=(Align.CENTER, Align.CENTER, Align.MIN)).moved(
            Location((0.0, sy * 2.50, 0.45))
        )
        pin_solids.append(tie_tab)

    pins_comp = Compound(pin_solids, label="WS2812B_Pins_And_Tabs", color=b123d_color("Tin_Lead_Silver"))

    return {
        "LED_Package_White": pkg_body,
        "LED_Leadframe_Silver": leadframe_reflector,
        "LED_IC_Die_Dark": ic_die,
        "LED_Lens_Diffused": lens,
        "Tin_Lead_Silver": pins_comp,
    }


def export_ws2812b_component(led_parts: Dict[str, Shape]) -> Dict[str, trimesh.Trimesh]:
    """Export WS2812B_5050.{step,glb,stl} and return per-material tessellated Trimesh dict."""
    COMPONENTS_DIR.mkdir(parents=True, exist_ok=True)
    children = []
    led_meshes: Dict[str, trimesh.Trimesh] = {}

    for mat_name, shape in led_parts.items():
        c_part = Compound([shape], label=shape.label or mat_name, color=b123d_color(mat_name))
        children.append(c_part)
        tm = shape_to_trimesh(shape, tol=0.025, angular_tol=0.18)
        apply_pbr_material(tm, mat_name)
        led_meshes[mat_name] = tm

    led_compound = Compound(children=children, label="WS2812B_5050")
    export_step(led_compound, str(COMPONENTS_DIR / "WS2812B_5050.step"))

    sc = trimesh.Scene()
    for mat_name, tm in led_meshes.items():
        sc.add_geometry(tm, node_name=mat_name, geom_name=mat_name)
    sc.export(str(COMPONENTS_DIR / "WS2812B_5050.glb"))

    merged_stl = trimesh.util.concatenate(list(led_meshes.values()))
    merged_stl.export(str(COMPONENTS_DIR / "WS2812B_5050.stl"))
    return led_meshes


# ---------------------------------------------------------------------------
# 4. Component 2: 3-Pin Horizontal SMD Wafer Header (Header_3P_SMD_Horiz)
# ---------------------------------------------------------------------------
def build_header_3p_smd_parts() -> Dict[str, Shape]:
    """
    Construct the 3-Pin Horizontal SMD Shrouded Wafer Header in local coordinates:
    - Centered at housing XY center (0, 0), mounting plane at Z = 0, extending to Z = +3.50 mm.
    - Ivory/cream shrouded housing: 8.80 mm wide (X) x 7.38 mm deep (Y) x 3.50 mm high (Z).
    - Recessed mating cavity opening toward +Y (Y = +3.69 mm).
    - Top U-shaped slot cutouts in the housing roof as seen in media_1793184097467_a4565198.jpg.
    - 3 metal signal/power gull-wing pins at 2.50 mm pitch (X = -2.50, 0.00, +2.50 mm) exiting
      the rear (-Y) of the housing onto the PCB pads (Y in [-6.80, -3.69] mm).
    - 2 side mechanical anchor tabs at X = +-5.50 mm, Y = +1.52 mm.
    """
    # 1. Shrouded plastic housing (8.80 x 7.38 x 3.50 mm)
    outer_housing = Box(8.80, 7.38, 3.50, align=(Align.CENTER, Align.CENTER, Align.MIN))

    # Recessed mating cavity opening toward +Y (from Y = -1.70 to +3.75 mm, X in [-3.45, +3.45], Z in [0.65, 2.85])
    mating_cavity = Box(6.90, 5.45, 2.20, align=(Align.CENTER, Align.MIN, Align.MIN)).moved(
        Location((0.0, -1.70, 0.65))
    )

    # Top U-shaped slot cutouts in the housing roof (as visible in rear PCB photo)
    roof_slot_left = Box(0.95, 4.60, 0.85, align=(Align.CENTER, Align.MIN, Align.MIN)).moved(
        Location((-1.55, -0.85, 2.75))
    )
    roof_slot_right = Box(0.95, 4.60, 0.85, align=(Align.CENTER, Align.MIN, Align.MIN)).moved(
        Location((1.55, -0.85, 2.75))
    )

    # Rear corner step reliefs matching the stepped rear silhouette in media_1793184097467_a4565198.jpg
    rear_notch_l = Box(0.85, 1.85, 3.60, align=(Align.MIN, Align.MIN, Align.MIN)).moved(
        Location((-4.45, -3.72, -0.05))
    )
    rear_notch_r = Box(0.85, 1.85, 3.60, align=(Align.MAX, Align.MIN, Align.MIN)).moved(
        Location((4.45, -3.72, -0.05))
    )

    housing = outer_housing - mating_cavity - roof_slot_left - roof_slot_right - rear_notch_l - rear_notch_r
    housing.label = "Header_3P_Shrouded_Housing"
    housing.color = b123d_color("Header_Housing_Ivory")

    # 2. 3 signal/power gull-wing pins at X = -2.50, 0.00, +2.50 mm + 2 side anchor tabs at X = +-5.50 mm
    metal_solids = []
    for px in (-2.50, 0.00, 2.50):
        # Mating pin post inside shroud cavity (Y in [-2.40, +2.50] mm, Z in [1.43, 2.07] mm)
        mating_post = Box(0.64, 4.90, 0.64, align=(Align.CENTER, Align.MIN, Align.MIN)).moved(
            Location((px, -2.40, 1.43))
        )
        # Rear vertical gull-wing knee exiting back wall (Y in [-4.35, -3.50] mm, Z in [0.00, 2.07] mm)
        rear_knee = Box(0.85, 0.85, 2.07, align=(Align.CENTER, Align.MIN, Align.MIN)).moved(
            Location((px, -4.35, 0.00))
        )
        # Horizontal SMD solder tail resting on Z=0 pad (Y in [-6.85, -3.70] mm, Z in [0.00, 0.35] mm)
        solder_tail = Box(0.95, 3.15, 0.35, align=(Align.CENTER, Align.MIN, Align.MIN)).moved(
            Location((px, -6.85, 0.00))
        )
        metal_solids.append(mating_post + rear_knee + solder_tail)

    # 2 side mechanical anchor tabs centered at X = +-5.50 mm, Y = +1.52 mm
    for sx in (-1.0, 1.0):
        # Horizontal solder pad foot (|X| in [4.30, 6.60] mm -> centered at +-5.45..5.50 mm, Y in [-0.48, +3.52] mm)
        tab_foot = Box(2.30, 4.00, 0.35, align=(Align.CENTER, Align.CENTER, Align.MIN)).moved(
            Location((sx * 5.45, 1.52, 0.00))
        )
        # Vertical side anchor flange locking into housing side wall
        tab_flange = Box(0.45, 3.10, 2.15, align=(Align.CENTER, Align.CENTER, Align.MIN)).moved(
            Location((sx * 4.42, 1.52, 0.00))
        )
        metal_solids.append(tab_foot + tab_flange)

    pins_and_tabs = Compound(
        metal_solids,
        label="Header_3P_Pins_And_Anchor_Tabs",
        color=b123d_color("Header_Pin_BrassTin"),
    )

    return {
        "Header_Housing_Ivory": housing,
        "Header_Pin_BrassTin": pins_and_tabs,
    }


def export_header_3p_component(header_parts: Dict[str, Shape]) -> Dict[str, trimesh.Trimesh]:
    """Export Header_3P_SMD_Horiz.{step,glb,stl} and return per-material tessellated Trimesh dict."""
    COMPONENTS_DIR.mkdir(parents=True, exist_ok=True)
    children = []
    header_meshes: Dict[str, trimesh.Trimesh] = {}

    for mat_name, shape in header_parts.items():
        c_part = Compound([shape], label=shape.label or mat_name, color=b123d_color(mat_name))
        children.append(c_part)
        tm = shape_to_trimesh(shape, tol=0.025, angular_tol=0.18)
        apply_pbr_material(tm, mat_name)
        header_meshes[mat_name] = tm

    header_compound = Compound(children=children, label="Header_3P_SMD_Horiz")
    export_step(header_compound, str(COMPONENTS_DIR / "Header_3P_SMD_Horiz.step"))

    sc = trimesh.Scene()
    for mat_name, tm in header_meshes.items():
        sc.add_geometry(tm, node_name=mat_name, geom_name=mat_name)
    sc.export(str(COMPONENTS_DIR / "Header_3P_SMD_Horiz.glb"))

    merged_stl = trimesh.util.concatenate(list(header_meshes.values()))
    merged_stl.export(str(COMPONENTS_DIR / "Header_3P_SMD_Horiz.stl"))
    return header_meshes


# ---------------------------------------------------------------------------
# 5. Full Assembly Builder (LED_Matrix_16x16_115x115mm)
# ---------------------------------------------------------------------------
def build_full_assembly(
    spec: dict,
    led_parts: Dict[str, Shape],
    led_meshes: Dict[str, trimesh.Trimesh],
    header_parts: Dict[str, Shape],
    header_meshes: Dict[str, trimesh.Trimesh],
) -> Tuple[Compound, Dict[str, trimesh.Trimesh], dict]:
    """
    Build the complete 16DX16D-256LED-115X115MM full-assembly in both B-Rep (Compound)
    and multi-material Trimesh dictionary.
    """
    cad_spec = spec["cad_3d_specification"]
    pcb_spec = cad_spec["pcb_substrate"]
    front_spec = cad_spec["front_features_3d"]
    rear_spec = cad_spec["rear_features_3d"]

    # -----------------------------------------------------------------------
    # A. Matte-Black FR-4 PCB Substrate (115.0 x 115.0 x 1.60 mm, Z in [-1.60, 0.00])
    #    with 4 corner Ø3.00 mm holes, 2 top Ø1.50 mm alignment holes, and 64 Ø0.45 mm through-vias
    # -----------------------------------------------------------------------
    pcb_box = Box(115.0, 115.0, 1.60, align=(Align.CENTER, Align.CENTER, Align.MAX))
    drill_cylinders = []

    # 4 corner Ø3.00 mm mounting holes
    for mh in pcb_spec["corner_mounting_holes_3d_mm"]:
        cx, cy = mh["center_xy_mm"]
        drill_cylinders.append(
            Cylinder(radius=mh["diameter_mm"] / 2.0, height=2.0, align=(Align.CENTER, Align.CENTER, Align.CENTER))
            .moved(Location((cx, cy, -0.80)))
        )

    # 2 top Ø1.50 mm alignment through-holes
    for ah in pcb_spec["top_alignment_holes_3d_mm"]:
        cx, cy = ah["center_xy_mm"]
        drill_cylinders.append(
            Cylinder(radius=ah["diameter_mm"] / 2.0, height=2.0, align=(Align.CENTER, Align.CENTER, Align.CENTER))
            .moved(Location((cx, cy, -0.80)))
        )

    # 64 through-vias (Ø0.45 mm drill) + annular rings (Ø0.80 mm OD, Ø0.45 mm ID)
    via_coords_xy: List[Tuple[float, float]] = []
    for pair in pcb_spec["through_vias_64"]["left_rear_column_pairs_3d"]:
        via_coords_xy.append(tuple(pair["via_a_3d_mm"]))
        via_coords_xy.append(tuple(pair["via_b_3d_mm"]))
    for pair in pcb_spec["through_vias_64"]["center_rear_column_pairs_3d"]:
        via_coords_xy.append(tuple(pair["via_a_3d_mm"]))
        via_coords_xy.append(tuple(pair["via_b_3d_mm"]))

    via_r = pcb_spec["through_vias_64"]["drill_diameter_mm"] / 2.0
    for vx, vy in via_coords_xy:
        drill_cylinders.append(
            Cylinder(radius=via_r, height=2.0, align=(Align.CENTER, Align.CENTER, Align.CENTER))
            .moved(Location((vx, vy, -0.80)))
        )

    pcb_solid = pcb_box - drill_cylinders
    pcb_solid.label = "FR4_PCB_115x115x1.6mm"
    pcb_solid.color = b123d_color("PCB_Substrate")
    pcb_mesh = shape_to_trimesh(pcb_solid, tol=0.04, angular_tol=0.18)
    apply_pbr_material(pcb_mesh, "PCB_Substrate")

    # -----------------------------------------------------------------------
    # B. Gold ENIG Pads, Fiducials & Via Annular Rings (Front Z=0 & Rear Z=-1.60)
    # -----------------------------------------------------------------------
    gold_shapes: List[Shape] = []
    gold_meshes: List[trimesh.Trimesh] = []

    # 1. 1,024 Front LED SMD Pads (4 pads per LED x 256 LEDs)
    led_grid_coords = front_spec["led_grid_centers_xy_mm"]
    led_xy_centers: List[Tuple[float, float]] = [
        (x_c, y_c) for y_c in reversed(led_grid_coords) for x_c in led_grid_coords
    ]

    # Build a 4-pad local template for one LED at Z in [0.00, +0.035] mm
    single_pad_box = Box(0.85, 1.10, 0.035, align=(Align.CENTER, Align.CENTER, Align.MIN))
    led_4pads_shapes = [
        single_pad_box.moved(Location((sx * 2.58, sy * 1.65, 0.00)))
        for sx in (-1.0, 1.0)
        for sy in (-1.0, 1.0)
    ]
    led_4pads_comp = Compound(led_4pads_shapes)
    led_4pads_mesh = shape_to_trimesh(led_4pads_comp, tol=0.05)

    for lx, ly in led_xy_centers:
        loc = Location((lx, ly, 0.0))
        for p_sh in led_4pads_shapes:
            gold_shapes.append(p_sh.moved(loc))
    gold_meshes.append(instance_mesh_xy(led_4pads_mesh, led_xy_centers))

    # 2. Front Copper Fiducials (3 circular gold markers at Z in [0.00, +0.035] mm)
    for fid in front_spec["fiducials_3d_mm"]:
        fx, fy = fid["center_xy_mm"]
        fr = fid["diameter_mm"] / 2.0
        f_cyl = Cylinder(radius=fr, height=0.035, align=(Align.CENTER, Align.CENTER, Align.MIN)).moved(
            Location((fx, fy, 0.00))
        )
        gold_shapes.append(f_cyl)
        gold_meshes.append(shape_to_trimesh(f_cyl, tol=0.02))

    # 3. 64 Through-Via Annular Rings on Front (Z=0) and Rear (Z=-1.60)
    via_ring_proto = (
        Cylinder(radius=0.40, height=1.64, align=(Align.CENTER, Align.CENTER, Align.CENTER))
        - Cylinder(radius=0.225, height=1.70, align=(Align.CENTER, Align.CENTER, Align.CENTER))
    ).moved(Location((0.0, 0.0, -0.80)))
    via_ring_mesh_proto = shape_to_trimesh(via_ring_proto, tol=0.03)
    for vx, vy in via_coords_xy:
        gold_shapes.append(via_ring_proto.moved(Location((vx, vy, 0.0))))
    gold_meshes.append(instance_mesh_xy(via_ring_mesh_proto, via_coords_xy))

    # 4. Rear Gold SMD Pads at Z in [-1.635, -1.60] mm:
    #    - 5 pads for J_IN (+ - DI + 2 mech tabs)
    #    - 5 pads for J_OUT (DO - + + 2 mech tabs)
    #    - 3 top-right (rear) edge pads (+ - IN)
    #    - 3 bottom-left (rear) edge pads (DO - +)
    #    - 2 center power injection pads (+ -)
    rear_rect_pads = (
        rear_spec["j_in_header_upper_right_rear"]["signal_pads_3d_mm"]
        + rear_spec["j_in_header_upper_right_rear"]["mechanical_pads_3d_mm"]
        + rear_spec["j_out_header_lower_left_rear"]["signal_pads_3d_mm"]
        + rear_spec["j_out_header_lower_left_rear"]["mechanical_pads_3d_mm"]
        + rear_spec["top_right_rear_edge_pads_in_3d_mm"]
        + rear_spec["bottom_left_rear_edge_pads_out_3d_mm"]
        + rear_spec["center_power_pads_3d_mm"]
    )
    for rpad in rear_rect_pads:
        px, py = rpad["center_xy_mm"]
        sx, sy = rpad["size_xy_mm"]
        p_box = Box(sx, sy, 0.035, align=(Align.CENTER, Align.CENTER, Align.MAX)).moved(
            Location((px, py, -1.60))
        )
        gold_shapes.append(p_box)
        gold_meshes.append(shape_to_trimesh(p_box, tol=0.03))

    # 5. Rear Fiducial Dot at (+47.17, +55.86), Ø1.00 mm
    rfid = rear_spec["rear_fiducial_3d_mm"]
    rf_cyl = Cylinder(
        radius=rfid["diameter_mm"] / 2.0,
        height=0.035,
        align=(Align.CENTER, Align.CENTER, Align.MAX),
    ).moved(Location((rfid["center_xy_mm"][0], rfid["center_xy_mm"][1], -1.60)))
    gold_shapes.append(rf_cyl)
    gold_meshes.append(shape_to_trimesh(rf_cyl, tol=0.02))

    gold_compound = Compound(gold_shapes, label="Gold_ENIG_Pads_Fiducials_Vias", color=b123d_color("Gold_ENIG"))
    gold_merged_mesh = trimesh.util.concatenate(gold_meshes)
    apply_pbr_material(gold_merged_mesh, "Gold_ENIG")

    # -----------------------------------------------------------------------
    # C. Front & Rear White Silkscreen Legends + Rear Connector Outline Contours
    # -----------------------------------------------------------------------
    silk_shapes: List[Shape] = []

    # 1. Front top silkscreen: "16DX16D-256LED-115X115MM" at (0.0, +55.55, 0.00)
    front_title = extrude(
        Text("16DX16D-256LED-115X115MM", font_size=1.85, align=(Align.CENTER, Align.CENTER)),
        amount=0.025,
    ).moved(Location((0.0, 55.55, 0.00)))
    silk_shapes.extend(front_title.solids())

    # Helper to place rear silkscreen text at (X_3d, Y_3d, Z=-1.60) rotated by Ry=180 deg
    # so it reads left-to-right when viewing the Rear PCB face from -Z!
    def add_rear_text(txt: str, x_3d: float, y_3d: float, font_size: float = 2.05) -> None:
        t_sol = extrude(
            Text(txt, font_size=font_size, align=(Align.CENTER, Align.CENTER)),
            amount=0.025,
        ).moved(Location((x_3d, y_3d, -1.60)) * Rotation(0, 180, 0))
        silk_shapes.extend(t_sol.solids())

    # 2. Rear silkscreen legends:
    #    - Upper-right header J_IN ("+ - DI" below pads at Y_3d = +34.2 mm)
    add_rear_text("+", -29.01, 34.20, 2.1)
    add_rear_text("-", -31.55, 34.20, 2.1)
    add_rear_text("DI", -34.10, 34.20, 1.95)

    #    - Top-right edge pads ("+ - IN" below pads at Y_3d = +52.4 mm)
    add_rear_text("+", -45.17, 52.40, 2.1)
    add_rear_text("-", -47.34, 52.40, 2.1)
    add_rear_text("IN", -49.50, 52.40, 1.95)

    #    - Lower-left header J_OUT ("DO - +" above pads at Y_3d = -32.4 mm)
    add_rear_text("DO", 39.09, -32.40, 1.95)
    add_rear_text("-", 36.54, -32.40, 2.1)
    add_rear_text("+", 34.12, -32.40, 2.1)

    #    - Bottom-left edge pads ("DO - +" above pads at Y_3d = -52.2 mm)
    add_rear_text("DO", 49.53, -52.20, 1.95)
    add_rear_text("-", 47.49, -52.20, 2.1)
    add_rear_text("+", 45.20, -52.20, 2.1)

    #    - Center power injection pads ("+ -" below pads at Y_3d = +15.1 mm)
    add_rear_text("+", -2.41, 15.10, 2.0)
    add_rear_text("-", -6.73, 15.10, 2.0)

    #    - White silkscreen courtyard/outline bars around J_IN and J_OUT on rear PCB
    for hx, hy, sy_dir in [(-31.55, 43.14, 1.0), (36.67, -41.10, -1.0)]:
        # Horizontal silkscreen line between housing and signal pads
        silk_shapes.append(
            Box(9.20, 0.22, 0.025, align=(Align.CENTER, Align.CENTER, Align.MAX)).moved(
                Location((hx, hy - sy_dir * 3.85, -1.60))
            )
        )
        # Side L-bracket silkscreen ticks around housing
        for sx in (-1.0, 1.0):
            silk_shapes.append(
                Box(0.22, 3.20, 0.025, align=(Align.CENTER, Align.CENTER, Align.MAX)).moved(
                    Location((hx + sx * 4.55, hy - sy_dir * 2.25, -1.60))
                )
            )

    silk_compound = Compound(silk_shapes, label="Silkscreen_Front_And_Rear", color=b123d_color("Silkscreen_White"))
    silk_mesh = trimesh.util.concatenate([shape_to_trimesh(s, tol=0.03) for s in silk_shapes])
    apply_pbr_material(silk_mesh, "Silkscreen_White")

    # -----------------------------------------------------------------------
    # D. 256 x WS2812B 5050 RGB LEDs on Front Face (16x16 Grid, Z in [0.00, +1.60] mm)
    # -----------------------------------------------------------------------
    led_compounds_by_mat: Dict[str, Compound] = {}
    led_meshes_by_mat: Dict[str, trimesh.Trimesh] = {}

    for mat_name, part_shape in led_parts.items():
        moved_shapes = []
        sub_solids = part_shape.solids()
        for lx, ly in led_xy_centers:
            loc = Location((lx, ly, 0.00))
            for s in sub_solids:
                moved_shapes.append(s.moved(loc))
        led_compounds_by_mat[mat_name] = Compound(
            moved_shapes,
            label=f"LEDs_256_{mat_name}",
            color=b123d_color(mat_name),
        )
        inst_tm = instance_mesh_xy(led_meshes[mat_name], led_xy_centers)
        apply_pbr_material(inst_tm, mat_name)
        led_meshes_by_mat[mat_name] = inst_tm

    # -----------------------------------------------------------------------
    # E. 2 x Rear 3-Pin Horizontal SMD Headers (J_IN and J_OUT, Z in [-5.10, -1.60] mm)
    # -----------------------------------------------------------------------
    # J_IN at (-31.55, +43.14, -1.60) rotated by Ry=180 deg (opening faces +Y_3d)
    # J_OUT at (+36.67, -41.10, -1.60) rotated by Rx=180 deg (opening faces -Y_3d)
    j_in_loc = Location((-31.55, 43.14, -1.60)) * Rotation(0, 180, 0)
    j_out_loc = Location((36.67, -41.10, -1.60)) * Rotation(180, 0, 0)

    header_compounds_by_mat: Dict[str, Compound] = {}
    header_meshes_by_mat: Dict[str, trimesh.Trimesh] = {}

    for mat_name, h_shape in header_parts.items():
        h_solids = h_shape.solids()
        placed_solids = [s.moved(j_in_loc) for s in h_solids] + [s.moved(j_out_loc) for s in h_solids]
        header_compounds_by_mat[mat_name] = Compound(
            placed_solids,
            label=f"Rear_Headers_2x_{mat_name}",
            color=b123d_color(mat_name),
        )
        m_in = transform_mesh(header_meshes[mat_name], (-31.55, 43.14, -1.60), rx_deg=0.0, ry_deg=180.0, rz_deg=0.0)
        m_out = transform_mesh(header_meshes[mat_name], (36.67, -41.10, -1.60), rx_deg=180.0, ry_deg=0.0, rz_deg=0.0)
        comb_m = trimesh.util.concatenate([m_in, m_out])
        apply_pbr_material(comb_m, mat_name)
        header_meshes_by_mat[mat_name] = comb_m

    # -----------------------------------------------------------------------
    # F. Assemble Top-Level STEP Compound & Multi-Material Mesh Dictionary
    # -----------------------------------------------------------------------
    pcb_comp = Compound([pcb_solid], label="PCB_Substrate_FR4_Black", color=b123d_color("PCB_Substrate"))

    all_step_children = [
        pcb_comp,
        gold_compound,
        silk_compound,
        led_compounds_by_mat["LED_Package_White"],
        led_compounds_by_mat["LED_Leadframe_Silver"],
        led_compounds_by_mat["LED_IC_Die_Dark"],
        led_compounds_by_mat["LED_Lens_Diffused"],
        led_compounds_by_mat["Tin_Lead_Silver"],
        header_compounds_by_mat["Header_Housing_Ivory"],
        header_compounds_by_mat["Header_Pin_BrassTin"],
    ]
    full_step_assembly = Compound(children=all_step_children, label="LED_Matrix_16x16_115x115mm")

    full_material_meshes: Dict[str, trimesh.Trimesh] = {
        "PCB_Substrate": pcb_mesh,
        "Gold_ENIG": gold_merged_mesh,
        "Silkscreen_White": silk_mesh,
        "LED_Package_White": led_meshes_by_mat["LED_Package_White"],
        "LED_Leadframe_Silver": led_meshes_by_mat["LED_Leadframe_Silver"],
        "LED_IC_Die_Dark": led_meshes_by_mat["LED_IC_Die_Dark"],
        "LED_Lens_Diffused": led_meshes_by_mat["LED_Lens_Diffused"],
        "Tin_Lead_Silver": led_meshes_by_mat["Tin_Lead_Silver"],
        "Header_Housing_Ivory": header_meshes_by_mat["Header_Housing_Ivory"],
        "Header_Pin_BrassTin": header_meshes_by_mat["Header_Pin_BrassTin"],
    }

    stats = {
        "led_count": len(led_xy_centers),
        "led_smd_pads_front": len(led_xy_centers) * 4,
        "corner_mounting_holes": len(pcb_spec["corner_mounting_holes_3d_mm"]),
        "top_alignment_holes": len(pcb_spec["top_alignment_holes_3d_mm"]),
        "through_vias": len(via_coords_xy),
        "front_fiducials": len(front_spec["fiducials_3d_mm"]),
        "rear_fiducials": 1,
        "rear_smd_headers": 2,
        "rear_smd_pads_total": len(rear_rect_pads),
    }

    return full_step_assembly, full_material_meshes, stats


def export_full_assembly_formats(
    full_step_assembly: Compound,
    full_material_meshes: Dict[str, trimesh.Trimesh],
) -> Dict[str, Path]:
    """Export full assembly to .step, .glb, .stl, .3mf, and .obj + .mtl."""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    base_name = "LED_Matrix_16x16_115x115mm"
    paths = {
        "step": OUTPUT_DIR / f"{base_name}.step",
        "glb": OUTPUT_DIR / f"{base_name}.glb",
        "stl": OUTPUT_DIR / f"{base_name}.stl",
        "3mf": OUTPUT_DIR / f"{base_name}.3mf",
        "obj": OUTPUT_DIR / f"{base_name}.obj",
        "mtl": OUTPUT_DIR / f"{base_name}.mtl",
    }

    # 1. OpenCASCADE STEP AP214
    export_step(full_step_assembly, str(paths["step"]))

    # 2. Multi-material glTF 2.0 Binary (.glb) & 3MF (.3mf)
    pbr_scene = trimesh.Scene()
    for mat_name, tm in full_material_meshes.items():
        pbr_scene.add_geometry(tm, node_name=mat_name, geom_name=mat_name)
    pbr_scene.export(str(paths["glb"]))
    pbr_scene.export(str(paths["3mf"]))

    # 3. Binary STL (.stl)
    merged_mesh = trimesh.util.concatenate(list(full_material_meshes.values()))
    merged_mesh.export(str(paths["stl"]))

    # 4. Wavefront OBJ + MTL (.obj + .mtl)
    obj_scene = make_obj_scene(full_material_meshes)
    obj_text, tex_dict = export_obj(
        obj_scene,
        include_normals=True,
        include_color=True,
        include_texture=True,
        return_texture=True,
        write_texture=False,
        mtl_name=paths["mtl"].name,
    )
    with open(paths["obj"], "w", encoding="utf-8") as f:
        f.write(obj_text)
    if paths["mtl"].name in tex_dict:
        with open(paths["mtl"], "wb") as f:
            f.write(tex_dict[paths["mtl"].name])

    return paths


# ---------------------------------------------------------------------------
# 6. High-Resolution Multi-View Technical CAD Sheet Renderer
# ---------------------------------------------------------------------------
def project_mesh_2d(
    material_meshes: Dict[str, trimesh.Trimesh],
    rot_matrix_3x3: np.ndarray,
    light_dir: np.ndarray = np.array([0.35, 0.45, 0.82]),
    max_faces_per_mat: int = 120000,
    view_side: str = "front",
) -> Tuple[np.ndarray, np.ndarray]:
    """
    Project a dictionary of material meshes onto 2D image coordinates using topological
    board-side layering + painter's depth sorting with directional Lambertian + specular shading.
    view_side: 'front' (+Z side visible), 'rear' (-Z side visible), or 'edge' (side profile).
    """
    light_dir = light_dir / np.linalg.norm(light_dir)
    all_tris_2d = []
    all_sort_keys = []
    all_colors = []

    for mat_name, tm in material_meshes.items():
        v_world = tm.vertices
        f = tm.faces
        if len(f) == 0:
            continue

        tris_world = v_world[f]
        z_mean_world = tris_world[:, :, 2].mean(axis=1)

        # Filter occluded side of the opaque 115x115 mm PCB for front/rear views
        if view_side == "rear":
            # In Rear views (-Z), front LED packages and front-only pads/silkscreen (Z > -0.05)
            # are completely behind the opaque 115x115 mm FR-4 substrate.
            if mat_name in (
                "LED_Package_White",
                "LED_Leadframe_Silver",
                "LED_IC_Die_Dark",
                "LED_Lens_Diffused",
                "Tin_Lead_Silver",
            ):
                continue
            if mat_name in ("Gold_ENIG", "Silkscreen_White"):
                rear_mask = z_mean_world <= -0.75
                if not np.any(rear_mask):
                    continue
                tris_world = tris_world[rear_mask]
                z_mean_world = z_mean_world[rear_mask]
        elif view_side == "front":
            # In Front views (+Z), rear headers and rear-only pads/silkscreen (Z < -1.55)
            # are completely behind the opaque 115x115 mm FR-4 substrate.
            if mat_name in ("Header_Housing_Ivory", "Header_Pin_BrassTin"):
                continue
            if mat_name in ("Gold_ENIG", "Silkscreen_White"):
                front_mask = z_mean_world >= -0.85
                if not np.any(front_mask):
                    continue
                tris_world = tris_world[front_mask]
                z_mean_world = z_mean_world[front_mask]

        tris = np.einsum("nij,kj->nik", tris_world, rot_matrix_3x3)

        # Compute face normals in view space
        e1 = tris[:, 1] - tris[:, 0]
        e2 = tris[:, 2] - tris[:, 0]
        normals = np.cross(e1, e2)
        norms = np.linalg.norm(normals, axis=1, keepdims=True)
        norms[norms == 0] = 1.0
        normals = normals / norms

        # Back-face culling for crisp solid rendering
        front_mask = normals[:, 2] >= -0.05
        if np.any(front_mask):
            tris = tris[front_mask]
            normals = normals[front_mask]

        if len(tris) > max_faces_per_mat:
            step = max(1, len(tris) // max_faces_per_mat)
            tris = tris[::step]
            normals = normals[::step]

        base_rgb = np.array(MATERIALS[mat_name]["rgb"], dtype=np.float64)
        metallic = MATERIALS[mat_name]["metallic"]

        ndotl = np.clip(np.abs(normals @ light_dir), 0.0, 1.0)
        half_vec = light_dir + np.array([0.0, 0.0, 1.0])
        half_vec /= np.linalg.norm(half_vec)
        spec = np.power(np.clip(normals @ half_vec, 0.0, 1.0), 18.0) * (0.18 + 0.35 * metallic)

        shade = 0.40 + 0.56 * ndotl
        rgb = np.clip(base_rgb[None, :] * shade[:, None] + spec[:, None], 0.0, 1.0)
        rgba = np.ones((len(rgb), 4), dtype=np.float64)
        rgba[:, :3] = rgb

        depths = tris[:, :, 2].mean(axis=1)

        # Topological layer priority prevents large un-subdivided PCB triangles from
        # overlapping surface pads/silkscreen/components at oblique isometric angles
        if view_side in ("front", "rear"):
            if mat_name == "PCB_Substrate":
                layer_offset = -1000.0
            elif mat_name in ("Gold_ENIG", "Silkscreen_White"):
                layer_offset = 0.0
            elif mat_name in ("Tin_Lead_Silver", "Header_Pin_BrassTin"):
                layer_offset = 500.0
            else:
                layer_offset = 1000.0
                if mat_name == "LED_Leadframe_Silver":
                    depths = depths + 0.05
                elif mat_name == "LED_IC_Die_Dark":
                    depths = depths + 0.10
                elif mat_name == "LED_Lens_Diffused":
                    depths = depths + 0.12
        else:
            layer_offset = 0.0
            if mat_name == "LED_Leadframe_Silver":
                depths = depths + 0.05
            elif mat_name == "LED_IC_Die_Dark":
                depths = depths + 0.10
            elif mat_name == "LED_Lens_Diffused":
                depths = depths + 0.12

        all_tris_2d.append(tris[:, :, :2])
        all_sort_keys.append(depths + layer_offset)
        all_colors.append(rgba)

    polys_2d = np.concatenate(all_tris_2d, axis=0)
    keys_all = np.concatenate(all_sort_keys, axis=0)
    colors_all = np.concatenate(all_colors, axis=0)

    order = np.argsort(keys_all)
    return polys_2d[order], colors_all[order]


def draw_projected_view(
    ax: plt.Axes,
    material_meshes: Dict[str, trimesh.Trimesh],
    rot_matrix_3x3: np.ndarray,
    title: str,
    xlim: Tuple[float, float],
    ylim: Tuple[float, float],
    view_side: str = "front",
) -> None:
    polys_2d, colors_all = project_mesh_2d(material_meshes, rot_matrix_3x3, view_side=view_side)
    coll = PolyCollection(
        polys_2d,
        facecolors=colors_all,
        edgecolors="none",
        antialiased=False,
    )
    ax.add_collection(coll)
    ax.set_xlim(*xlim)
    ax.set_ylim(*ylim)
    ax.set_aspect("equal")
    ax.set_facecolor("#0f141c")
    ax.set_title(title, fontsize=10.5, fontweight="bold", color="#f0f4f8", pad=8)
    ax.tick_params(colors="#9aa5b1", labelsize=8)
    for spine in ax.spines.values():
        spine.set_color("#2d3748")


def render_multiview_sheet(
    full_material_meshes: Dict[str, trimesh.Trimesh],
    led_meshes: Dict[str, trimesh.Trimesh],
    header_meshes: Dict[str, trimesh.Trimesh],
    out_path: Path,
) -> None:
    """Render a 6-panel high-resolution engineering multi-view sheet from the generated 3D meshes."""
    fig = plt.figure(figsize=(21, 14), dpi=180, facecolor="#0b0f17")
    fig.suptitle(
        "16DX16D-256LED-115X115MM — 3D Parametric CAD & Photogrammetry Engineering Sheet (Units: mm)",
        fontsize=15,
        fontweight="bold",
        color="#f8fafc",
        y=0.975,
    )

    gs = fig.add_gridspec(2, 3, left=0.04, right=0.97, bottom=0.05, top=0.92, wspace=0.17, hspace=0.22)

    # 1. Front View (+Z orthographic: +X_3d Right, +Y_3d Up)
    ax_front = fig.add_subplot(gs[0, 0])
    rot_front = np.eye(3)
    draw_projected_view(
        ax_front,
        full_material_meshes,
        rot_front,
        "1. FRONT ORTHOGRAPHIC VIEW (+Z, 256× WS2812B 5050 Grid)",
        (-69, 69),
        (-69, 69),
        view_side="front",
    )
    ax_front.set_xlabel("X_3d (mm) [+X Right]", color="#cbd5e1", fontsize=8.5)
    ax_front.set_ylabel("Y_3d (mm) [+Y Up]", color="#cbd5e1", fontsize=8.5)
    ax_front.annotate(
        "",
        xy=(57.5, -63.0),
        xytext=(-57.5, -63.0),
        arrowprops=dict(arrowstyle="<->", color="#38bdf8", lw=1.4),
    )
    ax_front.text(
        0,
        -66.5,
        "115.00 mm PCB Span | 16×16 Grid @ 6.80 mm Pitch (102.00 mm C-C)",
        color="#38bdf8",
        fontsize=7.8,
        ha="center",
    )
    ax_front.annotate(
        "4× Ø3.00 Mount\n(±55.25, ±55.25)",
        xy=(-55.25, 55.25),
        xytext=(-67.5, 61.5),
        color="#fbbf24",
        fontsize=7.2,
        arrowprops=dict(arrowstyle="->", color="#fbbf24", lw=1.0),
    )
    ax_front.annotate(
        "Align Ø1.50\n(-31.26, +55.35)",
        xy=(-31.26, 55.35),
        xytext=(-26.0, 61.5),
        color="#34d399",
        fontsize=7.2,
        arrowprops=dict(arrowstyle="->", color="#34d399", lw=1.0),
    )
    ax_front.annotate(
        "Align Ø1.50\n(+43.64, +55.71)",
        xy=(43.64, 55.71),
        xytext=(18.0, 61.5),
        color="#34d399",
        fontsize=7.2,
        arrowprops=dict(arrowstyle="->", color="#34d399", lw=1.0),
    )

    # 2. Rear View (-Z orthographic: rotated 180 deg around Y so X_rear = -X_3d is Right, +Y_3d is Up)
    ax_rear = fig.add_subplot(gs[0, 1])
    rot_rear = trimesh.transformations.rotation_matrix(math.radians(180.0), [0, 1, 0])[:3, :3]
    draw_projected_view(
        ax_rear,
        full_material_meshes,
        rot_rear,
        "2. REAR ORTHOGRAPHIC VIEW (-Z, Dual JST Headers, Pads & 64 Vias)",
        (-69, 69),
        (-69, 69),
        view_side="rear",
    )
    ax_rear.set_xlabel("-X_3d (mm) [Rear View Left → Right]", color="#cbd5e1", fontsize=8.5)
    ax_rear.set_ylabel("Y_3d (mm) [+Y Up]", color="#cbd5e1", fontsize=8.5)
    ax_rear.annotate(
        "J_IN (+ - DI)\nX_3d=-31.55, Y_3d=+43.14",
        xy=(31.55, 43.14),
        xytext=(10.0, 24.0),
        color="#fbbf24",
        fontsize=7.5,
        arrowprops=dict(arrowstyle="->", color="#fbbf24", lw=1.1),
    )
    ax_rear.annotate(
        "Edge Pads (+ - IN)\nX_3d=-47.34, Y_3d=+55.5",
        xy=(47.34, 55.5),
        xytext=(16.0, 62.0),
        color="#38bdf8",
        fontsize=7.5,
        arrowprops=dict(arrowstyle="->", color="#38bdf8", lw=1.0),
    )
    ax_rear.annotate(
        "J_OUT (DO - +)\nX_3d=+36.67, Y_3d=-41.10",
        xy=(-36.67, -41.10),
        xytext=(-18.0, -25.0),
        color="#fbbf24",
        fontsize=7.5,
        arrowprops=dict(arrowstyle="->", color="#fbbf24", lw=1.1),
    )
    ax_rear.annotate(
        "Edge Pads (DO - +)\nX_3d=+47.49, Y_3d=-55.6",
        xy=(-47.49, -55.6),
        xytext=(-65.0, -64.5),
        color="#38bdf8",
        fontsize=7.5,
        arrowprops=dict(arrowstyle="->", color="#38bdf8", lw=1.0),
    )
    ax_rear.annotate(
        "Center Power (+ -)\nX_3d=-2.41/-6.73, Y_3d=+18.45",
        xy=(4.5, 18.45),
        xytext=(-42.0, 18.0),
        color="#f472b6",
        fontsize=7.5,
        arrowprops=dict(arrowstyle="->", color="#f472b6", lw=1.0),
    )

    # 3. Isometric Front View
    ax_iso_f = fig.add_subplot(gs[0, 2])
    rot_iso_f = (
        trimesh.transformations.rotation_matrix(math.radians(-48.0), [1, 0, 0])
        @ trimesh.transformations.rotation_matrix(math.radians(32.0), [0, 0, 1])
    )[:3, :3]
    draw_projected_view(
        ax_iso_f,
        full_material_meshes,
        rot_iso_f,
        "3. ISOMETRIC FRONT 3D VIEW (256× WS2812B 5050 + ENIG Pads)",
        (-82, 82),
        (-64, 64),
        view_side="front",
    )
    ax_iso_f.text(
        0,
        -59.0,
        "Front Surface Z = 0.00 mm | 256× 5050 LEDs Z ∈ [0.00, +1.60] mm | 1,024 ENIG Pads",
        color="#cbd5e1",
        fontsize=7.8,
        ha="center",
    )
    ax_iso_f.axis("off")

    # 4. Isometric Rear View
    ax_iso_r = fig.add_subplot(gs[1, 0])
    rot_iso_r = (
        trimesh.transformations.rotation_matrix(math.radians(-48.0), [1, 0, 0])
        @ trimesh.transformations.rotation_matrix(math.radians(-32.0), [0, 0, 1])
        @ trimesh.transformations.rotation_matrix(math.radians(180.0), [0, 1, 0])
    )[:3, :3]
    draw_projected_view(
        ax_iso_r,
        full_material_meshes,
        rot_iso_r,
        "4. ISOMETRIC REAR 3D VIEW (Shrouded Wafer Headers & Via Buses)",
        (-82, 82),
        (-64, 64),
        view_side="rear",
    )
    ax_iso_r.text(
        0,
        -59.0,
        "Rear Face Z = -1.60 mm | 2× 3P SMD Headers Z ∈ [-5.10, -1.60] mm | 64× Ø0.45 mm Vias",
        color="#cbd5e1",
        fontsize=7.8,
        ha="center",
    )
    ax_iso_r.axis("off")

    # 5. Side / Edge Stackup Profile + WS2812B 5050 Macro 3D Detail
    ax_comp1 = fig.add_subplot(gs[1, 1])
    rot_led = (
        trimesh.transformations.rotation_matrix(math.radians(-48.0), [1, 0, 0])
        @ trimesh.transformations.rotation_matrix(math.radians(35.0), [0, 0, 1])
    )[:3, :3]
    draw_projected_view(
        ax_comp1,
        led_meshes,
        rot_led,
        "5. COMPONENT DETAIL A: WS2812B 5050 SMD RGB LED (5.0×5.0×1.6 mm)",
        (-4.2, 4.2),
        (-3.6, 3.8),
        view_side="edge",
    )
    ax_comp1.text(
        0.0,
        -3.25,
        "Ø4.00 mm Cavity | 4-Quadrant Silver Reflector | 0.90×0.90 mm IC Die\n4× Gull-Wing Leads (X=±2.55, Y=±1.65 mm) + Top/Bottom Tie-Bar Tabs",
        color="#e2e8f0",
        fontsize=7.8,
        ha="center",
    )

    # 6. Side / Edge Profile & Header_3P_SMD_Horiz 3D Detail
    ax_comp2 = fig.add_subplot(gs[1, 2])
    rot_hdr = (
        trimesh.transformations.rotation_matrix(math.radians(-52.0), [1, 0, 0])
        @ trimesh.transformations.rotation_matrix(math.radians(-32.0), [0, 0, 1])
    )[:3, :3]
    draw_projected_view(
        ax_comp2,
        header_meshes,
        rot_hdr,
        "6. COMPONENT DETAIL B & SIDE Z-STACKUP: Header_3P_SMD_Horiz",
        (-8.2, 8.2),
        (-7.4, 6.2),
        view_side="edge",
    )
    # Draw schematic side/edge profile stackup bar at bottom of panel 6
    # Front LED [0, +1.60], PCB [-1.60, 0], Rear Header [-5.10, -1.60]
    ax_comp2.plot([-7.2, 7.2], [-4.5, -4.5], color="#475569", lw=1.0, ls="--")
    ax_comp2.text(
        0.0,
        -5.85,
        "SIDE / EDGE Z-STACKUP PROFILE (Total Thickness = 6.70 mm, Z ∈ [-5.10, +1.60] mm):\n"
        "• Front LEDs: Z ∈ [0.00, +1.60] mm (1.60 mm)   • FR-4 PCB: Z ∈ [-1.60, 0.00] mm (1.60 mm)\n"
        "• Rear 3P Shrouded SMD Headers (8.80×7.38×3.50 mm): Z ∈ [-5.10, -1.60] mm (3.50 mm)",
        color="#38bdf8",
        fontsize=7.3,
        ha="center",
        bbox=dict(boxstyle="round,pad=0.3", facecolor="#1e293b", edgecolor="#38bdf8", lw=0.8),
    )

    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(str(out_path), dpi=180)
    plt.close(fig)


# ---------------------------------------------------------------------------
# Main Entrypoint
# ---------------------------------------------------------------------------
def main() -> int:
    t_start = time.time()
    print("[1/5] Generating clean specification JSON:", SPEC_OUT_PATH)
    spec = build_and_save_spec()

    print("[2/5] Building & exporting WS2812B_5050 component models...")
    led_parts = build_ws2812b_5050_parts()
    led_meshes = export_ws2812b_component(led_parts)

    print("[3/5] Building & exporting Header_3P_SMD_Horiz component models...")
    header_parts = build_header_3p_smd_parts()
    header_meshes = export_header_3p_component(header_parts)

    print("[4/5] Building & exporting 256-LED full assembly in STEP, GLB, STL, 3MF, OBJ+MTL...")
    full_step, full_meshes, stats = build_full_assembly(
        spec, led_parts, led_meshes, header_parts, header_meshes
    )
    out_paths = export_full_assembly_formats(full_step, full_meshes)

    sheet_path = OUTPUT_DIR / "cad_multiview_sheet.png"
    print("[5/5] Rendering high-resolution multi-view technical sheet:", sheet_path)
    render_multiview_sheet(full_meshes, led_meshes, header_meshes, sheet_path)

    # Verification summary
    merged_all = trimesh.util.concatenate(list(full_meshes.values()))
    bounds = merged_all.bounds
    extents = merged_all.extents

    print("\n=== BUILD COMPLETE IN {:.2f}s ===".format(time.time() - t_start))
    print("Bounding Box Min (mm):", np.round(bounds[0], 3).tolist())
    print("Bounding Box Max (mm):", np.round(bounds[1], 3).tolist())
    print("Overall Extents (mm): ", np.round(extents, 3).tolist())
    print("Total Vertices / Faces:", len(merged_all.vertices), "/", len(merged_all.faces))
    print("Component Counts:", json.dumps(stats, indent=2))

    all_check_files = [
        SPEC_OUT_PATH,
        COMPONENTS_DIR / "WS2812B_5050.step",
        COMPONENTS_DIR / "WS2812B_5050.glb",
        COMPONENTS_DIR / "WS2812B_5050.stl",
        COMPONENTS_DIR / "Header_3P_SMD_Horiz.step",
        COMPONENTS_DIR / "Header_3P_SMD_Horiz.glb",
        COMPONENTS_DIR / "Header_3P_SMD_Horiz.stl",
        out_paths["step"],
        out_paths["glb"],
        out_paths["stl"],
        out_paths["3mf"],
        out_paths["obj"],
        out_paths["mtl"],
        sheet_path,
    ]
    print("\nGenerated Files:")
    for fp in all_check_files:
        exists = fp.exists()
        sz = fp.stat().st_size if exists else 0
        print(f"  - {fp} : {'OK' if exists and sz > 0 else 'MISSING'} ({sz:,} bytes)")
        if not exists or sz == 0:
            return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
