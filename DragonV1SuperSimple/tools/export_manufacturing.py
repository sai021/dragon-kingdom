"""Export PCBWay/JLCPCB manufacturing files (Gerber+Drill ZIP, BOM CSV, CPL CSV)
and SVG previews for DragonV1SuperSimple.
"""
from pathlib import Path
import argparse, csv, hashlib, json, shutil, subprocess, sys, zipfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / ".tools/v2-python"))
import pcbnew as pcb

P = Path(__file__).resolve().parents[1]
KICAD_CLI = ROOT / ".tools/KiCad/10.0/bin/kicad-cli.exe"
PCB_FILE = P / "kicad/DragonV1SuperSimple.kicad_pcb"
SCH_FILE = P / "kicad/DragonV1SuperSimple.kicad_sch"

BOM_GROUPS = [
    ("J1", "TYPE-C-31-M-12", 1, "USB_C_Receptacle_HRO_TYPE-C-31-M-12", "TYPE-C-31-M-12", "HRO Electronics", "C165948", "SMD", "USB-C 2.0 16-pin receptacle (5A connector; 5A PCB routing target pending physical validation)"),
    ("C1", "1000uF 10V", 1, "CP_Elec_8x10.2_Compact", "VT1A102M0810", "ROQANG", "C311227", "SMD", "1000uF 10V 8x10.2mm SMD aluminum electrolytic capacitor"),
    ("J3", "TTP223_TOUCH", 1, "Conn_1x03_P2.54mm_RightAngle", "PZ254R-11-03P", "XFCN", "C492411", "THT", "3-pin 2.54mm through-hole connector/pads for TTP223 touch sensor at top-left (1:VCC top, 2:I/O mid, 3:GND bot)"),
    ("J4", "PN532_I2C_UART", 1, "JST_GH_SM04B-GHS-TB_1x04-1MP_P1.25mm_Horizontal", "SM04B-GHS-TB(LF)(SN)", "JST", "C189895", "SMD", "4-pin JST-GH 1.25mm horizontal SMD connector for PN532 NFC (1:GND, 2:+3V3, 3:SDA/TX, 4:SCL/RX)"),
    ("J5", "INMP441_MIC", 1, "JST_GH_SM06B-GHS-TB_1x06-1MP_P1.25mm_Horizontal", "SM06B-GHS-TB(LF)(SN)", "JST", "C133065", "SMD", "6-pin JST-GH 1.25mm horizontal SMD connector for INMP441 microphone (reused from Dragon-V2-A0-12-ECO1)"),
    ("C2, C3, C4, C5, C6", "100nF", 5, "C_0603_1608Metric", "CC0603KRX7R9BB104", "YAGEO", "C14663", "SMD", "100nF 50V X7R 0603 MLCC (reused from Dragon-V2-A0-12-ECO1)"),
    ("R1, R2", "5.1k", 2, "R_0603_1608Metric", "0603WAF5101T5E", "UNI-ROYAL", "C23186", "SMD", "5.1kOhm 1% 0603 resistor (USB-C CC1/CC2 Rd pulldown)"),
    ("R3", "330R", 1, "R_0603_1608Metric", "0603WAF3300T5E", "UNI-ROYAL", "C23138", "SMD", "330Ohm 1% 0603 resistor (WS2812B DIN series, reused from Dragon-V2-A0-12-ECO1)"),
    ("R4, R9", "100k", 2, "R_0603_1608Metric", "0603WAF1003T5E", "UNI-ROYAL", "C25803", "SMD", "100kOhm 1% 0603 resistor (5V sense upper divider & INMP441 SD pulldown, reused from Dragon-V2-A0-12-ECO1)"),
    ("R5", "20k", 1, "R_0603_1608Metric", "0603WAF2002T5E", "UNI-ROYAL", "C4184", "SMD", "20kOhm 1% 0603 resistor (5V sense lower divider)"),
    ("R6", "10k", 1, "R_0603_1608Metric", "0603WAF1002T5E", "UNI-ROYAL", "C25804", "SMD", "10kOhm 1% 0603 resistor (LDR pulldown divider, reused from Dragon-V2-A0-12-ECO1)"),
    ("R7, R8", "4.7k", 2, "R_0603_1608Metric", "0603WAF4701T5E", "UNI-ROYAL", "C23162", "SMD", "4.7kOhm 1% 0603 resistor (PN532 I2C pull-ups, reused from Dragon-V2-A0-12-ECO1)"),
    ("U1", "ESP32_S3_C3_SuperMini", 1, "ESP32_SuperMini_Socket_2x08", "CUSTOMER SUPPLIED", "XFCN", "", "THT / Socket", "Customer-supplied SuperMini and matching male pins, both rows; hand fit and check enclosure clearance"),
    ("J2", "MATRIX_8X8_8A", 1, "Conn_1x03_P3.96mm_8A_THT", "DIRECT SOLDER WIRES", "", "", "Manual wire termination", "3-pin 3.96mm pitch heavy-duty 8-10A through-hole pads/connector (1.70mm drill for 16-18AWG wire) at top-right (1:GND top, 2:DATA mid, 3:+5V bot)"),
    ("J6", "PWR_5V_7A", 1, "Conn_1x02_P3.96mm_7A_THT", "DIRECT SOLDER WIRES", "", "", "Manual wire termination", "2-pin 3.96mm pitch heavy-duty 7A 5V direct injection through-hole pads on right side (1:+5V top, 2:GND bot)"),
    ("LDR1", "GL5528_THT", 1, "LDR_THT_P2.54mm", "GL5528(10-20)", "JCHL", "C10081", "THT", "2-pin through-hole pads along bottom-left board edge for direct-soldered GL5528 LDR"),
]

def validate_bom(board):
    grouped = {}
    for refs, value, qty, package, *_ in BOM_GROUPS:
        names = [ref.strip() for ref in refs.split(",")]
        if len(names) != qty:
            raise ValueError(f"BOM quantity mismatch: {refs}")
        for ref in names:
            if ref in grouped:
                raise ValueError(f"Duplicate BOM reference: {ref}")
            grouped[ref] = (value, package)
    footprints = {fp.GetReference(): fp for fp in board.GetFootprints() if not fp.GetReference().startswith("H")}
    if grouped.keys() != footprints.keys():
        raise ValueError(f"BOM/PCB references differ: BOM-only={grouped.keys()-footprints.keys()}, PCB-only={footprints.keys()-grouped.keys()}")
    for ref, (value, package) in grouped.items():
        fp = footprints[ref]
        actual_package = fp.GetFPID().GetUniStringLibItemName()
        if not actual_package.endswith(package):
            raise ValueError(f"BOM package mismatch {ref}: {package} != {actual_package}")
        if ref.startswith(("C", "R")) and value.split()[0].lower() != fp.GetValue().split()[0].lower():
            raise ValueError(f"BOM value mismatch {ref}: {value} != {fp.GetValue()}")

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assembly-dir', type=Path, help='Export revised BOM and native KiCad placement files into a new directory.')
    parser.add_argument('--candidate-dir', type=Path,
                        help='Export fabrication candidate separately; copy existing BOM/CPL byte-for-byte.')
    args = parser.parse_args()
    if args.assembly_dir:
        from export_assembly import export_assembly
        export_assembly(args.assembly_dir)
        return
    if args.candidate_dir:
        export_candidate(args.candidate_dir)
        return
    b = pcb.LoadBoard(str(PCB_FILE))
    validate_bom(b)
    board_footprints = {fp.GetReference(): fp for fp in b.GetFootprints()}
    mfg = P / "manufacturing"
    gerb_dir = mfg / "gerbers"
    prev = P / "preview"
    mfg.mkdir(parents=True, exist_ok=True)
    if gerb_dir.exists():
        shutil.rmtree(gerb_dir)
    gerb_dir.mkdir(parents=True, exist_ok=True)
    prev.mkdir(parents=True, exist_ok=True)

    # 1. Write BOM CSV
    bom_csv = mfg / "DragonV1SuperSimple-BOM-PCBWay.csv"
    with bom_csv.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Item #", "Designator", "Quantity", "Value / Comment", "Footprint", "Manufacturer", "Manufacturer Part Number (MPN)", "LCSC Part Number", "Mount Type", "Description"])
        for idx, row in enumerate(BOM_GROUPS, 1):
            refs, val, qty, fp, mpn, mfr, lcsc, mtype, desc = row
            actual_packages = {board_footprints[ref.strip()].GetFPID().GetUniStringLibItemName() for ref in refs.split(",")}
            if len(actual_packages) != 1:
                raise ValueError(f"Mixed PCB packages in BOM group: {refs}")
            w.writerow([idx, refs, qty, val, actual_packages.pop(), mfr, mpn, lcsc, mtype, desc])

    # 2. Write CPL / Pick-and-Place Centroid CSV
    cpl_csv = mfg / "DragonV1SuperSimple-CPL-PCBWay.csv"
    with cpl_csv.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Designator", "Val", "Package", "Mid X (mm)", "Mid Y (mm)", "Rotation", "Layer"])
        fps = sorted(b.GetFootprints(), key=lambda fp: fp.GetReference())
        for fp in fps:
            ref = fp.GetReference()
            if ref.startswith("H"):
                continue
            pos = fp.GetPosition()
            x = round(pcb.ToMM(pos.x), 4)
            y = round(pcb.ToMM(pos.y), 4)
            rot = round(fp.GetOrientationDegrees() % 360.0, 1)
            val = fp.GetValue()
            pkg = fp.GetFPID().GetUniStringLibItemName()
            w.writerow([ref, val, pkg, x, y, rot, "Top"])

    # 3. Export Gerbers and Excellon Drill files via kicad-cli
    subprocess.run([
        str(KICAD_CLI), "pcb", "export", "gerbers",
        "--layers", "F.Cu,B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts",
        "--subtract-soldermask",
        "-o", str(gerb_dir),
        str(PCB_FILE),
    ], check=True)
    subprocess.run([
        str(KICAD_CLI), "pcb", "export", "drill",
        "--format", "excellon",
        "--excellon-units", "mm",
        "--generate-map",
        "--map-format", "gerberx2",
        "-o", str(gerb_dir),
        str(PCB_FILE),
    ], check=True)

    zip_path = mfg / "DragonV1SuperSimple-PCBWay-Gerbers.zip"
    if zip_path.exists():
        zip_path.unlink()
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for gf in sorted(gerb_dir.iterdir()):
            if gf.is_file():
                zf.write(gf, gf.name)

    # 4. Export Schematic and PCB SVG previews
    subprocess.run([str(KICAD_CLI), "sch", "export", "svg", "-o", str(prev), str(SCH_FILE)], check=True)
    subprocess.run([
        str(KICAD_CLI), "pcb", "export", "svg",
        "--layers", "F.Cu,B.Cu,F.SilkS,F.Fab,Edge.Cuts",
        "--page-size-mode", "2",
        "-o", str(prev / "DragonV1SuperSimple-PCB.svg"),
        str(PCB_FILE),
    ], check=True)

    # 5. Export raster PCB preview PNG
    from PIL import Image, ImageDraw
    scale = 25
    ox, oy = 82.5, 58.0
    w_px, h_px = int(43.0 * scale), int(45.5 * scale)
    img = Image.new("RGB", (w_px, h_px), (18, 28, 22))
    draw = ImageDraw.Draw(img)
    to_px = lambda x, y: (int((x - ox) * scale), int((y - oy) * scale))
    for d in b.GetDrawings():
        if d.GetLayer() == pcb.Edge_Cuts and hasattr(d, "GetStart"):
            s, e = d.GetStart(), d.GetEnd()
            draw.line([to_px(pcb.ToMM(s.x), pcb.ToMM(s.y)), to_px(pcb.ToMM(e.x), pcb.ToMM(e.y))], fill=(230, 210, 80), width=3)
    for t in b.GetTracks():
        if isinstance(t, pcb.PCB_VIA):
            p = t.GetPosition()
            r = int(pcb.ToMM(t.GetWidth(pcb.F_Cu)) / 2 * scale)
            px, py = to_px(pcb.ToMM(p.x), pcb.ToMM(p.y))
            draw.ellipse([px - r, py - r, px + r, py + r], fill=(210, 210, 210), outline=(90, 90, 90))
        else:
            s, e = t.GetStart(), t.GetEnd()
            col = (210, 65, 65) if t.GetLayer() == pcb.F_Cu else (65, 125, 220)
            draw.line([to_px(pcb.ToMM(s.x), pcb.ToMM(s.y)), to_px(pcb.ToMM(e.x), pcb.ToMM(e.y))], fill=col, width=max(1, int(pcb.ToMM(t.GetWidth()) * scale)))
    for fp in b.GetFootprints():
        for pad in fp.Pads():
            p = pad.GetPosition()
            sz = pad.GetSize()
            sx, sy = pcb.ToMM(sz.x) / 2, pcb.ToMM(sz.y) / 2
            ang = fp.GetOrientation().AsDegrees()
            if int(round(ang)) % 180 == 90:
                sx, sy = sy, sx
            px, py = to_px(pcb.ToMM(p.x), pcb.ToMM(p.y))
            rx, ry = max(2, int(sx * scale)), max(2, int(sy * scale))
            col = (220, 195, 110) if pad.GetAttribute() == pcb.PAD_ATTRIB_PTH else ((100, 100, 100) if pad.GetAttribute() == pcb.PAD_ATTRIB_NPTH else (225, 95, 95))
            draw.rectangle([px - rx, py - ry, px + rx, py + ry], fill=col, outline=(255, 255, 255))
        pos = fp.GetPosition()
        px, py = to_px(pcb.ToMM(pos.x), pcb.ToMM(pos.y))
        draw.text((px - 14, py - 8), fp.GetReference(), fill=(255, 255, 255))
    # Draw S3 SuperMini 18.0 x 22.8mm physical board outline (including 9th-pin overhang to Y=85.99mm), antenna keepout & C1 body
    s3_x1, s3_y1 = to_px(101.62 - 9.00, 73.39 - 10.20)
    s3_x2, s3_y2 = to_px(101.62 + 9.00, 73.39 + 12.60)
    draw.rectangle([s3_x1, s3_y1, s3_x2, s3_y2], outline=(120, 220, 255), width=2)
    ant_x1, ant_y1 = to_px(95.30, 78.60)
    ant_x2, ant_y2 = to_px(107.94, 87.20)
    draw.rectangle([ant_x1, ant_y1, ant_x2, ant_y2], outline=(80, 240, 160), width=2)
    for sx9 in (94.00, 109.24):
        p9x, p9y = to_px(sx9, 84.82)
        draw.ellipse([p9x - 10, p9y - 10, p9x + 10, p9y + 10], outline=(120, 220, 255), width=2)
    c1_x1, c1_y1 = to_px(118.20 - 4.15, 87.20 - 4.15)
    c1_x2, c1_y2 = to_px(118.20 + 4.15, 87.20 + 4.15)
    draw.rectangle([c1_x1, c1_y1, c1_x2, c1_y2], outline=(255, 200, 110), width=2)
    c1_cx, c1_cy = to_px(118.20, 87.20)
    c1_r = int(4.0 * scale)
    draw.ellipse([c1_cx - c1_r, c1_cy - c1_r, c1_cx + c1_r, c1_cy + c1_r], outline=(255, 200, 110), width=2)
    img.save(prev / "DragonV1SuperSimple-PCB-Preview.png")
    print("Exported BOM, CPL, Gerber ZIP, SVG previews, and PNG preview.")

def export_candidate(destination):
    """Do not resolve the README/BOM C1/J3 disagreement by choosing parts here."""
    destination = destination.resolve()
    if destination.exists():
        raise FileExistsError(f'Refusing to overwrite existing candidate: {destination}')
    if destination == (P/'manufacturing').resolve():
        raise ValueError('Candidate must be separate from original manufacturing outputs')
    destination.mkdir(parents=True)
    gerbers = destination/'gerbers'
    gerbers.mkdir()
    preserved = {}
    for name in ('DragonV1SuperSimple-BOM-PCBWay.csv','DragonV1SuperSimple-CPL-PCBWay.csv'):
        source = P/'manufacturing'/name
        shutil.copy2(source,destination/name)
        preserved[name] = hashlib.sha256(source.read_bytes()).hexdigest()
        assert source.read_bytes() == (destination/name).read_bytes()
    cli = Path(sys.executable).parent/'kicad-cli.exe'
    if not cli.exists():
        cli = KICAD_CLI
    subprocess.run([str(cli),'pcb','export','gerbers','--layers',
                    'F.Cu,B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts',
                    '--subtract-soldermask','-o',str(gerbers),str(PCB_FILE)],check=True)
    subprocess.run([str(cli),'pcb','export','drill','--format','excellon',
                    '--excellon-units','mm','--generate-map','--map-format','gerberx2',
                    '-o',str(gerbers),str(PCB_FILE)],check=True)
    notice = '''ANTENNA CLEARANCE CORRECTED CANDIDATE - 2026-11-11
CAD candidate only; not production approval. Exact both-layer rule area:
X=95.30..107.94, Y=78.60..87.20 mm. Pours have an additional 0.20 mm setback.
Three LIGHT_ADC segments moved, one connecting segment added. No parts changed.
Existing BOM and CPL copied byte-for-byte for reference, not assembly approval.
UNRESOLVED: C1 README KNSCHA C5246577 vs BOM Honor C311227;
J3 README right-angle C492411 vs BOM vertical C492411. Confirm ordered parts
and footprint compatibility before assembly. SuperMini orientation/antenna fit
and actual matrix LED revision remain unverified. Shared unisolated +5V rail:
never connect laptop USB and external/main power simultaneously.
CC pulldowns do not establish USB 5 A capability. Direct 3.3 V LED data and
high-current voltage-drop/temperature performance require physical validation.
J2.1=GND; J2.2=LED_DIN; J2.3=+5V.
'''
    (destination/'CANDIDATE-NOTES.txt').write_text(notice,encoding='utf-8')
    manifest = {'pcb_sha256':hashlib.sha256(PCB_FILE.read_bytes()).hexdigest(),
                'preserved_original_csv_sha256':preserved,
                'files':{str(f.relative_to(destination)):hashlib.sha256(f.read_bytes()).hexdigest()
                         for f in sorted(destination.rglob('*')) if f.is_file()}}
    (destination/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    # Packaging is a separate step after independent Gerber inspection passes.
    print(f'Exported separate candidate: {destination}')

if __name__ == "__main__":
    main()
