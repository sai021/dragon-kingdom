"""Export Fusion 360-ready 3D STEP models and 3D verification renders for DragonV1SuperSimple.

Read-only with respect to the verified manufacturing PCB (kicad/DragonV1SuperSimple.kicad_pcb):
all 3D model attachments happen on temporary copies under output/local/fusion-3d/.

Outputs (with STEP origin at Bottom-Left corner of the PCB: X=0..38.50 mm, Y=0..40.00 mm):
  - DragonV1SuperSimple/cad/DragonV1SuperSimple-PCB-3D.step
  - DragonV1SuperSimple/cad/DragonV1SuperSimple-With-SuperMini-3D.step
  - DragonV1SuperSimple/preview/DragonV1SuperSimple-3D-Top.png
  - DragonV1SuperSimple/preview/DragonV1SuperSimple-3D-Iso.png
  - DragonV1SuperSimple/preview/DragonV1SuperSimple-3D-With-SuperMini-Iso.png
"""
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
P = Path(__file__).resolve().parents[1]
PCB_SRC = P / "kicad" / "DragonV1SuperSimple.kicad_pcb"
CAD_OUT = P / "cad"
PREV_OUT = P / "preview"
WORK = ROOT / "output" / "local" / "fusion-3d"


def find_kicad():
    for base in (Path(r"C:\Program Files\KiCad\10.0"), ROOT / ".tools" / "KiCad" / "10.0"):
        cli = base / "bin" / "kicad-cli.exe"
        m3d = base / "share" / "kicad" / "3dmodels"
        if cli.exists() and m3d.exists():
            return cli, m3d
    raise FileNotFoundError("Could not find KiCad 10 installation with 3dmodels")


KICAD_CLI, M3D = find_kicad()

import pcbnew as pcb


def add_model(fp, path: Path, offset=(0.0, 0.0, 0.0), rotate=(0.0, 0.0, 0.0), scale=(1.0, 1.0, 1.0)):
    if not path.exists():
        raise FileNotFoundError(f"Missing 3D model: {path}")
    m = pcb.FP_3DMODEL()
    m.m_Filename = str(path)
    m.m_Offset = pcb.VECTOR3D(*offset)
    m.m_Rotation = pcb.VECTOR3D(*rotate)
    m.m_Scale = pcb.VECTOR3D(*scale)
    m.m_Show = True
    fp.Add3DModel(m)


def build_supermini_step(out_step: Path):
    """Build a native OpenCASCADE STEP model of an ESP32-C3 SuperMini (18.0 x 22.5 x 1.6 mm)
    with top-edge USB-C receptacle and ceramic antenna block, centered at U1's footprint origin.

    Coordinate convention on U1 carrier:
      - Row spacing: 15.24 mm (X = -7.62, +7.62)
      - 8 pins per row: Y = -8.89 .. +8.89 mm (pitch 2.54 mm)
      - C3 SuperMini PCB outline: 18.0 mm wide (X = -9.0..+9.0), 22.5 mm long (Y = -10.2..+12.3)
        with module USB-C centered at top edge (Y_pcb = -10.2 mm) and ceramic antenna near bottom.
    """
    mini_pcb = WORK / "ESP32_C3_SuperMini_Env.kicad_pcb"
    b = pcb.CreateEmptyBoard()
    b.SetCopperLayerCount(2)
    b.GetDesignSettings().SetBoardThickness(pcb.FromMM(1.6))

    # Board outline centered at (100, 100) so --user-origin 100x100mm puts STEP origin at U1 center
    cx, cy = 100.0, 100.0
    pts = [
        (cx - 9.0, cy - 10.2),
        (cx + 9.0, cy - 10.2),
        (cx + 9.0, cy + 12.3),
        (cx - 9.0, cy + 12.3),
        (cx - 9.0, cy - 10.2),
    ]
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        s = pcb.PCB_SHAPE(b)
        s.SetShape(pcb.SHAPE_T_SEGMENT)
        s.SetLayer(pcb.Edge_Cuts)
        s.SetStart(pcb.VECTOR2I(pcb.FromMM(x1), pcb.FromMM(y1)))
        s.SetEnd(pcb.VECTOR2I(pcb.FromMM(x2), pcb.FromMM(y2)))
        s.SetWidth(pcb.FromMM(0.15))
        b.Add(s)

    # Add a dummy footprint carrying the SuperMini's top-edge USB-C receptacle (facing UP / -Y_pcb)
    fp = pcb.FOOTPRINT(b)
    fp.SetReference("USB")
    fp.SetPosition(pcb.VECTOR2I(pcb.FromMM(cx), pcb.FromMM(cy - 7.55)))
    fp.SetOrientationDegrees(180.0)
    add_model(
        fp,
        M3D / "Connector_USB.3dshapes" / "USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal.step",
        offset=(0.0, 0.0, 0.0),
        rotate=(0.0, 0.0, 0.0),
    )
    b.Add(fp)

    pcb.SaveBoard(str(mini_pcb), b)
    subprocess.run(
        [
            str(KICAD_CLI),
            "pcb",
            "export",
            "step",
            "--force",
            "--subst-models",
            "--user-origin",
            f"{cx}x{cy}mm",
            "-o",
            str(out_step),
            str(mini_pcb),
        ],
        check=True,
    )


def populate_models(pcb_out: Path, include_supermini_module: bool, supermini_step: Path):
    shutil.copy2(PCB_SRC, pcb_out)
    b = pcb.LoadBoard(str(pcb_out))

    for fp in b.GetFootprints():
        fp.Models().clear()
        ref = fp.GetReference()

        if ref == "J1":
            # HRO TYPE-C-31-M-12 (16P top-mount horizontal, front lip at Y_pcb = +3.65 mm -> 1.10 mm past bottom edge)
            # GCT USB4105 is the closest stock KiCad 16P top-mount USB-C STEP (front lip at Y_pcb = +3.675 mm).
            add_model(
                fp,
                M3D / "Connector_USB.3dshapes" / "USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal.step",
                offset=(0.0, 0.0, 0.0),
                rotate=(0.0, 0.0, 0.0),
            )
        elif ref == "C1":
            # ROQANG VT1A102M0810 (C311227): 8.0 x 10.2 mm SMD aluminum electrolytic, negative stripe RIGHT (+X)
            # KiCad C_Elec_8x10.2.step has chamfered base on -X by default; rotate Z=180 so chamfer/neg is on +X (Pad 2 GND)
            add_model(
                fp,
                M3D / "Capacitor_SMD.3dshapes" / "C_Elec_8x10.2.step",
                offset=(0.0, 0.0, 0.0),
                rotate=(0.0, 0.0, 180.0),
            )
        elif ref == "J3":
            # XFCN PZ254R-11-03P (C492411): right-angle 1x03 2.54 mm male header, mating pins projecting LEFT (-X)
            # PinHeader_1x03_P2.54mm_Horizontal.step has Pin 1 at (0,0), Pin 3 at (0,-5.08 in 3D Y), pins toward +X.
            # Rotating Z=180 flips pins to -X and shifts Pin 3 to (0,+5.08), so offset Y=-5.08 aligns all 3 pins into holes.
            add_model(
                fp,
                M3D / "Connector_PinHeader_2.54mm.3dshapes" / "PinHeader_1x03_P2.54mm_Horizontal.step",
                offset=(0.0, -5.08, 0.0),
                rotate=(0.0, 0.0, 180.0),
            )
        elif ref == "J4":
            add_model(
                fp,
                M3D / "Connector_JST.3dshapes" / "JST_GH_SM04B-GHS-TB_1x04-1MP_P1.25mm_Horizontal.step",
            )
        elif ref == "J5":
            add_model(
                fp,
                M3D / "Connector_JST.3dshapes" / "JST_GH_SM06B-GHS-TB_1x06-1MP_P1.25mm_Horizontal.step",
            )
        elif ref == "LDR1":
            # GL5528 THT LDR (2.54 mm pitch, ~5 mm head)
            add_model(
                fp,
                M3D / "OptoDevice.3dshapes" / "R_LDR_4.9x4.2mm_P2.54mm_Vertical.step",
            )
        elif ref == "U1":
            # Two 1x08 2.54 mm vertical male pin header strips (X = -7.62 and +7.62, top pin at Y_3d = +8.89)
            hdr = M3D / "Connector_PinHeader_2.54mm.3dshapes" / "PinHeader_1x08_P2.54mm_Vertical.step"
            add_model(fp, hdr, offset=(-7.62, 8.89, 0.0), rotate=(0.0, 0.0, 0.0))
            add_model(fp, hdr, offset=(+7.62, 8.89, 0.0), rotate=(0.0, 0.0, 0.0))
            if include_supermini_module:
                # Mounted ESP32-C3 SuperMini PCB sitting flush on top of the 2.54 mm male header plastic spacer
                # KiCad STEP exports board bottom face at Z=0 and top face at Z=1.51 mm (nominal 1.60 mm),
                # so offset Z=+2.54 mm seats the SuperMini PCB directly on the 2.54 mm header insulator.
                add_model(fp, supermini_step, offset=(0.0, 0.0, 2.54), rotate=(0.0, 0.0, 0.0))
        elif ref.startswith("R"):
            add_model(fp, M3D / "Resistor_SMD.3dshapes" / "R_0603_1608Metric.step")
        elif ref.startswith("C"):
            add_model(fp, M3D / "Capacitor_SMD.3dshapes" / "C_0603_1608Metric.step")
        # J2, J6 (direct-solder wire pads) and H1, H2 (NPTH mounting holes) intentionally have no 3D body.

    pcb.SaveBoard(str(pcb_out), b)


def export_step_and_renders(pcb_file: Path, step_out: Path, render_prefix: str, include_top=False):
    # Origin at Bottom-Left corner of PCB (X=85.05 mm, Y=100.55 mm in KiCad coords)
    # So in Fusion 360: X = 0..38.50 mm, Y = 0..40.00 mm!
    subprocess.run(
        [
            str(KICAD_CLI),
            "pcb",
            "export",
            "step",
            "--force",
            "--subst-models",
            "--user-origin",
            "85.05x100.55mm",
            "-o",
            str(step_out),
            str(pcb_file),
        ],
        check=True,
    )
    if include_top:
        subprocess.run(
            [
                str(KICAD_CLI),
                "pcb",
                "render",
                "--side",
                "top",
                "--quality",
                "high",
                "--width",
                "1200",
                "--height",
                "1200",
                "--background",
                "opaque",
                "-o",
                str(PREV_OUT / f"{render_prefix}-Top.png"),
                str(pcb_file),
            ],
            check=True,
        )
    subprocess.run(
        [
            str(KICAD_CLI),
            "pcb",
            "render",
            "--side",
            "top",
            "--rotate",
            "-48,0,32",
            "--perspective",
            "--quality",
            "high",
            "--width",
            "1400",
            "--height",
            "1050",
            "--background",
            "opaque",
            "-o",
            str(PREV_OUT / f"{render_prefix}-Iso.png"),
            str(pcb_file),
        ],
        check=True,
    )


def main():
    CAD_OUT.mkdir(parents=True, exist_ok=True)
    PREV_OUT.mkdir(parents=True, exist_ok=True)
    WORK.mkdir(parents=True, exist_ok=True)

    supermini_step = WORK / "ESP32_C3_SuperMini_Env.step"
    build_supermini_step(supermini_step)

    pcb_bare = WORK / "DragonV1SuperSimple-3D.kicad_pcb"
    populate_models(pcb_bare, include_supermini_module=False, supermini_step=supermini_step)
    export_step_and_renders(
        pcb_bare,
        CAD_OUT / "DragonV1SuperSimple-PCB-3D.step",
        "DragonV1SuperSimple-3D",
        include_top=True,
    )

    pcb_with_mini = WORK / "DragonV1SuperSimple-With-SuperMini-3D.kicad_pcb"
    populate_models(pcb_with_mini, include_supermini_module=True, supermini_step=supermini_step)
    export_step_and_renders(
        pcb_with_mini,
        CAD_OUT / "DragonV1SuperSimple-With-SuperMini-3D.step",
        "DragonV1SuperSimple-3D-With-SuperMini",
        include_top=False,
    )

    print("Exported Fusion 360 STEP models:")
    for f in sorted(CAD_OUT.glob("*.step")):
        print(f"  {f} ({f.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
