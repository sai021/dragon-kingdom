"""Export PCBWay manufacturing files (Gerber+Drill ZIP, BOM CSV, CPL CSV) and SVG previews for DragonV1Simplified."""
from pathlib import Path
import csv, math, shutil, subprocess, sys, zipfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / ".tools/v2-python"))
import pcbnew as pcb

P = Path(__file__).resolve().parents[1]
KICAD_CLI = ROOT / ".tools/KiCad/10.0/bin/kicad-cli.exe"
PCB_FILE = P / "kicad/DragonV1Simplified.kicad_pcb"
SCH_FILE = P / "kicad/DragonV1Simplified.kicad_sch"

BOM_GROUPS = [
    ("J1", "USB-C-16P", 1, "USB_C_Receptacle_HRO_TYPE-C-31-M-12", "TYPE-C-31-M-12", "HRO Electronics", "C165948", "SMD", "USB-C 2.0 16-pin receptacle"),
    ("U1", "ESP32-S3-WROOM-1-N16R8", 1, "ESP32-S3-WROOM-1", "ESP32-S3-WROOM-1-N16R8", "Espressif Systems", "C2913202", "SMD", "Wi-Fi + BLE MCU module, 16MB Flash / 8MB PSRAM"),
    ("U2", "AP2112K-3.3TRG1", 1, "SOT-23-5", "AP2112K-3.3TRG1", "Diodes Incorporated", "C51118", "SMD", "600mA low-dropout 3.3V linear regulator"),
    ("U3", "SN74LVC1T45DBVR", 1, "SOT-23-6", "SN74LVC1T45DBVR", "Texas Instruments", "C7843", "SMD", "Single-bit dual-supply 3.3V-to-5V level translator"),
    ("D1", "USBLC6-2SC6", 1, "SOT-23-6", "USBLC6-2SC6", "STMicroelectronics", "C7519", "SMD", "Low-capacitance USB 2.0 ESD protection array"),
    ("F1", "3A PTC", 1, "Fuse_1206_3216Metric", "JK-nSMD300L-6", "Jinrui Electronic Materials Co.", "C5224399", "SMD", "3A hold, 6A trip, 6V 1206 resettable PTC polyfuse"),
    ("C1", "1000uF 10V", 1, "CP_Elec_8x10.2", "RVT1A102M0810", "Honor Elec", "", "SMD", "1000uF 10V 8x10.2mm SMD aluminum electrolytic capacitor; select only after voltage, footprint and polarity check"),
    ("C2", "10uF", 1, "C_0805_2012Metric", "CL21A106KAYNNNE", "Samsung Electro-Mechanics", "C15850", "SMD", "10uF 25V X7R/X5R 0805 MLCC"),
    ("C3, C4", "22uF 25V", 2, "C_0805_2012Metric", "CL21A226MAQNNNE", "Samsung Electro-Mechanics", "C45783", "SMD", "22uF 25V X5R 0805 MLCC"),
    ("C5, C7, C8, C9, C10, C11", "100nF", 6, "C_0603_1608Metric", "CC0603KRX7R9BB104", "YAGEO", "C14663", "SMD", "100nF 50V X7R 0603 MLCC"),
    ("C6", "1uF", 1, "C_0603_1608Metric", "CL10B105KA8NNNC", "Samsung Electro-Mechanics", "C29936", "SMD", "1uF 25V 0603 MLCC"),
    ("R1, R2", "5.1k", 2, "R_0603_1608Metric", "0603WAF5101T5E", "UNI-ROYAL", "C23186", "SMD", "5.1kOhm 1% 0603 resistor (USB-C CC1/CC2 Rd)"),
    ("R3, R4", "22R", 2, "R_0603_1608Metric", "0603WAF220JT5E", "UNI-ROYAL", "C23345", "SMD", "22Ohm 1% 0603 resistor (USB D+/D- series)"),
    ("R5, R6, R10", "10k", 3, "R_0603_1608Metric", "0603WAF1002T5E", "UNI-ROYAL", "C25804", "SMD", "10kOhm 1% 0603 resistor"),
    ("R7, R11", "100k", 2, "R_0603_1608Metric", "0603WAF1003T5E", "UNI-ROYAL", "C25803", "SMD", "100kOhm 1% 0603 resistor"),
    ("R8", "20k", 1, "R_0603_1608Metric", "0603WAF2002T5E", "UNI-ROYAL", "C4184", "SMD", "20kOhm 1% 0603 resistor"),
    ("R9", "330R", 1, "R_0603_1608Metric", "0603WAF3300T5E", "UNI-ROYAL", "C23138", "SMD", "330Ohm 1% 0603 resistor (WS2812B DIN series)"),
    ("R12, R13", "4.7k", 2, "R_0603_1608Metric", "0603WAF4701T5E", "UNI-ROYAL", "C23162", "SMD", "4.7kOhm 1% 0603 resistor (PN532 I2C pull-up)"),
    ("SW1, SW2", "RESET / BOOT", 2, "SW_SMD_3.0x2.6mm", "TS-2630-B", "XKB Connectivity", "C1121888", "SMD", "3.0x2.6mm four-terminal SMD tactile switch; duplicated schematic pads 1 and 2"),
    ("LDR1", "GL5528", 1, "LDR_GL5528_P3.00mm", "GL5528", "Senba Sensing Tech", "C125627", "THT", "5mm photoresistor at right PCB edge"),
    ("J2", "Matrix_3P_2.0mm", 1, "Conn_1x03_P2.00mm_Vertical", "B3B-PH-K-S(LF)(SN)", "JST", "C131339", "THT", "3-pin 2.0mm vertical header (+5V, GND, LED_DIN)"),
    ("J3", "PN532_4P_2.0mm", 1, "Conn_1x04_P2.00mm_Vertical", "B4B-PH-K-S(LF)(SN)", "JST", "", "THT", "4-pin 2.0mm vertical header; verify pin count and orientation"),
    ("M1", "INMP441_6P_2.54mm", 1, "Conn_1x06_P2.54mm_Vertical", "PZ254V-11-06P", "XFCN", "C492405", "THT / Module", "6-pin 2.54mm header for INMP441 I2S microphone module"),
    ("M2", "TTP223_3P_2.54mm", 1, "Conn_1x03_P2.54mm_Vertical", "PZ254V-11-03P", "XFCN", "C492402", "THT / Module", "3-pin 2.54mm header for TTP223 capacitive touch module"),
]

# The PCB is the placement authority. Fail before writing outputs if the
# hand-maintained purchasing table drifts from any fitted value or package.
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
        if ref.startswith(("C", "R", "SW")) and ref != "C1" and not actual_package.endswith(package):
            raise ValueError(f"BOM package mismatch {ref}: {package} != {actual_package}")
        if ref.startswith(("C", "R")) and value.split()[0].lower() != fp.GetValue().split()[0].lower():
            raise ValueError(f"BOM value mismatch {ref}: {value} != {fp.GetValue()}")

def main():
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

    # 1. Write BOM CSV for PCBWay / LCSC
    bom_csv = mfg / "DragonV1Simplified-BOM-PCBWay.csv"
    with bom_csv.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Item #", "Designator", "Quantity", "Value / Comment", "Footprint", "Manufacturer", "Manufacturer Part Number (MPN)", "LCSC Part Number", "Mount Type", "Description"])
        for idx, row in enumerate(BOM_GROUPS, 1):
            refs, val, qty, fp, mpn, mfr, lcsc, mtype, desc = row
            actual_packages = {board_footprints[ref.strip()].GetFPID().GetUniStringLibItemName() for ref in refs.split(",")}
            if len(actual_packages) != 1:
                raise ValueError(f"Mixed PCB packages in BOM group: {refs}")
            w.writerow([idx, refs, qty, val, actual_packages.pop(), mfr, mpn, lcsc, mtype, desc])

    # 2. Write CPL / Pick-and-Place Centroid CSV from actual PCB footprints
    cpl_csv = mfg / "DragonV1Simplified-CPL-PCBWay.csv"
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

    zip_path = mfg / "DragonV1Simplified-PCBWay-Gerbers.zip"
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
        "-o", str(prev / "DragonV1Simplified-PCB.svg"),
        str(PCB_FILE),
    ], check=True)
    print("Exported BOM, CPL, Gerber ZIP, and SVG previews.")

if __name__ == "__main__":
    main()

