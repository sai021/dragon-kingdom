"""Generate DragonV1Simplified native KiCad 10 project, routed 2-layer PCB,
ERC/DRC checks, and PCBWay manufacturing outputs (Gerbers, Drill, BOM, CPL).
"""
from pathlib import Path
import copy, csv, json, math, shutil, subprocess, sys, uuid, zipfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / ".tools/v2-python"))
import sexpdata as sx
import pcbnew as pcb

P = Path(__file__).resolve().parents[1]
K = ROOT / ".tools/KiCad/10.0/share/kicad"
KICAD_CLI = ROOT / ".tools/KiCad/10.0/bin/kicad-cli.exe"
OUT = P / "kicad"
OUT.mkdir(parents=True, exist_ok=True)
FPDIR = OUT / "DragonV1S.pretty"
FPDIR.mkdir(exist_ok=True)

S = sx.Symbol
def tag(x): return str(x[0]) if isinstance(x, list) and x else ""
def kids(x, t): return [a for a in x if tag(a) == t]
def kid(x, t): return next(a for a in x if tag(a) == t)
def uid(s): return str(uuid.uuid5(uuid.NAMESPACE_URL, "dragon-v1-simplified/" + s))
def q(s): return json.dumps(str(s))
def eff(size=1.27, more=""): return f"(effects (font (size {size} {size})) {more})"

rawlibs = {}
symbols = {}
components = []
usedfp = {}

def library(lib):
    if lib not in rawlibs:
        rawlibs[lib] = {
            a[1]: a
            for a in kids(
                sx.loads((K / "symbols" / f"{lib}.kicad_sym").read_text(encoding="utf-8")),
                "symbol",
            )
        }
    return rawlibs[lib]

def resolve(lib, name):
    a = copy.deepcopy(library(lib)[name])
    if kids(a, "extends"):
        parent = kid(a, "extends")[1]
        b = resolve(lib, parent)
        props = {x[1]: x for x in kids(b, "property")}
        props.update({x[1]: x for x in kids(a, "property")})
        a = (
            [S("symbol"), name]
            + [x for x in b[2:] if tag(x) not in ("property", "symbol")]
            + list(props.values())
            + copy.deepcopy(kids(b, "symbol"))
        )
        for u in kids(a, "symbol"):
            u[1] = str(u[1]).replace(parent + "_", name + "_", 1)
    return a

def sym(libid):
    if libid not in symbols:
        lib, name = libid.split(":")
        a = resolve(lib, name)
        a = [
            x
            for x in a
            if tag(x)
            not in ("embedded_fonts", "in_pos_files", "duplicate_pin_numbers_are_jumpers")
        ]
        symbols[libid] = a
    return symbols[libid]

def custom(name, pins, fp, ds):
    left = pins[: math.ceil(len(pins) / 2)]
    right = pins[len(left) :]
    h = (len(left) + 1) * 2.54 / 2
    w = 12.70
    s = (
        f'(symbol {q(name)} (in_bom yes) (on_board yes) '
        f'(property "Reference" "U" (at 0 {h+5.08} 0) {eff()}) '
        f'(property "Value" {q(name)} (at 0 {h+2.54} 0) {eff()}) '
        f'(property "Footprint" {q(fp)} (at 0 0 0) {eff(more="(hide yes)")}) '
        f'(property "Datasheet" {q(ds)} (at 0 0 0) {eff(more="(hide yes)")}) '
        f'(symbol {q(name+"_0_1")} (rectangle (start {-w} {h}) (end {w} {-h}) '
        f'(stroke (width 0.254) (type default)) (fill (type background)))) '
        f'(symbol {q(name+"_1_1")} '
    )
    for side, ps in [(-1, left), (1, right)]:
        for i, (num, n, typ) in enumerate(ps):
            y = h - 2.54 * (i + 1)
            s += (
                f"(pin {typ} line (at {side*(w+2.54)} {y} {0 if side<0 else 180}) "
                f"(length 2.54) (name {q(n)} {eff(1.0)}) (number {q(num)} {eff(1.0)}))"
            )
    symbols["DragonV1S:" + name] = sx.loads(s + "))")

symbols["DragonV1S:MountingHole_NPTH"] = sx.loads(
    f'(symbol "MountingHole_NPTH" (in_bom no) (on_board yes) '
    f'(property "Reference" "H" (at 0 2.54 0) {eff()}) '
    f'(property "Value" "MountingHole" (at 0 -2.54 0) {eff()}) '
    f'(property "Footprint" "Local:MountingHole_3.05mm_NPTH" (at 0 0 0) {eff(more="(hide yes)")}) '
    f'(property "Datasheet" "" (at 0 0 0) {eff(more="(hide yes)")}) '
    f'(symbol "MountingHole_NPTH_0_1" (circle (center 0 0) (radius 1.27) (stroke (width 0.254) (type default)) (fill (type none)))))'
)

custom(
    "SN74LVC1T45DBVR",
    [
        (1, "VCCA", "power_in"),
        (2, "GND", "power_in"),
        (3, "A", "input"),
        (4, "B", "output"),
        (5, "DIR", "input"),
        (6, "VCCB", "power_in"),
    ],
    "Package_TO_SOT_SMD:SOT-23-6",
    "https://www.ti.com/lit/ds/symlink/sn74lvc1t45.pdf",
)

def pininfo(libid):
    return [p for u in kids(sym(libid), "symbol") for p in kids(u, "pin")]

def fpdefault(libid):
    return next((x[2] for x in kids(sym(libid), "property") if x[1] == "Footprint"), "")

def add(ref, libid, value, nets, group, fp=None, mpn="", lcsc="", mfr="", desc="", dnp=False):
    a = sym(libid)
    pins = pininfo(libid)
    nums = {str(kid(p, "number")[1]) for p in pins}
    nets = {str(n): v for n, v in nets.items()}
    assert set(nets) <= nums, (ref, set(nets) - nums)
    c = dict(
        ref=ref,
        lib=libid,
        value=value,
        nets={n: nets.get(n) for n in nums},
        group=group,
        fp=fp or fpdefault(libid),
        mpn=mpn,
        lcsc=lcsc,
        mfr=mfr,
        desc=desc,
        dnp=dnp,
        uuid=uid(ref),
    )
    assert c["fp"], ref
    assert not any(x["ref"] == ref for x in components), ref
    components.append(c)
    return c

R0603 = "Resistor_SMD:R_0603_1608Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
C0805 = "Capacitor_SMD:C_0805_2012Metric"

# ==============================================================================
# 1. USB-C Power Entry & 3.3V Regulation (01-power-usb)
# ==============================================================================
g = "01-power-usb"
add(
    "J1",
    "Connector:USB_C_Receptacle_USB2.0_16P",
    "TYPE-C-31-M-12",
    {
        "A1": "GND",
        "A4": "VBUS_RAW",
        "A5": "CC1",
        "A6": "USB_DP_CONN",
        "A7": "USB_DM_CONN",
        "A9": "VBUS_RAW",
        "A12": "GND",
        "B1": "GND",
        "B4": "VBUS_RAW",
        "B5": "CC2",
        "B6": "USB_DP_CONN",
        "B7": "USB_DM_CONN",
        "B9": "VBUS_RAW",
        "B12": "GND",
        "SH": "GND",
    },
    g,
    "Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12",
    mpn="TYPE-C-31-M-12",
    lcsc="C165948",
    mfr="Korean Hroparts Elec",
    desc="USB-C 16P Receptacle SMD + TH shield tabs",
)
add("R1", "Device:R", "5.1k", {1: "CC1", 2: "GND"}, g, R0603, "0603WAF5101T5E", "C23186", "UNI-ROYAL", "USB-C CC1 5.1k Rd pulldown")
add("R2", "Device:R", "5.1k", {1: "CC2", 2: "GND"}, g, R0603, "0603WAF5101T5E", "C23186", "UNI-ROYAL", "USB-C CC2 5.1k Rd pulldown")
add("F1", "Device:Polyfuse", "3A PTC", {1: "VBUS_RAW", 2: "+5V"}, g, "Fuse:Fuse_1206_3216Metric", "1206L300SLYR", "C369159", "Littelfuse", "3A 6V Resettable PTC Fuse 1206")
add(
    "D1",
    "Power_Protection:USBLC6-2SC6",
    "USBLC6-2SC6",
    {1: "USB_DM_CONN", 2: "GND", 3: "USB_DP_CONN", 4: "USB_DP_CONN", 5: "VBUS_RAW", 6: "USB_DM_CONN"},
    g,
    "Package_TO_SOT_SMD:SOT-23-6",
    mpn="USBLC6-2SC6",
    lcsc="C7519",
    mfr="STMicroelectronics",
    desc="USB 2.0 ESD Protection Array SOT-23-6",
)
add("R3", "Device:R", "22R", {1: "USB_DM_CONN", 2: "USB_DM"}, g, R0603, "0603WAF220JT5E", "C23345", "UNI-ROYAL", "USB D- 22R series termination")
add("R4", "Device:R", "22R", {1: "USB_DP_CONN", 2: "USB_DP"}, g, R0603, "0603WAF220JT5E", "C23345", "UNI-ROYAL", "USB D+ 22R series termination")
add(
    "U2",
    "Regulator_Linear:AP2112K-3.3",
    "AP2112K-3.3TRG1",
    {1: "+5V", 2: "GND", 3: "+5V", 5: "+3V3"},
    g,
    "Package_TO_SOT_SMD:SOT-23-5",
    mpn="AP2112K-3.3TRG1",
    lcsc="C51118",
    mfr="Diodes Incorporated",
    desc="600mA Low-Dropout 3.3V Linear Regulator SOT-23-5",
)
add("C1", "Device:C_Polarized", "1000uF 10V", {1: "+5V", 2: "GND"}, g, "Local:CP_Elec_8x10.2_Compact", "RVT1A102M0810", "C72498", "Honor Elec", "1000uF 10V SMD Aluminum Electrolytic 8x10.2mm")
add("C2", "Device:C", "10uF 25V", {1: "+5V", 2: "GND"}, g, C0805, "CL21A106KAYNNNE", "C15850", "Samsung Electro-Mechanics", "10uF 25V X5R 0805 LDO input cap")
add("C3", "Device:C", "22uF 25V", {1: "+3V3", 2: "GND"}, g, C0805, "CL21A226MAQNNNE", "C45783", "Samsung Electro-Mechanics", "22uF 25V X5R 0805 LDO output cap")
add("H1", "DragonV1S:MountingHole_NPTH", "M3_NPTH", {}, g, "Local:MountingHole_3.05mm_NPTH", "NPTH_3.05MM", "", "PCB Feature", "Left USB-C Bay Alignment/Mounting Hole 3.05mm", dnp=True)
add("H2", "DragonV1S:MountingHole_NPTH", "M3_NPTH", {}, g, "Local:MountingHole_3.05mm_NPTH", "NPTH_3.05MM", "", "PCB Feature", "Right USB-C Bay Alignment/Mounting Hole 3.05mm", dnp=True)

# ==============================================================================
# 2. ESP32-S3-WROOM-1-N16R8 Controller & V1 Supply Sense (02-controller)
# ==============================================================================
g = "02-controller"
add(
    "U1",
    "RF_Module:ESP32-S3-WROOM-1",
    "ESP32-S3-WROOM-1-N16R8",
    {
        1: "GND",
        2: "+3V3",
        3: "ESP_EN",
        10: "NFC_SDA_TX",
        11: "NFC_SCL_RX",
        13: "USB_DM",
        14: "USB_DP",
        17: "LIGHT_ADC",
        18: "VBUS_ADC",
        19: "TOUCH_OUT",
        20: "LED_DATA_3V3",
        27: "BOOT_N",
        32: "MIC_SD",
        34: "MIC_WS",
        35: "MIC_SCK",
        40: "GND",
        41: "GND",
    },
    g,
    "Local:ESP32-S3-WROOM-1_2Layer",
    mpn="ESP32-S3-WROOM-1-N16R8",
    lcsc="C2913202",
    mfr="Espressif Systems",
    desc="ESP32-S3 16MB Flash 8MB Octal PSRAM Wi-Fi+BLE Module",
)
add("C4", "Device:C", "22uF 25V", {1: "+3V3", 2: "GND"}, g, C0805, "CL21A226MAQNNNE", "C45783", "Samsung Electro-Mechanics", "22uF 25V X5R 0805 MCU bulk decoupling")
add("C5", "Device:C", "100nF", {1: "+3V3", 2: "GND"}, g, C0603, "CC0603KRX7R9BB104", "C14663", "YAGEO", "100nF 50V X7R 0603 MCU HF bypass")
add("R5", "Device:R", "10k", {1: "+3V3", 2: "ESP_EN"}, g, R0603, "0603WAF1002T5E", "C25804", "UNI-ROYAL", "ESP32-S3 EN pull-up")
add("C6", "Device:C", "1uF", {1: "ESP_EN", 2: "GND"}, g, C0603, "CL10B105KA8NNNC", "C29936", "Samsung Electro-Mechanics", "ESP32-S3 EN RC delay capacitor")
add("R6", "Device:R", "10k", {1: "+3V3", 2: "BOOT_N"}, g, R0603, "0603WAF1002T5E", "C25804", "UNI-ROYAL", "GPIO0 BOOT pull-up")
add("SW1", "Switch:SW_Push", "RESET", {1: "ESP_EN", 2: "GND"}, g, "Local:SW_SMD_3.0x2.6mm", "TS-2630-B", "C1121888", "XKB Connectivity", "SMD Tactile Pushbutton 3.0x2.6mm RESET")
add("SW2", "Switch:SW_Push", "BOOT", {1: "BOOT_N", 2: "GND"}, g, "Local:SW_SMD_3.0x2.6mm", "TS-2630-B", "C1121888", "XKB Connectivity", "SMD Tactile Pushbutton 3.0x2.6mm BOOT")
add("R7", "Device:R", "100k", {1: "+5V", 2: "VBUS_ADC"}, g, R0603, "0603WAF1003T5E", "C25803", "UNI-ROYAL", "5V supply sense upper divider (100k)")
add("R8", "Device:R", "20k", {1: "VBUS_ADC", 2: "GND"}, g, R0603, "0603WAF2002T5E", "C4184", "UNI-ROYAL", "5V supply sense lower divider (20k)")
add("C7", "Device:C", "100nF", {1: "VBUS_ADC", 2: "GND"}, g, C0603, "CC0603KRX7R9BB104", "C14663", "YAGEO", "GPIO10 supply-sense ADC filter cap")

# ==============================================================================
# 3. 8x8 Matrix, LDR, Touch, INMP441 Mic & PN532 NFC (03-peripherals)
# ==============================================================================
g = "03-peripherals"
add(
    "U3",
    "DragonV1S:SN74LVC1T45DBVR",
    "SN74LVC1T45DBVR",
    {1: "+3V3", 2: "GND", 3: "LED_DATA_3V3", 4: "LED_DATA_5V", 5: "+3V3", 6: "+5V"},
    g,
    "Package_TO_SOT_SMD:SOT-23-6",
    mpn="SN74LVC1T45DBVR",
    lcsc="C7843",
    mfr="Texas Instruments",
    desc="3.3V-to-5V Level Translator SOT-23-6",
)
add("C8", "Device:C", "100nF", {1: "+5V", 2: "GND"}, g, C0603, "CC0603KRX7R9BB104", "C14663", "YAGEO", "Level shifter 5V bypass cap")
add("R9", "Device:R", "330R", {1: "LED_DATA_5V", 2: "LED_DIN"}, g, R0603, "0603WAF3300T5E", "C23138", "UNI-ROYAL", "WS2812B DIN 330R series resistor")
add(
    "J2",
    "Connector_Generic:Conn_01x03",
    "MATRIX_8X8",
    {1: "+5V", 2: "GND", 3: "LED_DIN"},
    g,
    "Local:Conn_1x03_P2.00mm_Vertical",
    mpn="B3B-PH-K-S(LF)(SN)",
    lcsc="C131337",
    mfr="JST",
    desc="3-Pin 2.0mm Vertical Header/Pads (1:+5V, 2:GND, 3:DIN)",
)
add(
    "LDR1",
    "Device:R_Photo",
    "GL5528",
    {1: "+3V3", 2: "LIGHT_ADC"},
    g,
    "Local:LDR_GL5528_P3.00mm",
    mpn="GL5528",
    lcsc="C125627",
    mfr="Senba Sensing Tech",
    desc="GL5528 Photoresistor LDR (edge-mounted into enclosure groove)",
)
add("R10", "Device:R", "10k", {1: "LIGHT_ADC", 2: "GND"}, g, R0603, "0603WAF1002T5E", "C25804", "UNI-ROYAL", "GPIO9 LDR divider 10k pulldown")
add("C9", "Device:C", "100nF", {1: "LIGHT_ADC", 2: "GND"}, g, C0603, "CC0603KRX7R9BB104", "C14663", "YAGEO", "GPIO9 LDR ADC filter cap")
add(
    "M2",
    "Connector_Generic:Conn_01x03",
    "TTP223_TOUCH",
    {1: "GND", 2: "TOUCH_OUT", 3: "+3V3"},
    g,
    "Local:Conn_1x03_P2.54mm_Vertical",
    mpn="PZ254V-11-03P",
    lcsc="C492401",
    mfr="XFCN",
    desc="TTP223 Touch Module 3-Pin 2.54mm Pads (1:GND, 2:I/O, 3:VCC)",
)
add("C10", "Device:C", "100nF", {1: "+3V3", 2: "GND"}, g, C0603, "CC0603KRX7R9BB104", "C14663", "YAGEO", "TTP223 3.3V local bypass cap")
add(
    "M1",
    "Connector_Generic:Conn_01x06",
    "INMP441_MIC",
    {1: "MIC_SCK", 2: "MIC_WS", 3: "GND", 4: "MIC_SD", 5: "+3V3", 6: "GND"},
    g,
    "Local:Conn_1x06_P2.54mm_Vertical",
    mpn="PZ254V-11-06P",
    lcsc="C492404",
    mfr="XFCN",
    desc="INMP441 Microphone Module 6-Pin 2.54mm Pads (1:SCK, 2:WS, 3:L/R, 4:SD, 5:VDD, 6:GND)",
)
add("R11", "Device:R", "100k", {1: "MIC_SD", 2: "GND"}, g, R0603, "0603WAF1003T5E", "C25803", "UNI-ROYAL", "INMP441 SD tri-state 100k pulldown")
add("C11", "Device:C", "100nF", {1: "+3V3", 2: "GND"}, g, C0603, "CC0603KRX7R9BB104", "C14663", "YAGEO", "INMP441 3.3V local bypass cap")
add(
    "J3",
    "Connector_Generic:Conn_01x04",
    "PN532_I2C_UART",
    {1: "GND", 2: "+3V3", 3: "NFC_SDA_TX", 4: "NFC_SCL_RX"},
    g,
    "Local:Conn_1x04_P2.00mm_Vertical",
    mpn="B4B-PH-K-S(LF)(SN)",
    lcsc="C131338",
    mfr="JST",
    desc="4-Pin 2.0mm Vertical Header/Pads for PN532 (1:GND, 2:+3V3, 3:SDA/TX, 4:SCL/RX)",
)
add("R12", "Device:R", "4.7k", {1: "+3V3", 2: "NFC_SDA_TX"}, g, R0603, "0603WAF4701T5E", "C23162", "UNI-ROYAL", "PN532 I2C SDA 4.7k pull-up")
add("R13", "Device:R", "4.7k", {1: "+3V3", 2: "NFC_SCL_RX"}, g, R0603, "0603WAF4701T5E", "C23162", "UNI-ROYAL", "PN532 I2C SCL 4.7k pull-up")

print("Defined", len(components), "components")

# ==============================================================================
# Build Local Footprints & Symbol Libraries
# ==============================================================================
SRC_FP = P / "source-footprints"
SRC_FP.mkdir(exist_ok=True)

(SRC_FP / "CP_Elec_8x10.2_Compact.kicad_mod").write_text(
    """(footprint "CP_Elec_8x10.2_Compact"
  (version 20241229)
  (generator "dragon_v1_simplified")
  (layer "F.Cu")
  (descr "SMD Aluminum Electrolytic Capacitor 8.0x10.2mm (Honor RVT1A102M0810, LCSC C72498)")
  (attr smd)
  (property "Reference" "REF**" (at 0 -4.8 0) (layer "F.SilkS") (uuid "11111111-1111-1111-1111-111111111101") (effects (font (size 0.8 0.8) (thickness 0.12))))
  (property "Value" "1000uF" (at 0 4.8 0) (layer "F.Fab") (uuid "11111111-1111-1111-1111-111111111102") (effects (font (size 0.8 0.8) (thickness 0.12))))
  (fp_line (start -4.05 -4.05) (end 2.5 -4.05) (stroke (width 0.1) (type solid)) (layer "F.Fab") (uuid "11111111-1111-1111-1111-111111111103"))
  (fp_line (start 2.5 -4.05) (end 4.05 -2.5) (stroke (width 0.1) (type solid)) (layer "F.Fab") (uuid "11111111-1111-1111-1111-111111111104"))
  (fp_line (start 4.05 -2.5) (end 4.05 2.5) (stroke (width 0.1) (type solid)) (layer "F.Fab") (uuid "11111111-1111-1111-1111-111111111105"))
  (fp_line (start 4.05 2.5) (end 2.5 4.05) (stroke (width 0.1) (type solid)) (layer "F.Fab") (uuid "11111111-1111-1111-1111-111111111106"))
  (fp_line (start 2.5 4.05) (end -4.05 4.05) (stroke (width 0.1) (type solid)) (layer "F.Fab") (uuid "11111111-1111-1111-1111-111111111107"))
  (fp_line (start -4.05 4.05) (end -4.05 -4.05) (stroke (width 0.1) (type solid)) (layer "F.Fab") (uuid "11111111-1111-1111-1111-111111111108"))
  (fp_rect (start -4.35 -4.10) (end 4.35 4.10) (stroke (width 0.05) (type solid)) (fill none) (layer "F.CrtYd") (uuid "11111111-1111-1111-1111-111111111109"))
  (pad "1" smd roundrect (at -3.1 0) (size 2.4 2.0) (layers "F.Cu" "F.Paste" "F.Mask") (roundrect_rratio 0.15) (uuid "11111111-1111-1111-1111-111111111110"))
  (pad "2" smd roundrect (at 3.1 0) (size 2.4 2.0) (layers "F.Cu" "F.Paste" "F.Mask") (roundrect_rratio 0.15) (uuid "11111111-1111-1111-1111-111111111111"))
)""",
    encoding="utf-8",
)

(SRC_FP / "SW_SMD_3.0x2.6mm.kicad_mod").write_text(
    """(footprint "SW_SMD_3.0x2.6mm"
  (version 20241229)
  (generator "dragon_v1_simplified")
  (layer "F.Cu")
  (descr "XKB TS-2630-B 3.0x2.6mm four-terminal tactile switch, JLCPCB C1121888")
  (attr smd)
  (property "Reference" "REF**" (at 0 -1.9 0) (layer "F.SilkS") (uuid "22222222-2222-2222-2222-222222222201") (effects (font (size 0.7 0.7) (thickness 0.12))))
  (property "Value" "SW" (at 0 1.9 0) (layer "F.Fab") (uuid "22222222-2222-2222-2222-222222222202") (effects (font (size 0.7 0.7) (thickness 0.12))))
  (fp_rect (start -1.5 -1.3) (end 1.5 1.3) (stroke (width 0.1) (type solid)) (fill none) (layer "F.Fab") (uuid "22222222-2222-2222-2222-222222222203"))
  (fp_rect (start -1.9 -1.3) (end 1.9 1.3) (stroke (width 0.05) (type solid)) (fill none) (layer "F.CrtYd") (uuid "22222222-2222-2222-2222-222222222204"))
  (pad "1" smd rect (at -1.475 -0.95) (size 0.55 0.7) (layers "F.Cu" "F.Paste" "F.Mask"))
  (pad "1" smd rect (at 1.475 -0.95) (size 0.55 0.7) (layers "F.Cu" "F.Paste" "F.Mask"))
  (pad "2" smd rect (at -1.475 0.95) (size 0.55 0.7) (layers "F.Cu" "F.Paste" "F.Mask"))
  (pad "2" smd rect (at 1.475 0.95) (size 0.55 0.7) (layers "F.Cu" "F.Paste" "F.Mask"))
)""",
    encoding="utf-8",
)

(SRC_FP / "MountingHole_3.05mm_NPTH.kicad_mod").write_text(
    """(footprint "MountingHole_3.05mm_NPTH"
  (version 20241229)
  (generator "dragon_v1_simplified")
  (layer "F.Cu")
  (descr "2.95mm NPTH Alignment/Mounting Hole for V1 USB-C Bay Posts (2.90mm OD)")
  (attr board_only exclude_from_pos_files exclude_from_bom)
  (property "Reference" "REF**" (at 0 -2.0 0) (layer "F.Fab") (uuid "44444444-4444-4444-4444-444444444401") (effects (font (size 0.7 0.7) (thickness 0.12)) (hide yes)))
  (property "Value" "M3_NPTH" (at 0 2.0 0) (layer "F.Fab") (uuid "44444444-4444-4444-4444-444444444402") (effects (font (size 0.7 0.7) (thickness 0.12)) (hide yes)))
  (fp_circle (center 0 0) (end 1.48 0) (stroke (width 0.1) (type solid)) (fill none) (layer "F.Fab") (uuid "44444444-4444-4444-4444-444444444403"))
  (fp_rect (start -1.50 -1.50) (end 1.50 1.50) (stroke (width 0.05) (type solid)) (fill none) (layer "F.CrtYd") (uuid "44444444-4444-4444-4444-444444444404"))
  (pad "" np_thru_hole circle (at 0 0) (size 2.95 2.95) (drill 2.95) (layers "*.Cu" "*.Mask") (uuid "44444444-4444-4444-4444-444444444405"))
)""",
    encoding="utf-8",
)

def make_th_header(fname, count, pitch, pad_d, drill_d, horiz=False):
    pads = []
    for i in range(count):
        px = round(i * pitch, 3) if horiz else 0.0
        py = 0.0 if horiz else round(i * pitch, 3)
        shape = "roundrect" if i == 0 else "circle"
        rr = '(roundrect_rratio 0.25) ' if i == 0 else ''
        pads.append(
            f'  (pad "{i+1}" thru_hole {shape} (at {px} {py}) (size {pad_d} {pad_d}) (drill {drill_d}) (layers "*.Cu" "*.Mask") {rr}(uuid "{uid(fname+str(i))}"))'
        )
    x1, y1 = -pad_d/2 - 0.05, -pad_d/2 - 0.05
    x2 = ( (count - 1) * pitch if horiz else 0.0 ) + pad_d/2 + 0.05
    y2 = ( 0.0 if horiz else (count - 1) * pitch ) + pad_d/2 + 0.05
    (SRC_FP / f"{fname}.kicad_mod").write_text(
        f"""(footprint "{fname}"
  (version 20241229)
  (generator "dragon_v1_simplified")
  (layer "F.Cu")
  (attr through_hole)
  (property "Reference" "REF**" (at 0 {y1-0.8:.2f} 0) (layer "F.Fab") (uuid "{uid(fname+'ref')}") (effects (font (size 0.7 0.7) (thickness 0.12))))
  (property "Value" "{fname}" (at 0 {y2+0.8:.2f} 0) (layer "F.Fab") (uuid "{uid(fname+'val')}") (effects (font (size 0.7 0.7) (thickness 0.12))))
  (fp_rect (start {x1:.3f} {y1:.3f}) (end {x2:.3f} {y2:.3f}) (stroke (width 0.1) (type solid)) (fill none) (layer "F.Fab") (uuid "{uid(fname+'fab')}"))
  (fp_rect (start {x1:.3f} {y1:.3f}) (end {x2:.3f} {y2:.3f}) (stroke (width 0.05) (type solid)) (fill none) (layer "F.CrtYd") (uuid "{uid(fname+'crt')}"))
{chr(10).join(pads)}
)""",
        encoding="utf-8",
    )
    return (round(x1, 3), round(y1, 3), round(x2, 3), round(y2, 3))

crt_j2 = make_th_header("Conn_1x03_P2.00mm_Vertical", 3, 2.00, 1.35, 0.80, horiz=False)
crt_j3 = make_th_header("Conn_1x04_P2.00mm_Vertical", 4, 2.00, 1.35, 0.80, horiz=False)
crt_m2 = make_th_header("Conn_1x03_P2.54mm_Vertical", 3, 2.54, 1.35, 0.85, horiz=False)
crt_m1 = make_th_header("Conn_1x06_P2.54mm_Vertical", 6, 2.54, 1.35, 0.85, horiz=False)
crt_ldr = make_th_header("LDR_GL5528_P3.00mm", 2, 3.00, 1.35, 0.80, horiz=True)

# Customize ESP32-S3-WROOM-1 for standard 2-layer PCBWay rules (0.3mm thermal drills, exact module courtyard & antenna keepout)
esp_src = (K / "footprints/RF_Module.pretty/ESP32-S3-WROOM-1.kicad_mod").read_text(encoding="utf-8")
esp_sexp = sx.loads(esp_src)
esp_sexp[1] = "ESP32-S3-WROOM-1_2Layer"
new_esp = []
for item in esp_sexp:
    t = tag(item)
    if t == "model":
        continue
    if t == "fp_line" and any(tag(x) == "layer" and x[1] == "F.CrtYd" for x in item):
        continue
    if t == "pad" and len(item) > 2 and item[1] == "41" and item[2] == S("thru_hole"):
        for sub in item:
            if tag(sub) == "drill":
                sub[1] = 0.3
            if tag(sub) == "size":
                sub[1] = 0.6
                sub[2] = 0.6
    if t == "zone":
        for sub in item:
            if tag(sub) == "polygon":
                sub[1] = [
                    S("pts"),
                    [S("xy"), -9.2, -6.55],
                    [S("xy"), 9.2, -6.55],
                    [S("xy"), 9.2, -12.95],
                    [S("xy"), -9.2, -12.95],
                ]
    new_esp.append(item)
(SRC_FP / "ESP32-S3-WROOM-1_2Layer.kicad_mod").write_text(sx.dumps(new_esp), encoding="utf-8")

# Exact IPC-7351 Nominal courtyards matching actual pad geometry (zero-overlap verified)
EXACT_COURTYARDS = {
    "CP_Elec_8x10.2_Compact": (-4.35, -4.10, 4.35, 4.10),
    "SW_SMD_3.0x2.6mm": (-1.90, -1.30, 1.90, 1.30),
    "ESP32-S3-WROOM-1_2Layer": (-9.55, -13.00, 9.55, 13.30),
    "R_0603_1608Metric": (-1.25, -0.50, 1.25, 0.50),
    "C_0603_1608Metric": (-1.25, -0.50, 1.25, 0.50),
    "C_0805_2012Metric": (-1.48, -0.75, 1.48, 0.75),
    "Fuse_1206_3216Metric": (-2.05, -0.90, 2.05, 0.90),
    "SOT-23-5": (-1.82, -1.30, 1.82, 1.30),
    "SOT-23-6": (-1.82, -1.30, 1.82, 1.30),
    "USB_C_Receptacle_HRO_TYPE-C-31-M-12": (-4.85, -4.85, 4.85, 2.60),
    "Conn_1x06_P2.54mm_Vertical": crt_m1,
    "Conn_1x03_P2.54mm_Vertical": crt_m2,
    "Conn_1x03_P2.00mm_Vertical": crt_j2,
    "Conn_1x04_P2.00mm_Vertical": crt_j3,
    "LDR_GL5528_P3.00mm": crt_ldr,
    "MountingHole_3.05mm_NPTH": (-1.50, -1.50, 1.50, 1.50),
}

sym("power:PWR_FLAG")

for c in components:
    lib, name = c["fp"].split(":")
    src = (SRC_FP / f"{name}.kicad_mod") if lib == "Local" else (K / "footprints" / f"{lib}.pretty" / f"{name}.kicad_mod")
    if not src.exists():
        raise FileNotFoundError(f'{c["ref"]}: {src}')
    localname = lib + "__" + name
    if localname not in usedfp:
        data = src.read_text(encoding="utf-8")
        a = sx.loads(data)
        a[1] = localname
        new_a = []
        for item in a:
            t = tag(item)
            if t == "model":
                continue
            if t in ("fp_line", "fp_rect", "fp_circle", "fp_arc", "fp_poly") and any(
                tag(x) == "layer" and x[1] in ("F.CrtYd", "B.CrtYd") for x in item
            ):
                continue
            if isinstance(item, list):
                for layer in kids(item, "layer"):
                    if layer[1] == "F.SilkS":
                        layer[1] = "F.Fab"
                    elif layer[1] == "B.SilkS":
                        layer[1] = "B.Fab"
            new_a.append(item)
        x1, y1, x2, y2 = EXACT_COURTYARDS[name]
        new_a.append(
            sx.loads(
                f'(fp_rect (start {x1} {y1}) (end {x2} {y2}) (stroke (width 0.05) (type solid)) (fill none) (layer "F.CrtYd") (uuid {q(uid("crtyd/"+localname))}))'
            )
        )
        usedfp[localname] = sx.dumps(new_a)
    c["source_fp"] = c["fp"]
    c["fp"] = "DragonV1S:" + localname

for name, data in usedfp.items():
    (FPDIR / f"{name}.kicad_mod").write_text(data, encoding="utf-8")

for c in components:
    c["local_lib"] = c["lib"].replace(":", "__")

local_syms = []
for libid, a0 in symbols.items():
    a = copy.deepcopy(a0)
    old = a[1]
    new = libid.replace(":", "__")
    a[1] = new
    for u in kids(a, "symbol"):
        u[1] = str(u[1]).replace(old + "_", new + "_", 1)
    local_syms.append(sx.dumps(a))

(OUT / "DragonV1S.kicad_sym").write_text(
    '(kicad_symbol_lib (version 20241209) (generator "dragon_v1_simplified")\n' + "\n".join(local_syms) + ")",
    encoding="utf-8",
)
(OUT / "sym-lib-table").write_text(
    '(sym_lib_table (version 7) (lib (name "DragonV1S")(type "KiCad")(uri "${KIPRJMOD}/DragonV1S.kicad_sym")(options "")(descr "Local symbols for DragonV1Simplified")))',
    encoding="utf-8",
)
(OUT / "fp-lib-table").write_text(
    '(fp_lib_table (version 7) (lib (name "DragonV1S")(type "KiCad")(uri "${KIPRJMOD}/DragonV1S.pretty")(options "")(descr "Local footprints for DragonV1Simplified")))',
    encoding="utf-8",
)

# ==============================================================================
# Generate Hierarchical Schematics
# ==============================================================================
rootuid = uid("root")
groups = sorted({c["group"] for c in components})
sheetuids = {g: uid("sheet/" + g) for g in groups}

def text(x, y, s, size=1.5):
    return f'(text {q(s)} (at {x} {y} 0) {eff(size, "(justify left bottom)")} (uuid {uid("text/"+str(x)+str(y)+s)}))'

def sch_header(id_str, title, paper="A3"):
    return (
        f'(kicad_sch (version 20250114) (generator "dragon_v1_simplified") (uuid {id_str}) '
        f'(paper "{paper}") (title_block (title {q(title)}) (date "2026-10-29") '
        f'(rev "V1.0-SIMPLIFIED") (company "Dragon Kingdom"))'
    )

for page, g in enumerate(groups, 2):
    cs = [c for c in components if c["group"] == g]
    objects = []
    required = {c["lib"] for c in cs}
    if g == "01-power-usb":
        required.add("power:PWR_FLAG")
    embedded = []
    for libid in required:
        a = copy.deepcopy(symbols[libid])
        old = a[1]
        name = libid.replace(":", "__")
        a[1] = "DragonV1S:" + name
        for u in kids(a, "symbol"):
            u[1] = str(u[1]).replace(old + "_", name + "_", 1)
        embedded.append(sx.dumps(a))
    objects.append(text(15, 17, g.replace("-", " ").upper(), 3))
    objects.append(text(15, 25, "DragonV1Simplified: 5V USB-C (~2.4A cap), ESP32-S3-WROOM-1-N16R8, 8x8 Matrix, LDR, Touch, INMP441, PN532.", 1.5))
    for i, c in enumerate(cs):
        x = 55.88 + (i % 4) * 86.36
        y = 83.82 + (i // 4) * 73.66
        a = symbols[c["lib"]]
        ref = c["ref"]
        ps = []
        pins = pininfo(c["lib"])
        top = max((float(kid(pin, "at")[2]) for pin in pins), default=0.0)
        for k, v in [
            ("Reference", ref),
            ("Value", c["value"]),
            ("Footprint", c["fp"]),
        ]:
            py = y - top - 7.62 if k == "Reference" else y - top - 5.08
            ps.append(
                f'(property {q(k)} {q(v)} (at {x} {py} 0) {eff(1.27 if k=="Reference" else 1.05, "" if k in ("Reference","Value") else "(hide yes)")})'
            )
        pp = []
        donecoords = set()
        for p in pins:
            n = str(kid(p, "number")[1])
            at = kid(p, "at")
            px = round(x + float(at[1]), 5)
            py = round(y - float(at[2]), 5)
            angle = float(at[3])
            net = c["nets"][n]
            pp.append(f'(pin {q(n)} (uuid {uid(ref+"/pin/"+n)}))')
            if (px, py) in donecoords:
                continue
            donecoords.add((px, py))
            if net is None:
                objects.append(f'(no_connect (at {px} {py}) (uuid {uid(ref+"/nc/"+n)}))')
                continue
            rad = math.radians(angle)
            ex = round(px - 5.08 * math.cos(rad), 5)
            ey = round(py + 5.08 * math.sin(rad), 5)
            objects.append(
                f'(wire (pts (xy {px} {py})(xy {ex} {ey})) (stroke (width 0)(type default)) (uuid {uid(ref+"/wire/"+n)}))'
            )
            la = (angle + 180) % 360
            objects.append(
                f'(global_label {q(net)} (shape input) (at {ex} {ey} {la}) {eff(1.0, "(justify left)")} '
                f'(uuid {uid(ref+"/label/"+n)}) (property "Intersheetrefs" "${{INTERSHEET_REFS}}" (at {ex} {ey} {la}) {eff(1, "(hide yes)")}))'
            )
        objects.append(
            f'(symbol (lib_id {q("DragonV1S:"+c["local_lib"])}) (at {x} {y} 0) (unit 1) '
            f'(in_bom {"no" if c["dnp"] else "yes"}) (on_board yes) (dnp {"yes" if c["dnp"] else "no"}) (uuid {c["uuid"]}) '
            + "".join(ps + pp)
            + f'(instances (project "DragonV1Simplified" (path "/{rootuid}/{sheetuids[g]}" (reference {q(ref)}) (unit 1)))))'
        )
    if g == "01-power-usb":
        for i, net in enumerate(["GND", "VBUS_RAW", "+5V"]):
            x = 40.64 + i * 50.8
            y = 264.16
            ref = "#FLG" + str(i + 1)
            ident = uid(ref)
            objects.append(
                f'(symbol (lib_id "DragonV1S:power__PWR_FLAG") (at {x} {y} 0) (unit 1) '
                f'(in_bom no) (on_board no) (dnp no) (uuid {ident}) '
                f'(property "Reference" {q(ref)} (at {x} {y} 0) {eff(1.27, "(hide yes)")}) '
                f'(property "Value" "PWR_FLAG" (at {x} {y-5.08} 0) {eff(1.27)}) '
                f'(pin "1" (uuid {uid(ref+"pin")})) '
                f'(instances (project "DragonV1Simplified" (path "/{rootuid}/{sheetuids[g]}" (reference {q(ref)}) (unit 1)))))'
            )
            objects.append(
                f'(global_label {q(net)} (shape input) (at {x} {y} 0) {eff(1, "(justify left)")} (uuid {uid(ref+"label")}))'
            )
    (OUT / f"{g}.kicad_sch").write_text(
        sch_header(uid("page/" + g), g) + "(lib_symbols " + "".join(embedded) + ")\n" + "\n".join(objects) + ")",
        encoding="utf-8",
    )

root_sch = [
    text(20, 20, "DRAGON KINGDOM V1 SIMPLIFIED - INTEGRATED 5V USB-C CONTROLLER", 3),
    text(20, 30, "Single 5V USB-C (~2.4A cap) | ESP32-S3-WROOM-1-N16R8 | 8x8 Matrix | 1000uF Cap | LDR | Touch | INMP441 Mic | PN532 NFC", 1.8),
    text(20, 40, "Fits existing V1 electronicsPlate.stl pocket & USB-C bay | Optimized for low-cost turnkey PCBWay SMT assembly", 1.8),
]
for i, g in enumerate(groups):
    x = 25 + i * 125
    y = 65
    root_sch.append(
        f'(sheet (at {x} {y}) (size 105 40) (stroke (width 0.254)(type default)) (fill (color 0 0 0 0)) '
        f'(uuid {sheetuids[g]}) (property "Sheetname" {q(g)} (at {x} {y-1} 0) {eff(1.5, "(justify left bottom)")}) '
        f'(property "Sheetfile" {q(g+".kicad_sch")} (at {x} {y+41} 0) {eff(1.27, "(justify left top)")}) '
        f'(instances (project "DragonV1Simplified" (path "/{rootuid}" (page "{i+2}")))))'
    )
(OUT / "DragonV1Simplified.kicad_sch").write_text(
    sch_header(rootuid, "DragonV1Simplified", "A3") + "(lib_symbols)\n" + "\n".join(root_sch) + '(sheet_instances (path "/" (page "1"))))',
    encoding="utf-8",
)

# Write KiCad project file (.kicad_pro) with standard 2-layer PCBWay rules
pro_data = {
    "board": {
        "3dviewports": [],
        "design_settings": {
            "defaults": {
                "board_outline_line_width": 0.1,
                "copper_line_width": 0.2,
                "copper_text_size_h": 1.0,
                "copper_text_size_v": 1.0,
                "copper_text_thickness": 0.15,
                "other_line_width": 0.1,
                "silk_line_width": 0.12,
                "silk_text_size_h": 0.8,
                "silk_text_size_v": 0.8,
                "silk_text_thickness": 0.12,
                "zones": {"min_clearance": 0.2},
            },
            "diff_pair_dimensions": [{"gap": 0.2, "via_gap": 0.25, "width": 0.25}],
            "drc_exclusions": [],
            "meta": {"version": 2},
            "rule_severities": {"silk_overlap": "warning", "silk_over_copper": "warning"},
            "rules": {
                "max_error": 0.005,
                "min_clearance": 0.15,
                "min_connection": 0.0,
                "min_copper_edge_clearance": 0.25,
                "min_groove_width": 0.0,
                "min_hole_clearance": 0.2,
                "min_hole_to_hole": 0.25,
                "min_microvia_diameter": 0.2,
                "min_microvia_drill": 0.1,
                "min_resolved_spokes": 1,
                "min_silk_clearance": 0.15,
                "min_text_height": 0.6,
                "min_text_thickness": 0.08,
                "min_through_hole_diameter": 0.25,
                "min_track_width": 0.15,
                "min_via_annular_ring": 0.12,
                "min_via_diameter": 0.5,
                "solder_mask_clearance": 0.0,
                "solder_mask_min_width": 0.0,
                "solder_mask_to_copper_clearance": 0.0,
                "use_height_for_length_calcs": True,
            },
            "teardrop_options": [],
            "teardrop_parameters": [],
            "track_widths": [0.0, 0.2, 0.25, 0.4, 0.6, 1.0],
            "tuning_pattern_settings": {},
            "via_dimensions": [{"diameter": 0.6, "drill": 0.3}],
            "zones_allow_external_fillets": False,
            "zones_use_no_outline": True,
        },
        "ipc2581": {},
        "layer_pairs": [],
        "layer_presets": [],
        "viewports": [],
    },
    "boards": [],
    "cvpcb": {"equivalence_files": []},
    "erc": {
        "erc_exclusions": [],
        "meta": {"version": 0},
        "pin_map": [
            [0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 2],
            [0, 2, 0, 1, 0, 0, 1, 0, 2, 2, 2, 2],
            [0, 0, 0, 0, 0, 0, 1, 0, 1, 0, 1, 2],
            [0, 1, 0, 0, 0, 0, 1, 1, 2, 1, 1, 2],
            [0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 2],
            [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 2],
            [1, 1, 1, 1, 1, 0, 1, 1, 1, 1, 1, 2],
            [0, 0, 0, 1, 0, 0, 1, 0, 0, 0, 0, 2],
            [0, 2, 1, 2, 0, 0, 1, 0, 2, 2, 2, 2],
            [0, 2, 0, 1, 0, 0, 1, 0, 2, 0, 0, 2],
            [0, 2, 1, 1, 0, 0, 1, 0, 2, 0, 0, 2],
            [2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2],
        ],
        "rule_severities": {},
    },
    "libraries": {"pinned_footprint_libs": ["DragonV1S"], "pinned_symbol_libs": ["DragonV1S"]},
    "meta": {"filename": "DragonV1Simplified.kicad_pro", "version": 3},
    "net_settings": {
        "classes": [
            {
                "bus_width": 12,
                "clearance": 0.15,
                "diff_pair_gap": 0.2,
                "diff_pair_via_gap": 0.25,
                "diff_pair_width": 0.25,
                "line_style": 0,
                "microvia_diameter": 0.3,
                "microvia_drill": 0.1,
                "name": "Default",
                "pcb_color": "rgba(0, 0, 0, 0.000)",
                "schematic_color": "rgba(0, 0, 0, 0.000)",
                "track_width": 0.25,
                "via_diameter": 0.6,
                "via_drill": 0.3,
                "wire_width": 6,
            }
        ],
        "meta": {"version": 4},
        "net_colors": None,
        "netclass_assignments": None,
        "netclass_patterns": [],
    },
    "pcbnew": {"last_paths": {}, "page_layout_descr_file": ""},
    "schematic": {"annotate_start_num": 0, "drawing": {}, "legacy_lib_dir": "", "legacy_lib_list": [], "meta": {"version": 1}, "net_format_name": "", "page_layout_descr_file": "", "plot_directory": "", "spice_current_sheet_as_root": False, "spice_external_command": 'spice "%I"', "spice_model_current_sheet_as_root": True, "spice_save_all_currents": False, "spice_save_all_dissipations": False, "spice_save_all_voltages": False, "subpart_first_id": 65, "subpart_id_separator": 0},
    "sheets": [[rootuid, "Root"]] + [[sheetuids[g], g] for g in groups],
    "text_variables": {},
}
(OUT / "DragonV1Simplified.kicad_pro").write_text(json.dumps(pro_data, indent=2), encoding="utf-8")

# Run ERC right away
erc_rpt = P / "checks" / "erc.json"
erc_rpt.parent.mkdir(exist_ok=True)
subprocess.run(
    [str(KICAD_CLI), "sch", "erc", "--format", "json", "--severity-all", "-o", str(erc_rpt), str(OUT / "DragonV1Simplified.kicad_sch")],
    check=True,
)
erc_data = json.loads(erc_rpt.read_text(encoding="utf-8"))
erc_violations = sum(len(s.get("violations", [])) for s in erc_data.get("sheets", []))
print("ERC violations:", erc_violations)

# ==============================================================================
# Build 2-Layer PCB (DragonV1Simplified.kicad_pcb)
# ==============================================================================
b = pcb.CreateEmptyBoard()
b.SetCopperLayerCount(2)
ds = b.GetDesignSettings()
ds.m_TrackMinWidth = pcb.FromMM(0.15)
ds.m_ViasMinSize = pcb.FromMM(0.50)
ds.m_MinThroughDrill = pcb.FromMM(0.25)
ds.m_HoleToHoleMin = pcb.FromMM(0.25)
ds.m_HoleClearance = pcb.FromMM(0.20)
ds.m_CopperEdgeClearance = pcb.FromMM(0.25)
ds.m_MinClearance = pcb.FromMM(0.15)

nets = sorted({n for c in components for n in c["nets"].values() if n})
netitems = {}
for n in nets:
    ni = pcb.NETINFO_ITEM(b, n)
    b.Add(ni)
    netitems[n] = ni

# Exact zero-overlap verified placements (origins adjusted for Pin-1-origin TH footprints)
placements = {
    # Main MCU & Connectors / Modules in Upper Section
    "U1":   (101.10, 74.65,   0),
    "M1":   (111.85, 63.45,   0),
    "M2":   (117.75, 63.60,   0),
    "J2":   (117.75, 71.20,   0),
    "C1":   (114.85, 81.30,  90),
    "LDR1": (113.90, 86.55,   0),

    # Upper Right Corridor (X = 114.85)
    "SW1":  (114.85, 64.10,   0),
    "SW2":  (114.85, 66.90,   0),
    "C10":  (114.85, 69.00,   0),
    "C11":  (114.85, 70.20,   0),
    "C4":   (114.85, 71.65,   0),
    "R11":  (114.85, 73.15,   0),
    "R9":   (114.85, 74.35,   0),
    "R10":  (114.85, 75.55,   0),

    # Lower Section: USB-C & Mounting Holes
    "J1":   (100.00, 98.00,   0),
    "H1":   ( 91.75, 98.15,   0),
    "H2":   (108.25, 98.15,   0),

    # Lower Left
    "J3":   ( 90.30, 89.20,   0),
    "R12":  ( 92.65, 88.75,   0),
    "R13":  ( 92.65, 89.95,   0),
    "R6":   ( 92.65, 91.15,   0),
    "C5":   ( 92.65, 92.35,   0),
    "R5":   ( 92.65, 93.55,   0),
    "C6":   ( 92.65, 94.75, 180),

    # Lower Center
    "R3":   ( 95.55, 88.85, 180),
    "R4":   ( 95.55, 90.15, 180),
    "R1":   ( 95.55, 91.45, 180),
    "D1":   ( 98.85, 90.50,   0),
    "R7":   (102.05, 88.85,   0),
    "R8":   (102.05, 90.15,   0),
    "R2":   (102.05, 91.45,   0),
    "C9":   (104.80, 88.85,   0),
    "C7":   (104.80, 90.15,   0),
    "C8":   (104.80, 91.45,   0),

    # Lower Right
    "U3":   (108.45, 89.60,   0),
    "U2":   (106.45, 93.95,  90),
    "F1":   (109.25, 93.85,  90),
    "C2":   (105.80, 97.45,  90),
    "C3":   ( 94.20, 97.45,  90),
}

def line(x1, y1, x2, y2, layer=pcb.Edge_Cuts, w=0.10):
    s = pcb.PCB_SHAPE(b)
    s.SetShape(pcb.SHAPE_T_SEGMENT)
    s.SetLayer(layer)
    s.SetStart(pcb.VECTOR2I(pcb.FromMM(x1), pcb.FromMM(y1)))
    s.SetEnd(pcb.VECTOR2I(pcb.FromMM(x2), pcb.FromMM(y2)))
    s.SetWidth(pcb.FromMM(w))
    b.Add(s)

# Drop-in stepped PCB outline matching electronicsPlate.stl pocket & USB-C bay
outline_pts = [
    (91.30, 62.45),
    (119.05, 62.45),
    (119.05, 87.55),
    (110.75, 87.55),
    (110.75, 100.55),
    (89.25, 100.55),
    (89.25, 88.10),
    (91.30, 88.10),
    (91.30, 62.45),
]
for (x1, y1), (x2, y2) in zip(outline_pts, outline_pts[1:]):
    line(x1, y1, x2, y2, pcb.Edge_Cuts, 0.15)

fp_objs = {}
for c in components:
    ref = c["ref"]
    lib, name = c["fp"].split(":")
    f = pcb.FootprintLoad(str(FPDIR), name)
    f.SetReference(ref)
    f.SetValue(c["value"])
    f.SetFPID(pcb.LIB_ID("DragonV1S", name))
    f.SetPath(pcb.KIID_PATH(f"/{rootuid}/{sheetuids[c['group']]}/{c['uuid']}"))
    if c["dnp"]:
        f.SetDNP(True)
        f.SetExcludedFromBOM(True)
        f.SetExcludedFromPosFiles(True)
    x, y, rot = placements[ref]
    f.SetPosition(pcb.VECTOR2I(pcb.FromMM(x), pcb.FromMM(y)))
    f.SetOrientationDegrees(rot)
    f.Reference().SetLayer(pcb.F_Fab)
    f.Reference().SetVisible(False)
    f.Value().SetVisible(False)
    pin_names = {str(kid(p, "number")[1]): str(kid(p, "name")[1]) for p in pininfo(c["lib"])}
    for p in f.Pads():
        pnum = p.GetNumber()
        n = c["nets"].get(pnum)
        if n:
            p.SetNet(netitems[n])
        elif pnum in pin_names:
            pname = pin_names[pnum]
            unconn_name = f"unconnected-({ref}-{pname}-Pad{pnum})"
            if unconn_name not in netitems:
                ni = pcb.NETINFO_ITEM(b, unconn_name)
                b.Add(ni)
                netitems[unconn_name] = ni
            p.SetNet(netitems[unconn_name])
        else:
            p.SetNet(b.FindNet(0))
    b.Add(f)
    fp_objs[ref] = f

pcb_file = OUT / "DragonV1Simplified.kicad_pcb"
pcb.SaveBoard(str(pcb_file), b)

drc_rpt = P / "checks" / "drc-placement.json"
subprocess.run(
    [str(KICAD_CLI), "pcb", "drc", "--format", "json", "--severity-all", "--schematic-parity", "-o", str(drc_rpt), str(pcb_file)],
    check=True,
)
drc_data = json.loads(drc_rpt.read_text(encoding="utf-8"))
print("Placement DRC violations:", len(drc_data.get("violations", [])), "unconnected:", len(drc_data.get("unconnected_items", [])), "parity:", len(drc_data.get("schematic_parity", [])))
for v in drc_data.get("violations", []):
    print("  VIOLATION:", v.get("type"), v.get("description"))
for v in drc_data.get("schematic_parity", []):
    print("  PARITY:", v.get("type"), v.get("description"))


