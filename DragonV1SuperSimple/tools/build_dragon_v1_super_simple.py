"""Generate DragonV1SuperSimple native KiCad 10 project, symbols, footprints,
hierarchical schematics, and initial 2-layer rectangular PCB placement.
"""
from pathlib import Path
import copy, json, math, subprocess, sys, uuid

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / ".tools/v2-python"))
import sexpdata as sx
import pcbnew as pcb

P = Path(__file__).resolve().parents[1]
K = ROOT / ".tools/KiCad/10.0/share/kicad"
KICAD_CLI = ROOT / ".tools/KiCad/10.0/bin/kicad-cli.exe"
OUT = P / "kicad"
OUT.mkdir(parents=True, exist_ok=True)
FPDIR = OUT / "DragonV1SS.pretty"
FPDIR.mkdir(exist_ok=True)

S = sx.Symbol
def tag(x): return str(x[0]) if isinstance(x, list) and x else ""
def kids(x, t): return [a for a in x if tag(a) == t]
def kid(x, t): return next(a for a in x if tag(a) == t)
def uid(s): return str(uuid.uuid5(uuid.NAMESPACE_URL, "dragon-v1-super-simple/" + s))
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

def custom_supermini_symbol():
    name = "ESP32_SuperMini_2x08"
    fp = "Local:ESP32_SuperMini_Socket_2x08"
    ds = "https://www.espressif.com/"
    # Left side in schematic = Row 2 (Pins 9..16, peripheral row)
    # Right side in schematic = Row 1 (Pins 1..8, original V1 power + sensor row)
    left_pins = [
        ("9",  "S3_TX43_C3_IO5",  "bidirectional"),
        ("10", "S3_RX44_C3_IO6",  "bidirectional"),
        ("11", "S3_IO1_C3_IO7",   "bidirectional"),
        ("12", "S3_IO2_C3_IO8",   "bidirectional"),
        ("13", "S3_IO3_C3_IO9",   "bidirectional"),
        ("14", "S3_IO4_C3_IO10",  "bidirectional"),
        ("15", "S3_IO5_C3_IO20",  "bidirectional"),
        ("16", "S3_IO6_C3_TX21",  "bidirectional"),
    ]
    right_pins = [
        ("1",  "5V",              "power_in"),
        ("2",  "GND",             "power_in"),
        ("3",  "3V3",             "power_in"),
        ("4",  "S3_IO13_C3_IO4",  "bidirectional"),
        ("5",  "S3_IO12_C3_IO3",  "bidirectional"),
        ("6",  "S3_IO11_C3_IO2",  "bidirectional"),
        ("7",  "S3_IO10_C3_IO1",  "input"),
        ("8",  "S3_IO9_C3_IO0",   "input"),
    ]
    h = 9 * 2.54 / 2
    w = 15.24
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
    for side, ps in [(-1, left_pins), (1, right_pins)]:
        for i, (num, n, typ) in enumerate(ps):
            y = h - 2.54 * (i + 1)
            s += (
                f"(pin {typ} line (at {side*(w+2.54)} {y} {0 if side<0 else 180}) "
                f"(length 2.54) (name {q(n)} {eff(1.0)}) (number {q(num)} {eff(1.0)}))"
            )
    symbols["DragonV1SS:" + name] = sx.loads(s + "))")

custom_supermini_symbol()

symbols["DragonV1SS:MountingHole_NPTH"] = sx.loads(
    f'(symbol "MountingHole_NPTH" (in_bom no) (on_board yes) '
    f'(property "Reference" "H" (at 0 2.54 0) {eff()}) '
    f'(property "Value" "MountingHole" (at 0 -2.54 0) {eff()}) '
    f'(property "Footprint" "Local:MountingHole_3.05mm_NPTH" (at 0 0 0) {eff(more="(hide yes)")}) '
    f'(property "Datasheet" "" (at 0 0 0) {eff(more="(hide yes)")}) '
    f'(symbol "MountingHole_NPTH_0_1" (circle (center 0 0) (radius 1.27) (stroke (width 0.254) (type default)) (fill (type none)))))'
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

# ==============================================================================
# 1. USB-C 5V Power Entry & 1000uF Reservoir (01-power-usb)
# ==============================================================================
g = "01-power-usb"
add(
    "J1",
    "Connector:USB_C_Receptacle_USB2.0_16P",
    "TYPE-C-31-M-12",
    {
        "A1": "GND",
        "A4": "+5V",
        "A5": "CC1",
        "A6": None,
        "A7": None,
        "A8": None,
        "A9": "+5V",
        "A12": "GND",
        "B1": "GND",
        "B4": "+5V",
        "B5": "CC2",
        "B6": None,
        "B7": None,
        "B8": None,
        "B9": "+5V",
        "B12": "GND",
        "SH": "GND",
    },
    g,
    "Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12",
    mpn="TYPE-C-31-M-12",
    lcsc="C165948",
    mfr="Korean Hroparts Elec",
    desc="USB-C 16P Receptacle SMD + TH shield tabs (5V 2.4-3A Power Input)",
)
add("R1", "Device:R", "5.1k", {1: "CC1", 2: "GND"}, g, R0603, "0603WAF5101T5E", "C23186", "UNI-ROYAL", "USB-C CC1 5.1k Rd pulldown")
add("R2", "Device:R", "5.1k", {1: "CC2", 2: "GND"}, g, R0603, "0603WAF5101T5E", "C23186", "UNI-ROYAL", "USB-C CC2 5.1k Rd pulldown")
add("C1", "Device:C_Polarized", "1000uF 10V", {1: "+5V", 2: "GND"}, g, "Local:CP_Elec_8x10.2_Compact", "VT1A102M0810", "C311227", "ROQANG", "1000uF 10V SMD Aluminum Electrolytic 8x10.2mm")
add(
    "J6",
    "Connector_Generic:Conn_01x02",
    "PWR_5V_7A",
    {1: "+5V", 2: "GND"},
    g,
    "Local:Conn_1x02_P3.96mm_7A_THT",
    mpn="DIRECT SOLDER WIRES",
    lcsc="",
    mfr="",
    desc="2-Pin 3.96mm Pitch Heavy-Duty 7A 5V Direct Injection Through-Hole Pads on Right Edge (1:+5V top, 2:GND bot)",
)
add("H1", "DragonV1SS:MountingHole_NPTH", "M3_NPTH", {}, g, "Local:MountingHole_3.05mm_NPTH", "NPTH_2.95MM", "", "PCB Feature", "Left USB-C Bay Alignment/Mounting Hole 2.95mm", dnp=True)
add("H2", "DragonV1SS:MountingHole_NPTH", "M3_NPTH", {}, g, "Local:MountingHole_3.05mm_NPTH", "NPTH_2.95MM", "", "PCB Feature", "Right USB-C Bay Alignment/Mounting Hole 2.95mm", dnp=True)

# ==============================================================================
# 2. External ESP32-S3 / C3 SuperMini Socket & V1 Dividers (02-supermini-sensors)
# ==============================================================================
g = "02-supermini-sensors"
add(
    "U1",
    "DragonV1SS:ESP32_SuperMini_2x08",
    "ESP32_S3_C3_SuperMini",
    {
        "1":  "+5V",
        "2":  "GND",
        "3":  "+3V3",
        "4":  None,          # S3 GPIO13 / C3 GPIO4 unused (matches original V1 J1.4)
        "5":  "LED_DATA",    # S3 GPIO12 / C3 GPIO3 -> R3 330R -> Matrix DIN
        "6":  "TOUCH_OUT",   # S3 GPIO11 / C3 GPIO2 -> J3 Touch I/O
        "7":  "VBUS_ADC",    # S3 GPIO10 / C3 GPIO1 -> 100k/20k 5V sense divider
        "8":  "LIGHT_ADC",   # S3 GPIO9  / C3 GPIO0 -> LDR1/10k ambient light divider
        "9":  None,          # S3 TX(43) / C3 GPIO5 unused (keeps S3 UART0 TX free)
        "10": None,          # S3 RX(44) / C3 GPIO6 unused (keeps S3 UART0 RX free)
        "11": "MIC_SCK",     # S3 GPIO1  / C3 GPIO7 -> J5 INMP441 SCK
        "12": "NFC_SDA_TX",  # S3 GPIO2  / C3 GPIO8 -> J4 PN532 SDA/TX (4.7k pull-up)
        "13": "NFC_SCL_RX",  # S3 GPIO3  / C3 GPIO9 -> J4 PN532 SCL/RX (4.7k pull-up, C3 BOOT HIGH)
        "14": "MIC_WS",      # S3 GPIO4  / C3 GPIO10 -> J5 INMP441 WS
        "15": "MIC_SD",      # S3 GPIO5  / C3 GPIO20 -> J5 INMP441 SD (100k pull-down)
        "16": None,          # S3 GPIO6  / C3 TX(21) unused (keeps C3 UART0 TX free)
    },
    g,
    "Local:ESP32_SuperMini_Socket_2x08",
    mpn="CUSTOMER SUPPLIED",
    lcsc="",
    mfr="XFCN",
    desc="Dual 8-Pin 2.54mm Socket for ESP32-S3 SuperMini (9th pin pair overhanging/unused) or ESP32-C3 SuperMini",
)
add("R4", "Device:R", "100k", {1: "+5V", 2: "VBUS_ADC"}, g, R0603, "0603WAF1003T5E", "C25803", "UNI-ROYAL", "5V supply sense upper divider (100k)")
add("R5", "Device:R", "20k", {1: "VBUS_ADC", 2: "GND"}, g, R0603, "0603WAF2002T5E", "C4184", "UNI-ROYAL", "5V supply sense lower divider (20k)")
add("C2", "Device:C", "100nF", {1: "VBUS_ADC", 2: "GND"}, g, C0603, "CC0603KRX7R9BB104", "C14663", "YAGEO", "Supply-sense ADC filter capacitor (100nF)")
add(
    "LDR1",
    "Device:R_Photo",
    "GL5528_THT",
    {1: "+3V3", 2: "LIGHT_ADC"},
    g,
    "Local:LDR_THT_P2.54mm",
    mpn="GL5528(10-20)",
    lcsc="C10081",
    mfr="JCHL",
    desc="2-Pin Through-Hole Pads for Direct-Soldered GL5528 LDR at Bottom-Right Edge",
)
add("R6", "Device:R", "10k", {1: "LIGHT_ADC", 2: "GND"}, g, R0603, "0603WAF1002T5E", "C25804", "UNI-ROYAL", "LDR divider 10k pulldown resistor")
add("C3", "Device:C", "100nF", {1: "LIGHT_ADC", 2: "GND"}, g, C0603, "CC0603KRX7R9BB104", "C14663", "YAGEO", "LDR ADC filter capacitor (100nF)")

# ==============================================================================
# 3. Peripheral Connectors: Matrix, Touch, PN532 NFC & INMP441 Mic (03-peripherals)
# ==============================================================================
g = "03-peripherals"
add("R3", "Device:R", "330R", {1: "LED_DATA", 2: "LED_DIN"}, g, R0603, "0603WAF3300T5E", "C23138", "UNI-ROYAL", "WS2812B DIN 330R series resistor")
add(
    "J2",
    "Connector_Generic:Conn_01x03",
    "MATRIX_8X8_8A",
    {1: "GND", 2: "LED_DIN", 3: "+5V"},
    g,
    "Local:Conn_1x03_P3.96mm_8A_THT",
    mpn="DIRECT SOLDER WIRES",
    lcsc="",
    mfr="",
    desc="3-Pin 3.96mm Pitch Heavy-Duty 8-10A Connector/Pads (1.70mm drill for 16-18AWG wire) for WS2812B Matrix at Top-Right (1:GND top, 2:LED_DIN mid, 3:+5V bot)",
)
add(
    "J3",
    "Connector_Generic:Conn_01x03",
    "TTP223_TOUCH",
    {1: "+3V3", 2: "TOUCH_OUT", 3: "GND"},
    g,
    "Local:Conn_1x03_P2.54mm_RightAngle",
    mpn="PZ254R-11-03P",
    lcsc="C492411",
    mfr="XFCN",
    desc="3-Pin 2.54mm Through-Hole Connector/Pads for TTP223 Touch at Top-Left (1:VCC top, 2:I/O mid, 3:GND bot)",
)
add("C4", "Device:C", "100nF", {1: "+3V3", 2: "GND"}, g, C0603, "CC0603KRX7R9BB104", "C14663", "YAGEO", "TTP223 3.3V local bypass capacitor")
add(
    "J4",
    "Connector_Generic:Conn_01x04",
    "PN532_I2C_UART",
    {1: "GND", 2: "+3V3", 3: "NFC_SDA_TX", 4: "NFC_SCL_RX"},
    g,
    "Connector_JST:JST_GH_SM04B-GHS-TB_1x04-1MP_P1.25mm_Horizontal",
    mpn="SM04B-GHS-TB(LF)(SN)",
    lcsc="C189895",
    mfr="JST",
    desc="4-Pin JST-GH 1.25mm Horizontal SMD Connector for PN532 NFC (1:GND, 2:+3V3, 3:SDA/TX, 4:SCL/RX)",
)
add("R7", "Device:R", "4.7k", {1: "+3V3", 2: "NFC_SDA_TX"}, g, R0603, "0603WAF4701T5E", "C23162", "UNI-ROYAL", "PN532 I2C SDA 4.7k pull-up")
add("R8", "Device:R", "4.7k", {1: "+3V3", 2: "NFC_SCL_RX"}, g, R0603, "0603WAF4701T5E", "C23162", "UNI-ROYAL", "PN532 I2C SCL 4.7k pull-up")
add("C5", "Device:C", "100nF", {1: "+3V3", 2: "GND"}, g, C0603, "CC0603KRX7R9BB104", "C14663", "YAGEO", "PN532 3.3V local bypass capacitor")
add(
    "J5",
    "Connector_Generic:Conn_01x06",
    "INMP441_MIC",
    {1: "+3V3", 2: "GND", 3: "MIC_SCK", 4: "MIC_WS", 5: "MIC_SD", 6: "GND"},
    g,
    "Connector_JST:JST_GH_SM06B-GHS-TB_1x06-1MP_P1.25mm_Horizontal",
    mpn="SM06B-GHS-TB(LF)(SN)",
    lcsc="C133065",
    mfr="JST",
    desc="6-Pin JST-GH 1.25mm Horizontal SMD Connector for INMP441 Mic (1:+3V3, 2:GND, 3:SCK, 4:WS, 5:SD, 6:L/R=GND)",
)
add("R9", "Device:R", "100k", {1: "MIC_SD", 2: "GND"}, g, R0603, "0603WAF1003T5E", "C25803", "UNI-ROYAL", "INMP441 SD tri-state 100k pulldown")
add("C6", "Device:C", "100nF", {1: "+3V3", 2: "GND"}, g, C0603, "CC0603KRX7R9BB104", "C14663", "YAGEO", "INMP441 3.3V local bypass capacitor")

print("Defined", len(components), "components")

# ==============================================================================
# Build Local Footprints & Symbol Libraries
# ==============================================================================
SRC_FP = P / "source-footprints"
SRC_FP.mkdir(exist_ok=True)

(SRC_FP / "CP_Elec_8x10.2_Compact.kicad_mod").write_text(
    """(footprint "CP_Elec_8x10.2_Compact"
  (version 20241229)
  (generator "dragon_v1_super_simple")
  (layer "F.Cu")
  (descr "SMD Aluminum Electrolytic Capacitor 8.0x10.2mm (ROQANG VT1A102M0810, LCSC C311227)")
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
  (pad "1" smd roundrect (at -3.25 0) (size 3.5 2.5) (layers "F.Cu" "F.Paste" "F.Mask") (roundrect_rratio 0.15) (uuid "11111111-1111-1111-1111-111111111110"))
  (pad "2" smd roundrect (at 3.25 0) (size 3.5 2.5) (layers "F.Cu" "F.Paste" "F.Mask") (roundrect_rratio 0.15) (uuid "11111111-1111-1111-1111-111111111111"))
)""",
    encoding="utf-8",
)

(SRC_FP / "MountingHole_3.05mm_NPTH.kicad_mod").write_text(
    """(footprint "MountingHole_3.05mm_NPTH"
  (version 20241229)
  (generator "dragon_v1_super_simple")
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
  (generator "dragon_v1_super_simple")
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

crt_j3 = make_th_header("Conn_1x03_P2.54mm_RightAngle", 3, 2.54, 1.65, 1.00, horiz=False)
crt_j2 = make_th_header("Conn_1x03_P3.96mm_8A_THT", 3, 3.96, 3.20, 1.70, horiz=False)
crt_ldr = make_th_header("LDR_THT_P2.54mm", 2, 2.54, 1.50, 0.85, horiz=True)
crt_j6 = make_th_header("Conn_1x02_P3.96mm_7A_THT", 2, 3.96, 3.20, 1.70, horiz=False)

# Create dual-row 2x08 SuperMini socket footprint (row spacing 15.24mm, pitch 2.54mm)
def make_supermini_footprint():
    fname = "ESP32_SuperMini_Socket_2x08"
    pads = []
    # Right row: Pins 1..8 at X = +7.62, Y = -8.89 + i*2.54
    for i in range(8):
        py = round(-8.89 + i * 2.54, 3)
        shape = "roundrect" if i == 0 else "circle"
        rr = '(roundrect_rratio 0.25) ' if i == 0 else ''
        pads.append(
            f'  (pad "{i+1}" thru_hole {shape} (at 7.62 {py}) (size 1.60 1.60) (drill 0.95) (layers "*.Cu" "*.Mask") {rr}(uuid "{uid(fname+"R"+str(i))}"))'
        )
    # Left row: Pins 9..16 at X = -7.62, Y = -8.89 + i*2.54
    for i in range(8):
        py = round(-8.89 + i * 2.54, 3)
        pads.append(
            f'  (pad "{i+9}" thru_hole circle (at -7.62 {py}) (size 1.60 1.60) (drill 0.95) (layers "*.Cu" "*.Mask") (uuid "{uid(fname+"L"+str(i))}"))'
        )
    # Fab outline showing SuperMini 18.0mm width and 9th-pin overhang zone at bottom (+11.43mm)
    (SRC_FP / f"{fname}.kicad_mod").write_text(
        f"""(footprint "{fname}"
  (version 20241229)
  (generator "dragon_v1_super_simple")
  (layer "F.Cu")
  (descr "Dual 1x08 2.54mm Socket (15.24mm row spacing) for ESP32-S3 SuperMini / ESP32-C3 SuperMini")
  (attr through_hole)
  (property "Reference" "REF**" (at 0 -10.8 0) (layer "F.Fab") (uuid "{uid(fname+'ref')}") (effects (font (size 0.8 0.8) (thickness 0.12))))
  (property "Value" "{fname}" (at 0 13.0 0) (layer "F.Fab") (uuid "{uid(fname+'val')}") (effects (font (size 0.8 0.8) (thickness 0.12))))
  (fp_rect (start -9.00 -10.20) (end 9.00 12.60) (stroke (width 0.1) (type solid)) (fill none) (layer "F.Fab") (uuid "{uid(fname+'fab')}"))
  (fp_circle (center -7.62 11.43) (end -7.12 11.43) (stroke (width 0.1) (type dash)) (fill none) (layer "F.Fab") (uuid "{uid(fname+'p9l')}"))
  (fp_circle (center 7.62 11.43) (end 8.12 11.43) (stroke (width 0.1) (type dash)) (fill none) (layer "F.Fab") (uuid "{uid(fname+'p9r')}"))
  (fp_line (start -8.50 -9.74) (end -6.74 -9.74) (stroke (width 0.05) (type solid)) (layer "F.CrtYd") (uuid "{uid(fname+'c1')}"))
  (fp_line (start -6.74 -9.74) (end -6.74 9.74) (stroke (width 0.05) (type solid)) (layer "F.CrtYd") (uuid "{uid(fname+'c2')}"))
  (fp_line (start -6.74 9.74) (end -8.50 9.74) (stroke (width 0.05) (type solid)) (layer "F.CrtYd") (uuid "{uid(fname+'c3')}"))
  (fp_line (start -8.50 9.74) (end -8.50 -9.74) (stroke (width 0.05) (type solid)) (layer "F.CrtYd") (uuid "{uid(fname+'c4')}"))
  (fp_line (start 6.74 -9.74) (end 8.50 -9.74) (stroke (width 0.05) (type solid)) (layer "F.CrtYd") (uuid "{uid(fname+'c5')}"))
  (fp_line (start 8.50 -9.74) (end 8.50 9.74) (stroke (width 0.05) (type solid)) (layer "F.CrtYd") (uuid "{uid(fname+'c6')}"))
  (fp_line (start 8.50 9.74) (end 6.74 9.74) (stroke (width 0.05) (type solid)) (layer "F.CrtYd") (uuid "{uid(fname+'c7')}"))
  (fp_line (start 6.74 9.74) (end 6.74 -9.74) (stroke (width 0.05) (type solid)) (layer "F.CrtYd") (uuid "{uid(fname+'c8')}"))
{chr(10).join(pads)}
)""",
        encoding="utf-8",
    )

make_supermini_footprint()

EXACT_COURTYARDS = {
    "CP_Elec_8x10.2_Compact": (-4.35, -4.10, 4.35, 4.10),
    "R_0603_1608Metric": (-1.25, -0.50, 1.25, 0.50),
    "C_0603_1608Metric": (-1.25, -0.50, 1.25, 0.50),
    "USB_C_Receptacle_HRO_TYPE-C-31-M-12": (-4.85, -4.85, 4.85, 2.55),
    "JST_GH_SM03B-GHS-TB_1x03-1MP_P1.25mm_Horizontal": (-3.75, -2.85, 3.75, 2.85),
    "JST_GH_SM04B-GHS-TB_1x04-1MP_P1.25mm_Horizontal": (-4.38, -2.85, 4.38, 2.85),
    "JST_GH_SM06B-GHS-TB_1x06-1MP_P1.25mm_Horizontal": (-5.63, -2.85, 5.63, 2.85),
    "Conn_1x03_P2.54mm_RightAngle": crt_j3,
    "Conn_1x03_P3.96mm_8A_THT": crt_j2,
    "LDR_THT_P2.54mm": crt_ldr,
    "Conn_1x02_P3.96mm_7A_THT": crt_j6,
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
        keep_custom_crtyd = (name == "ESP32_SuperMini_Socket_2x08")
        for item in a:
            t = tag(item)
            if t == "model":
                continue
            if not keep_custom_crtyd and t in ("fp_line", "fp_rect", "fp_circle", "fp_arc", "fp_poly") and any(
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
        if not keep_custom_crtyd:
            x1, y1, x2, y2 = EXACT_COURTYARDS[name]
            new_a.append(
                sx.loads(
                    f'(fp_rect (start {x1} {y1}) (end {x2} {y2}) (stroke (width 0.05) (type solid)) (fill none) (layer "F.CrtYd") (uuid {q(uid("crtyd/"+localname))}))'
                )
            )
        usedfp[localname] = sx.dumps(new_a)
    c["source_fp"] = c["fp"]
    c["fp"] = "DragonV1SS:" + localname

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

(OUT / "DragonV1SS.kicad_sym").write_text(
    '(kicad_symbol_lib (version 20241209) (generator "dragon_v1_super_simple")\n' + "\n".join(local_syms) + ")",
    encoding="utf-8",
)
(OUT / "sym-lib-table").write_text(
    '(sym_lib_table (version 7) (lib (name "DragonV1SS")(type "KiCad")(uri "${KIPRJMOD}/DragonV1SS.kicad_sym")(options "")(descr "Local symbols for DragonV1SuperSimple")))',
    encoding="utf-8",
)
(OUT / "fp-lib-table").write_text(
    '(fp_lib_table (version 7) (lib (name "DragonV1SS")(type "KiCad")(uri "${KIPRJMOD}/DragonV1SS.pretty")(options "")(descr "Local footprints for DragonV1SuperSimple")))',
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
        f'(kicad_sch (version 20250114) (generator "dragon_v1_super_simple") (uuid {id_str}) '
        f'(paper "{paper}") (title_block (title {q(title)}) (date "2026-11-08") '
        f'(rev "V1.0-SUPERSIMPLE") (company "Dragon Kingdom"))'
    )

for page, g in enumerate(groups, 2):
    cs = [c for c in components if c["group"] == g]
    objects = []
    required = {c["lib"] for c in cs}
    if g in ("01-power-usb", "02-supermini-sensors"):
        required.add("power:PWR_FLAG")
    embedded = []
    for libid in required:
        a = copy.deepcopy(symbols[libid])
        old = a[1]
        name = libid.replace(":", "__")
        a[1] = "DragonV1SS:" + name
        for u in kids(a, "symbol"):
            u[1] = str(u[1]).replace(old + "_", name + "_", 1)
        embedded.append(sx.dumps(a))
    objects.append(text(15, 17, g.replace("-", " ").upper(), 3))
    objects.append(text(15, 25, "DragonV1SuperSimple: 5V USB-C (2.4-3A), 1000uF SMD Cap, External ESP32-S3/C3 SuperMini, Matrix, Touch, LDR, NFC & Mic.", 1.5))
    for i, c in enumerate(cs):
        x = 60.96 + (i % 4) * 86.36
        y = 88.90 + (i // 4) * 76.20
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
            f'(symbol (lib_id {q("DragonV1SS:"+c["local_lib"])}) (at {x} {y} 0) (unit 1) '
            f'(in_bom {"no" if c["dnp"] else "yes"}) (on_board yes) (dnp {"yes" if c["dnp"] else "no"}) (uuid {c["uuid"]}) '
            + "".join(ps + pp)
            + f'(instances (project "DragonV1SuperSimple" (path "/{rootuid}/{sheetuids[g]}" (reference {q(ref)}) (unit 1)))))'
        )
    if g == "01-power-usb":
        for i, net in enumerate(["GND", "+5V"]):
            x = 40.64 + i * 50.8
            y = 264.16
            ref = "#FLG" + str(i + 1)
            ident = uid(ref)
            objects.append(
                f'(symbol (lib_id "DragonV1SS:power__PWR_FLAG") (at {x} {y} 0) (unit 1) '
                f'(in_bom no) (on_board no) (dnp no) (uuid {ident}) '
                f'(property "Reference" {q(ref)} (at {x} {y} 0) {eff(1.27, "(hide yes)")}) '
                f'(property "Value" "PWR_FLAG" (at {x} {y-5.08} 0) {eff(1.27)}) '
                f'(pin "1" (uuid {uid(ref+"pin")})) '
                f'(instances (project "DragonV1SuperSimple" (path "/{rootuid}/{sheetuids[g]}" (reference {q(ref)}) (unit 1)))))'
            )
            objects.append(
                f'(global_label {q(net)} (shape input) (at {x} {y} 0) {eff(1, "(justify left)")} (uuid {uid(ref+"label")}))'
            )
    if g == "02-supermini-sensors":
        x, y = 40.64, 264.16
        ref = "#FLG3"
        ident = uid(ref)
        objects.append(
            f'(symbol (lib_id "DragonV1SS:power__PWR_FLAG") (at {x} {y} 0) (unit 1) '
            f'(in_bom no) (on_board no) (dnp no) (uuid {ident}) '
            f'(property "Reference" {q(ref)} (at {x} {y} 0) {eff(1.27, "(hide yes)")}) '
            f'(property "Value" "PWR_FLAG" (at {x} {y-5.08} 0) {eff(1.27)}) '
            f'(pin "1" (uuid {uid(ref+"pin")})) '
            f'(instances (project "DragonV1SuperSimple" (path "/{rootuid}/{sheetuids[g]}" (reference {q(ref)}) (unit 1)))))'
        )
        objects.append(
            f'(global_label "+3V3" (shape input) (at {x} {y} 0) {eff(1, "(justify left)")} (uuid {uid(ref+"label")}))'
        )
    (OUT / f"{g}.kicad_sch").write_text(
        sch_header(uid("page/" + g), g) + "(lib_symbols " + "".join(embedded) + ")\n" + "\n".join(objects) + ")",
        encoding="utf-8",
    )

root_sch = [
    text(20, 20, "DRAGON KINGDOM V1 SUPER SIMPLE - RECTANGULAR SUPERMINI CARRIER", 3),
    text(20, 30, "5V USB-C (2.4-3A) | 5.1k Rd | 1000uF SMD Cap | External ESP32-S3 or ESP32-C3 SuperMini | 8x8 Matrix | Touch | LDR | NFC | Mic", 1.8),
    text(20, 40, "Rectangular 29.80 x 38.10 mm 2-Layer PCB | Retains V1 USB-C side holes | JST-GH SMD peripheral connectors + THT LDR pads", 1.8),
]
for i, g in enumerate(groups):
    x = 25 + i * 125
    y = 65
    root_sch.append(
        f'(sheet (at {x} {y}) (size 105 40) (stroke (width 0.254)(type default)) (fill (color 0 0 0 0)) '
        f'(uuid {sheetuids[g]}) (property "Sheetname" {q(g)} (at {x} {y-1} 0) {eff(1.5, "(justify left bottom)")}) '
        f'(property "Sheetfile" {q(g+".kicad_sch")} (at {x} {y+41} 0) {eff(1.27, "(justify left top)")}) '
        f'(instances (project "DragonV1SuperSimple" (path "/{rootuid}" (page "{i+2}")))))'
    )
(OUT / "DragonV1SuperSimple.kicad_sch").write_text(
    sch_header(rootuid, "DragonV1SuperSimple", "A3") + "(lib_symbols)\n" + "\n".join(root_sch) + '(sheet_instances (path "/" (page "1"))))',
    encoding="utf-8",
)

pro_data = {
    "board": {
        "3dviewports": [],
        "design_settings": {
            "defaults": {
                "board_outline_line_width": 0.15,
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
            "track_widths": [0.0, 0.2, 0.25, 0.4, 0.8, 1.5, 2.0],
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
    "libraries": {"pinned_footprint_libs": ["DragonV1SS"], "pinned_symbol_libs": ["DragonV1SS"]},
    "meta": {"filename": "DragonV1SuperSimple.kicad_pro", "version": 3},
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
(OUT / "DragonV1SuperSimple.kicad_pro").write_text(json.dumps(pro_data, indent=2), encoding="utf-8")

# Run ERC
erc_rpt = P / "checks" / "erc.json"
erc_rpt.parent.mkdir(exist_ok=True)
subprocess.run(
    [str(KICAD_CLI), "sch", "erc", "--format", "json", "--severity-all", "-o", str(erc_rpt), str(OUT / "DragonV1SuperSimple.kicad_sch")],
    check=True,
)
erc_data = json.loads(erc_rpt.read_text(encoding="utf-8"))
erc_violations = sum(len(s.get("violations", [])) for s in erc_data.get("sheets", []))
print("ERC violations:", erc_violations)
for s in erc_data.get("sheets", []):
    for v in s.get("violations", []):
        print("  ERC:", v.get("type"), v.get("description"))

# ==============================================================================
# Build Rectangular 2-Layer PCB (38.50 x 40.00 mm: X=85.05..123.55, Y=60.55..100.55)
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

placements = {
    # Left-shifted SuperMini 2x08 Socket (Left row at X=94.00, Right row at X=109.24, Y=64.50..82.28; S3 outline X=92.62..110.62)
    "U1":   (101.62, 73.39,   0),

    # Left Periphery (All 3.3V Sensors): Top-Left Touch (J3: 1=VCC, 2=I/O, 3=GND), Mid-Left Mic (J5), Lower-Left NFC (J4)
    "J3":   ( 86.80, 62.50,   0),
    "J5":   ( 88.25, 75.50, 270),
    "J4":   ( 88.25, 86.00, 270),

    # Bottom-Left Edge: LDR1 horizontally along bottom edge + R6 & C3 right above it
    "LDR1": ( 88.50, 98.80,   0),
    "R6":   ( 89.80, 93.20,   0),
    "C3":   ( 89.80, 94.80,   0),

    # Bottom-Right Edge: USB-C (J1) & V1 Mounting Holes (H1, H2, 16.50mm apart), shifted right to X=106.50
    "H1":   ( 98.25, 98.15,   0),
    "J1":   (106.50, 98.00,   0),
    "H2":   (114.75, 98.15,   0),

    # Right Side (Bottom-to-Top Power & Matrix Stack in Middle Lane X=118.20, between Inside +5V X=115.10 and Outside GND X=121.30):
    # 1) C1 (1000uF SMD Cap rotated 90 deg to rot=0: Pad 1 +5V at 115.10, Pad 2 GND at 121.30) at (118.20, 87.20)
    # 2) J6 (7-10A 5V Input, 3.96mm pitch, 1.70mm drill: 1=+5V top at 75.80, 2=GND bot at 79.76)
    # 3) J2 (8-10A Matrix Output, 3.96mm pitch, 1.70mm drill: 1=GND top at 62.60, 2=DATA mid at 66.56, 3=+5V bot at 70.52)
    "C1":   (118.20, 87.20,   0),
    "J6":   (118.20, 75.80,   0),
    "J2":   (118.20, 62.60,   0),

    # Upper/Mid Left-Corridor 0603 Passives (X = 97.50, all above Y=77.90 to keep antenna area empty)
    "C6":   ( 97.50, 66.50,   0),
    "R7":   ( 97.50, 72.12, 180),
    "R8":   ( 97.50, 74.66, 180),
    "R9":   ( 97.50, 76.40,   0),
    "C5":   ( 97.50, 77.90,   0),

    # Upper/Mid Right-Corridor 0603 Passives (X = 105.70, all above Y=77.90 to keep antenna area empty)
    "C4":   (105.70, 68.50, 180),
    "R4":   (105.70, 72.50,   0),
    "R3":   (105.70, 74.66, 180),
    "R5":   (105.70, 76.40,   0),
    "C2":   (105.70, 77.90,   0),

    # Lower USB-C CC Pulldown 0603 Resistors (R1, R2, shifted right with J1)
    "R1":   (103.50, 90.60, 180),
    "R2":   (109.50, 90.60,   0),
}

def line(x1, y1, x2, y2, layer=pcb.Edge_Cuts, w=0.15):
    s = pcb.PCB_SHAPE(b)
    s.SetShape(pcb.SHAPE_T_SEGMENT)
    s.SetLayer(layer)
    s.SetStart(pcb.VECTOR2I(pcb.FromMM(x1), pcb.FromMM(y1)))
    s.SetEnd(pcb.VECTOR2I(pcb.FromMM(x2), pcb.FromMM(y2)))
    s.SetWidth(pcb.FromMM(w))
    b.Add(s)

# Rectangular 38.50 x 40.00 mm outline (bottom edge fixed at Y=100.55)
outline_pts = [
    (85.05,  60.55),
    (123.55, 60.55),
    (123.55, 100.55),
    (85.05,  100.55),
    (85.05,  60.55),
]
for (x1, y1), (x2, y2) in zip(outline_pts, outline_pts[1:]):
    line(x1, y1, x2, y2, pcb.Edge_Cuts, 0.15)

for c in components:
    ref = c["ref"]
    lib, name = c["fp"].split(":")
    f = pcb.FootprintLoad(str(FPDIR), name)
    f.SetReference(ref)
    f.SetValue(c["value"])
    f.SetFPID(pcb.LIB_ID("DragonV1SS", name))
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

pcb_file = OUT / "DragonV1SuperSimple.kicad_pcb"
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
