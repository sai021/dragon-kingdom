"""Deterministic 2-layer PCB router, high-current 2.0mm +5V matrix power trunk,
silkscreen annotator, and GND copper zone filler for DragonV1SuperSimple.
"""
from pathlib import Path
import heapq, json, math, subprocess, sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / ".tools/v2-python"))
import pcbnew as pcb
from antenna_clearance import RECT, MARGIN, OUTER, add_rule_area, set_ground_boundary

P = Path(__file__).resolve().parents[1]
KICAD_CLI = ROOT / ".tools/KiCad/10.0/bin/kicad-cli.exe"
if (Path(sys.executable).parent / 'kicad-cli.exe').exists():
    KICAD_CLI = Path(sys.executable).parent / 'kicad-cli.exe'
PCB_FILE = P / "kicad/DragonV1SuperSimple.kicad_pcb"

def pt_seg_dist(px, py, x1, y1, x2, y2):
    dx, dy = x2 - x1, y2 - y1
    if dx == 0 and dy == 0:
        return math.hypot(px - x1, py - y1)
    t = max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / (dx * dx + dy * dy)))
    return math.hypot(px - (x1 + t * dx), py - (y1 + t * dy))

def seg_seg_dist(ax1, ay1, ax2, ay2, bx1, by1, bx2, by2):
    def ccw(x1, y1, x2, y2, x3, y3):
        return (y3 - y1) * (x2 - x1) > (y2 - y1) * (x3 - x1)
    if (ccw(ax1, ay1, bx1, by1, bx2, by2) != ccw(ax2, ay2, bx1, by1, bx2, by2)) and (
        ccw(ax1, ay1, ax2, ay2, bx1, by1) != ccw(ax1, ay1, ax2, ay2, bx2, by2)
    ):
        return 0.0
    return min(
        pt_seg_dist(ax1, ay1, bx1, by1, bx2, by2),
        pt_seg_dist(ax2, ay2, bx1, by1, bx2, by2),
        pt_seg_dist(bx1, by1, ax1, ay1, ax2, ay2),
        pt_seg_dist(bx2, by2, ax1, ay1, ax2, ay2),
    )

def pt_rect_dist(px, py, rx1, ry1, rx2, ry2):
    dx = max(rx1 - px, 0.0, px - rx2)
    dy = max(ry1 - py, 0.0, py - ry2)
    return math.hypot(dx, dy)

def seg_rect_dist(x1, y1, x2, y2, rx1, ry1, rx2, ry2):
    if rx1 <= x1 <= rx2 and ry1 <= y1 <= ry2:
        return 0.0
    if rx1 <= x2 <= rx2 and ry1 <= y2 <= ry2:
        return 0.0
    return min(
        pt_rect_dist(x1, y1, rx1, ry1, rx2, ry2),
        pt_rect_dist(x2, y2, rx1, ry1, rx2, ry2),
        seg_seg_dist(x1, y1, x2, y2, rx1, ry1, rx2, ry1),
        seg_seg_dist(x1, y1, x2, y2, rx2, ry1, rx2, ry2),
        seg_seg_dist(x1, y1, x2, y2, rx2, ry2, rx1, ry2),
        seg_seg_dist(x1, y1, x2, y2, rx1, ry2, rx1, ry1),
    )

def inside_board(x, y, margin=0.38):
    return (85.05 + margin) <= x <= (123.55 - margin) and (60.55 + margin) <= y <= (100.55 - margin)

def in_antenna_keepout(x, y, radius=0.0):
    return pt_rect_dist(x, y, *RECT) <= radius + MARGIN

def antenna_segment_blocked(x1, y1, x2, y2, width):
    return seg_rect_dist(x1, y1, x2, y2, *RECT) <= width / 2 + MARGIN

def route_all():
    b = pcb.LoadBoard(str(PCB_FILE))
    keep_refs = []
    for t in list(b.GetTracks()):
        b.Remove(t)
        keep_refs.append(t)
    for z in list(b.Zones()):
        b.Remove(z)
        keep_refs.append(z)
    for d in list(b.GetDrawings()):
        if d.GetLayer() in (pcb.F_SilkS, pcb.B_SilkS):
            b.Remove(d)
            keep_refs.append(d)

    pads = []
    holes = []
    net_pads = {}
    net_objs = {}
    pad_by_ref = {}

    for f in b.GetFootprints():
        ref = f.GetReference()
        for p in f.Pads():
            n = p.GetNetname()
            if n:
                net_objs[n] = p.GetNet()
            pos = p.GetPosition()
            sz = p.GetSize()
            ang = p.GetOrientationDegrees()
            w, h = (pcb.ToMM(sz.y), pcb.ToMM(sz.x)) if ang in (90, 270, -90) else (pcb.ToMM(sz.x), pcb.ToMM(sz.y))
            cx, cy = round(pcb.ToMM(pos.x), 4), round(pcb.ToMM(pos.y), 4)
            attr = p.GetAttribute()
            layers = (0, 1) if attr in (pcb.PAD_ATTRIB_PTH, pcb.PAD_ATTRIB_NPTH) else (0,)
            dsz = p.GetDrillSize()
            dw, dh = (pcb.ToMM(dsz.y), pcb.ToMM(dsz.x)) if ang in (90, 270, -90) else (pcb.ToMM(dsz.x), pcb.ToMM(dsz.y))
            drill = round(max(dw, dh), 4) if attr in (pcb.PAD_ATTRIB_PTH, pcb.PAD_ATTRIB_NPTH) else 0.0
            pinfo = {
                "ref": ref,
                "num": str(p.GetNumber()),
                "net": n,
                "cx": cx,
                "cy": cy,
                "rx1": cx - w / 2,
                "ry1": cy - h / 2,
                "rx2": cx + w / 2,
                "ry2": cy + h / 2,
                "drx1": cx - dw / 2,
                "dry1": cy - dh / 2,
                "drx2": cx + dw / 2,
                "dry2": cy + dh / 2,
                "layers": layers,
                "drill": drill,
            }
            pads.append(pinfo)
            pad_by_ref[(ref, str(p.GetNumber()))] = pinfo
            if drill > 0:
                holes.append((cx, cy, dw / 2, dh / 2, n))
            if n and not n.startswith("unconnected-"):
                net_pads.setdefault(n, []).append(pinfo)

    # Reserve S3 9th-pin overhang keepouts at (94.00, 84.82) and (109.24, 84.82)
    for sx_pos in (94.00, 109.24):
        holes.append((sx_pos, 84.82, 0.50, 0.50, "__S3_PIN9__"))

    for n, plist in list(net_pads.items()):
        uniq = []
        for p in plist:
            if not any(abs(p["cx"] - q["cx"]) < 0.02 and abs(p["cy"] - q["cy"]) < 0.02 for q in uniq):
                uniq.append(p)
        net_pads[n] = uniq

    STEP = 0.10
    X0, Y0 = 85.00, 60.50
    NX = int(round((123.60 - X0) / STEP)) + 1
    NY = int(round((100.60 - Y0) / STEP)) + 1

    def gx_of(ix): return round(X0 + ix * STEP, 4)
    def gy_of(iy): return round(Y0 + iy * STEP, 4)
    def ix_of(x): return max(0, min(NX - 1, int(round((x - X0) / STEP))))
    def iy_of(y): return max(0, min(NY - 1, int(round((y - Y0) / STEP))))

    valid_cell = [[False] * NY for _ in range(NX)]
    for ix in range(NX):
        x = gx_of(ix)
        for iy in range(NY):
            y = gy_of(iy)
            if inside_board(x, y, 0.38) and not in_antenna_keepout(x, y):
                valid_cell[ix][iy] = True

    routed_segs = []
    routed_vias = []

    def add_seg(layer, x1, y1, x2, y2, w, net_name):
        if abs(x1 - x2) < 1e-4 and abs(y1 - y2) < 1e-4:
            return
        if antenna_segment_blocked(x1, y1, x2, y2, w):
            raise ValueError(f"Track copper violates antenna routing margin: {net_name}")
        t = pcb.PCB_TRACK(b)
        t.thisown = 0
        t.SetStart(pcb.VECTOR2I(pcb.FromMM(x1), pcb.FromMM(y1)))
        t.SetEnd(pcb.VECTOR2I(pcb.FromMM(x2), pcb.FromMM(y2)))
        t.SetWidth(pcb.FromMM(w))
        t.SetLayer(pcb.F_Cu if layer == 0 else pcb.B_Cu)
        t.SetNet(net_objs[net_name])
        b.Add(t)
        keep_refs.append(t)
        routed_segs.append((layer, x1, y1, x2, y2, w, net_name))

    def add_via(x, y, net_name, vw=0.60, vd=0.30):
        if in_antenna_keepout(x, y, vw / 2):
            raise ValueError(f"Via copper violates antenna routing margin: {net_name}")
        if any(math.hypot(x - vx, y - vy) < 0.65 for vx, vy, vn in routed_vias if vn == net_name):
            return
        v = pcb.PCB_VIA(b)
        v.thisown = 0
        v.SetPosition(pcb.VECTOR2I(pcb.FromMM(x), pcb.FromMM(y)))
        v.SetWidth(pcb.FromMM(vw))
        v.SetDrill(pcb.FromMM(vd))
        v.SetNet(net_objs[net_name])
        b.Add(v)
        keep_refs.append(v)
        routed_vias.append((x, y, net_name))
        holes.append((x, y, vd / 2, vd / 2, net_name))

    pre_links = []
    def pre_route(net, r1p1, r2p2, pts, layer=0, w=0.25):
        p1 = pad_by_ref[r1p1]
        p2 = pad_by_ref[r2p2]
        full = [(p1["cx"], p1["cy"])] + pts + [(p2["cx"], p2["cy"])]
        for (xa, ya), (xb, yb) in zip(full, full[1:]):
            add_seg(layer, xa, ya, xb, yb, w, net)
        pre_links.append((net, r1p1, r2p2, full, layer))

    # ==========================================================================
    # 1. Right-Side 3-Lane High-Current (8-10A) Power Stack:
    #    - Inside Lane (X=115.10): +5V Bus (Dual F.Cu + B.Cu 2.2mm = 4.4mm, straight into C1.1 at 115.10, 87.20)
    #    - Middle Lane (X=118.20): J2 (8-10A Matrix, 3.96mm pitch), J6 (8-10A In, 3.96mm pitch), C1 (1000uF rot=0)
    #      + Direct 3.0mm F.Cu & B.Cu bar between J6.1 (75.80) and J2.3 (70.52) = 10.4mm total +5V width!
    #    - Outside Lane (X=121.30): GND Return Bus (Dual F.Cu + B.Cu 2.2mm = 4.4mm + pour = 6.9mm, straight into C1.2 at 121.30, 87.20)
    # ==========================================================================
    # A) Outside GND Highway (X=121.30): J2.1 (118.20, 62.60) <-> J6.2 (118.20, 79.76) <-> C1.2 (121.30, 87.20)
    for lyr in (0, 1):
        add_seg(lyr, 118.20, 62.60, 121.30, 62.60, 2.20, "GND")
        add_seg(lyr, 118.20, 79.76, 121.30, 79.76, 2.20, "GND")
        add_seg(lyr, 121.30, 62.60, 121.30, 84.60, 2.20, "GND")
        add_seg(lyr, 121.30, 89.80, 121.30, 94.60, 2.20, "GND")
    add_seg(0, 121.30, 84.60, 121.30, 87.20, 2.20, "GND")
    add_seg(0, 121.30, 87.20, 121.30, 89.80, 2.20, "GND")
    add_seg(1, 121.30, 84.60, 121.30, 89.80, 2.20, "GND")
    for vy in (62.60, 68.00, 74.00, 79.76, 84.60, 89.80, 94.60):
        add_via(121.30, vy, "GND", vw=0.70, vd=0.35)
    pre_links.append(("GND", ("J2", "1"), ("J6", "2"), [(121.30, 62.60), (121.30, 79.76)], 0))
    pre_links.append(("GND", ("J6", "2"), ("C1", "2"), [(121.30, 79.76), (121.30, 84.60)], 0))

    # Solid High-Current USB-C J1 GND Collector (A1/B12 at 103.25, B1/A12 at 109.75, and SH posts -> C1.2)
    add_seg(0, 103.25, 93.955, 102.18, 93.955, 0.60, "GND")
    add_seg(0, 102.18, 93.955, 102.18, 95.38, 0.80, "GND")
    add_seg(0, 109.75, 93.955, 110.82, 93.955, 0.60, "GND")
    add_seg(0, 110.82, 93.955, 110.82, 95.38, 0.80, "GND")
    for lyr in (0, 1):
        add_seg(lyr, 102.18, 95.38, 102.18, 96.90, 1.20, "GND")
        add_seg(lyr, 102.18, 96.90, 110.82, 96.90, 1.50, "GND")
        add_seg(lyr, 110.82, 96.90, 110.82, 95.38, 1.20, "GND")
        add_seg(lyr, 110.82, 95.38, 112.00, 94.60, 1.60, "GND")
        add_seg(lyr, 112.00, 94.60, 121.30, 94.60, 1.80, "GND")
    pre_links.append(("GND", ("J1", "A1"), ("J1", "B1"), [(102.18, 93.955), (102.18, 96.90), (110.82, 96.90), (110.82, 93.955)], 0))
    pre_links.append(("GND", ("J1", "B1"), ("C1", "2"), [(110.82, 93.955), (110.82, 95.38), (112.00, 94.60), (121.30, 94.60), (121.30, 89.80)], 0))

    # B) Inside +5V Highway (X=115.10) + Middle Direct Bar (X=118.20): J6.1 (118.20, 75.80) <-> J2.3 (118.20, 70.52) <-> C1.1 (115.10, 87.20) & U1.1 (109.24, 64.50)
    for lyr in (0, 1):
        add_seg(lyr, 118.20, 75.80, 118.20, 70.52, 3.00, "+5V")
        add_seg(lyr, 118.20, 75.80, 115.10, 75.80, 2.20, "+5V")
        add_seg(lyr, 115.10, 75.80, 115.10, 70.52, 2.20, "+5V")
        add_seg(lyr, 115.10, 70.52, 118.20, 70.52, 2.20, "+5V")
        add_seg(lyr, 115.10, 75.80, 115.10, 84.60, 2.20, "+5V")
    add_seg(0, 115.10, 84.60, 115.10, 87.20, 2.20, "+5V")
    add_seg(0, 115.10, 87.20, 115.10, 89.80, 2.20, "+5V")
    add_seg(1, 115.10, 84.60, 115.10, 89.80, 2.20, "+5V")
    for vy in (70.52, 73.16, 75.80, 80.20, 84.60, 89.80):
        add_via(115.10, vy, "+5V", vw=0.70, vd=0.35)
    pre_links.append(("+5V", ("J6", "1"), ("J2", "3"), [(115.10, 75.80), (115.10, 70.52)], 0))
    pre_links.append(("+5V", ("J6", "1"), ("C1", "1"), [(115.10, 75.80), (115.10, 84.60)], 0))

    # Branch to U1.1 (SuperMini 5V at 109.24, 64.50) on B.Cu so F.Cu at Y=66.56 stays open for J2.2 DATA!
    add_seg(1, 115.10, 70.52, 115.10, 64.50, 1.40, "+5V")
    add_seg(1, 115.10, 64.50, 109.24, 64.50, 1.20, "+5V")
    pre_links.append(("+5V", ("J2", "3"), ("U1", "1"), [(115.10, 70.52), (115.10, 64.50)], 1))

    # C) USB-C J1 VBUS pads (A4/B9 at 104.05, 93.955 and A9/B4 at 108.95, 93.955) -> C1.1 (115.10, 87.20)
    add_seg(0, 104.05, 93.955, 104.05, 92.30, 0.60, "+5V")
    add_via(104.05, 92.30, "+5V", vw=0.65, vd=0.35)
    add_seg(0, 108.95, 93.955, 108.95, 92.30, 0.60, "+5V")
    add_via(108.95, 92.30, "+5V", vw=0.65, vd=0.35)
    add_seg(1, 104.05, 92.30, 108.95, 92.30, 1.20, "+5V")
    # CC2 at x=108.25 constrains the first 0.25 mm after the contact-pair
    # junction. Widen the full-current route immediately after that clearance.
    add_seg(0, 108.95, 92.30, 109.20, 92.30, 0.60, "+5V")
    add_seg(0, 109.20, 92.30, 112.60, 92.30, 1.20, "+5V")
    add_seg(0, 112.60, 92.30, 115.10, 89.80, 1.60, "+5V")
    add_seg(1, 108.95, 92.30, 112.60, 92.30, 1.20, "+5V")
    add_seg(1, 112.60, 92.30, 115.10, 89.80, 1.60, "+5V")
    add_via(112.60, 92.30, "+5V", vw=0.70, vd=0.35)
    pre_links.append(("+5V", ("J1", "A4"), ("J1", "A9"), [(104.05, 92.30), (108.95, 92.30)], 1))
    pre_links.append(("+5V", ("J1", "A9"), ("C1", "1"), [(108.95, 92.30), (109.20, 92.30), (112.60, 92.30), (115.10, 89.80)], 0))

    # ==========================================================================
    # 2. Direct Local Pre-Routes for Short Signal Connections
    # ==========================================================================
    # CC1 & CC2 (shifted right with J1 at X=106.50)
    pre_route("CC1", ("J1", "A5"), ("R1", "1"), [(105.25, 90.60)], layer=0, w=0.25)
    pre_route("CC2", ("J1", "B5"), ("R2", "1"), [(108.25, 90.60)], layer=0, w=0.25)

    # LED_DATA: U1.5 (111.74, 74.66) -> R3.1 (109.025, 74.66)
    pre_route("LED_DATA", ("U1", "5"), ("R3", "1"), [], layer=0, w=0.25)

    # VBUS_ADC: R5.1 (107.375, 76.40) -> C2.1 (107.425, 77.90)
    pre_route("VBUS_ADC", ("R5", "1"), ("C2", "1"), [], layer=0, w=0.25)

    # LIGHT_ADC at bottom-left: R6.1 (88.975, 93.20) -> C3.1 (89.025, 94.80) -> LDR1.2 (91.04, 98.80)
    pre_route("LIGHT_ADC", ("R6", "1"), ("C3", "1"), [], layer=0, w=0.25)
    pre_route("LIGHT_ADC", ("C3", "1"), ("LDR1", "2"), [(89.025, 96.80), (91.04, 96.80)], layer=0, w=0.25)

    # Left side direct horizontal links between U1_L and R7/R8
    pre_route("NFC_SDA_TX", ("U1", "12"), ("R7", "2"), [], layer=0, w=0.25)
    pre_route("NFC_SCL_RX", ("U1", "13"), ("R8", "2"), [], layer=0, w=0.25)

    # +3V3 local links on Left column
    pre_route("+3V3", ("R7", "1"), ("R8", "1"), [], layer=0, w=0.30)

    # GND local buses
    pre_route("GND", ("R5", "2"), ("C2", "2"), [], layer=0, w=0.30)
    pre_route("GND", ("R9", "2"), ("C5", "2"), [], layer=0, w=0.30)
    pre_route("GND", ("R6", "2"), ("C3", "2"), [], layer=0, w=0.30)

    net_order = [
        "CC1",
        "CC2",
        "LED_DATA",
        "TOUCH_OUT",
        "VBUS_ADC",
        "LIGHT_ADC",
        "LED_DIN",
        "MIC_SCK",
        "MIC_WS",
        "MIC_SD",
        "NFC_SDA_TX",
        "NFC_SCL_RX",
        "+5V",
        "+3V3",
        "GND",
    ]

    DIRS = [
        (1, 0, 1.0),
        (-1, 0, 1.0),
        (0, 1, 1.0),
        (0, -1, 1.0),
        (1, 1, 1.4142),
        (1, -1, 1.4142),
        (-1, 1, 1.4142),
        (-1, -1, 1.4142),
    ]

    for net_name in net_order:
        plist = net_pads.get(net_name, [])
        if len(plist) < 2:
            continue
        w = 0.40 if net_name in ("+5V", "+3V3") else 0.22
        clr = 0.17 + w / 2.0
        hole_clr = 0.22 + w / 2.0

        blocked = [[[False] * NY for _ in range(NX)] for _ in range(2)]
        via_ok = [[True] * NY for _ in range(NX)]
        via_pad_margin = 0.17 + 0.30
        via_hole_margin = 0.52

        for ix in range(NX):
            x = gx_of(ix)
            for iy in range(NY):
                y = gy_of(iy)
                if not valid_cell[ix][iy] or in_antenna_keepout(x, y, w / 2):
                    blocked[0][ix][iy] = True
                    blocked[1][ix][iy] = True
                    via_ok[ix][iy] = False
                else:
                    if not inside_board(x, y, 0.56):
                        via_ok[ix][iy] = False
                if in_antenna_keepout(x, y, 0.30):
                    via_ok[ix][iy] = False

        for p in pads:
            same = (p["net"] == net_name)
            if not same:
                ix1 = ix_of(p["rx1"] - clr - 0.1)
                ix2 = ix_of(p["rx2"] + clr + 0.1)
                iy1 = iy_of(p["ry1"] - clr - 0.1)
                iy2 = iy_of(p["ry2"] + clr + 0.1)
                for ix in range(ix1, ix2 + 1):
                    x = gx_of(ix)
                    for iy in range(iy1, iy2 + 1):
                        y = gy_of(iy)
                        if pt_rect_dist(x, y, p["rx1"], p["ry1"], p["rx2"], p["ry2"]) < clr:
                            for lyr in p["layers"]:
                                blocked[lyr][ix][iy] = True
            v_ix1 = ix_of(p["rx1"] - via_pad_margin - 0.1)
            v_ix2 = ix_of(p["rx2"] + via_pad_margin + 0.1)
            v_iy1 = iy_of(p["ry1"] - via_pad_margin - 0.1)
            v_iy2 = iy_of(p["ry2"] + via_pad_margin + 0.1)
            for ix in range(v_ix1, v_ix2 + 1):
                x = gx_of(ix)
                for iy in range(v_iy1, v_iy2 + 1):
                    y = gy_of(iy)
                    if pt_rect_dist(x, y, p["rx1"], p["ry1"], p["rx2"], p["ry2"]) < (0.05 if same else via_pad_margin):
                        via_ok[ix][iy] = False

        for hx, hy, hrw, hrh, hnet in holes:
            same = (hnet == net_name)
            rx1, ry1, rx2, ry2 = hx - hrw, hy - hrh, hx + hrw, hy + hrh
            if not same:
                ix1 = ix_of(rx1 - hole_clr - 0.1)
                ix2 = ix_of(rx2 + hole_clr + 0.1)
                iy1 = iy_of(ry1 - hole_clr - 0.1)
                iy2 = iy_of(ry2 + hole_clr + 0.1)
                for ix in range(ix1, ix2 + 1):
                    x = gx_of(ix)
                    for iy in range(iy1, iy2 + 1):
                        y = gy_of(iy)
                        if pt_rect_dist(x, y, rx1, ry1, rx2, ry2) < hole_clr:
                            blocked[0][ix][iy] = True
                            blocked[1][ix][iy] = True
            v_ix1 = ix_of(rx1 - via_hole_margin - 0.1)
            v_ix2 = ix_of(rx2 + via_hole_margin + 0.1)
            v_iy1 = iy_of(ry1 - via_hole_margin - 0.1)
            v_iy2 = iy_of(ry2 + via_hole_margin + 0.1)
            for ix in range(v_ix1, v_ix2 + 1):
                x = gx_of(ix)
                for iy in range(v_iy1, v_iy2 + 1):
                    y = gy_of(iy)
                    if pt_rect_dist(x, y, rx1, ry1, rx2, ry2) < via_hole_margin:
                        via_ok[ix][iy] = False

        for lyr, x1, y1, x2, y2, sw, snet in routed_segs:
            if snet == net_name:
                continue
            need = 0.17 + (w + sw) / 2.0
            ix1 = ix_of(min(x1, x2) - need - 0.1)
            ix2 = ix_of(max(x1, x2) + need + 0.1)
            iy1 = iy_of(min(y1, y2) - need - 0.1)
            iy2 = iy_of(max(y1, y2) + need + 0.1)
            for ix in range(ix1, ix2 + 1):
                x = gx_of(ix)
                for iy in range(iy1, iy2 + 1):
                    y = gy_of(iy)
                    if pt_seg_dist(x, y, x1, y1, x2, y2) < need:
                        blocked[lyr][ix][iy] = True
            vneed = 0.17 + 0.30 + sw / 2.0
            vix1 = ix_of(min(x1, x2) - vneed - 0.1)
            vix2 = ix_of(max(x1, x2) + vneed + 0.1)
            viy1 = iy_of(min(y1, y2) - vneed - 0.1)
            viy2 = iy_of(max(y1, y2) + vneed + 0.1)
            for ix in range(vix1, vix2 + 1):
                x = gx_of(ix)
                for iy in range(viy1, viy2 + 1):
                    y = gy_of(iy)
                    if pt_seg_dist(x, y, x1, y1, x2, y2) < vneed:
                        via_ok[ix][iy] = False

        for vx, vy, vnet in routed_vias:
            if vnet == net_name:
                continue
            need = 0.17 + 0.30 + w / 2.0
            ix1 = ix_of(vx - need - 0.1)
            ix2 = ix_of(vx + need + 0.1)
            iy1 = iy_of(vy - need - 0.1)
            iy2 = iy_of(vy + need + 0.1)
            for ix in range(ix1, ix2 + 1):
                x = gx_of(ix)
                for iy in range(iy1, iy2 + 1):
                    y = gy_of(iy)
                    if math.hypot(x - vx, y - vy) < need:
                        blocked[0][ix][iy] = True
                        blocked[1][ix][iy] = True
            vneed = 0.68
            vix1 = ix_of(vx - vneed - 0.1)
            vix2 = ix_of(vx + vneed + 0.1)
            viy1 = iy_of(vy - vneed - 0.1)
            viy2 = iy_of(vy + vneed + 0.1)
            for ix in range(vix1, vix2 + 1):
                x = gx_of(ix)
                for iy in range(viy1, viy2 + 1):
                    y = gy_of(iy)
                    if math.hypot(x - vx, y - vy) < vneed:
                        via_ok[ix][iy] = False

        pad_nodes = []
        for p in plist:
            ix, iy = ix_of(p["cx"]), iy_of(p["cy"])
            for lyr in p["layers"]:
                for dx in range(-2, 3):
                    for dy in range(-2, 3):
                        nx, ny = ix + dx, iy + dy
                        if 0 <= nx < NX and 0 <= ny < NY:
                            blocked[lyr][nx][ny] = False
            pad_nodes.append((p["layers"][0], ix, iy, p["cx"], p["cy"], p["ref"], p["num"]))

        connected = {0}
        tree_nodes = {(pad_nodes[0][0], pad_nodes[0][1], pad_nodes[0][2])}

        for _, r1p1, r2p2, pts, lyr in pre_links:
            if _ != net_name:
                continue
            i1 = next((i for i, pn in enumerate(pad_nodes) if (pn[5], pn[6]) == r1p1), None)
            i2 = next((i for i, pn in enumerate(pad_nodes) if (pn[5], pn[6]) == r2p2), None)
            if i1 is not None and i2 is not None and (i1 in connected or i2 in connected):
                connected.add(i1)
                connected.add(i2)
                for i in (i1, i2):
                    for pl in plist[i]["layers"]:
                        tree_nodes.add((pl, pad_nodes[i][1], pad_nodes[i][2]))
                for px, py in pts:
                    tree_nodes.add((lyr, ix_of(px), iy_of(py)))

        for p_lyr in plist[0]["layers"]:
            tree_nodes.add((p_lyr, pad_nodes[0][1], pad_nodes[0][2]))

        while len(connected) < len(pad_nodes):
            changed = True
            while changed:
                changed = False
                for _, r1p1, r2p2, pts, lyr in pre_links:
                    if _ != net_name:
                        continue
                    i1 = next((i for i, pn in enumerate(pad_nodes) if (pn[5], pn[6]) == r1p1), None)
                    i2 = next((i for i, pn in enumerate(pad_nodes) if (pn[5], pn[6]) == r2p2), None)
                    if i1 is not None and i2 is not None and ((i1 in connected) != (i2 in connected)):
                        connected.add(i1)
                        connected.add(i2)
                        for i in (i1, i2):
                            for pl in plist[i]["layers"]:
                                tree_nodes.add((pl, pad_nodes[i][1], pad_nodes[i][2]))
                        for px, py in pts:
                            tree_nodes.add((lyr, ix_of(px), iy_of(py)))
                        changed = True
            if len(connected) >= len(pad_nodes):
                break

            unconn = [i for i in range(len(pad_nodes)) if i not in connected]
            best_pair = min(
                unconn,
                key=lambda i: min(
                    abs(pad_nodes[i][1] - tx) + abs(pad_nodes[i][2] - ty)
                    for tl, tx, ty in tree_nodes
                ),
            )
            t_lyr, t_ix, t_iy, t_cx, t_cy, t_ref, t_num = pad_nodes[best_pair]
            target_set = {(pl, t_ix, t_iy) for pl in plist[best_pair]["layers"]}

            pq = []
            g_score = {}
            parent = {}
            for node in tree_nodes:
                g_score[node] = 0.0
                h = math.hypot(node[1] - t_ix, node[2] - t_iy)
                heapq.heappush(pq, (h, 0.0, node, 0))

            found = None
            while pq:
                f_cost, g_cost, cur, last_dir = heapq.heappop(pq)
                if cur in target_set:
                    found = cur
                    break
                if g_cost > g_score.get(cur, 1e18):
                    continue
                cl, cx_i, cy_i = cur
                for d_idx, (dx, dy, step_cost) in enumerate(DIRS, 1):
                    nx_i, ny_i = cx_i + dx, cy_i + dy
                    if 0 <= nx_i < NX and 0 <= ny_i < NY and not blocked[cl][nx_i][ny_i]:
                        if antenna_segment_blocked(gx_of(cx_i), gy_of(cy_i), gx_of(nx_i), gy_of(ny_i), w):
                            continue
                        if dx != 0 and dy != 0:
                            if blocked[cl][cx_i + dx][cy_i] or blocked[cl][cx_i][cy_i + dy]:
                                continue
                        turn_pen = 0.0 if (last_dir == 0 or last_dir == d_idx) else 0.35
                        ng = g_cost + step_cost + turn_pen
                        nxt = (cl, nx_i, ny_i)
                        if ng < g_score.get(nxt, 1e18):
                            g_score[nxt] = ng
                            parent[nxt] = cur
                            h = math.hypot(nx_i - t_ix, ny_i - t_iy)
                            heapq.heappush(pq, (ng + h, ng, nxt, d_idx))
                ol = 1 - cl
                if via_ok[cx_i][cy_i] and not blocked[ol][cx_i][cy_i]:
                    ng = g_cost + 14.0
                    nxt = (ol, cx_i, cy_i)
                    if ng < g_score.get(nxt, 1e18):
                        g_score[nxt] = ng
                        parent[nxt] = cur
                        h = math.hypot(cx_i - t_ix, cy_i - t_iy)
                        heapq.heappush(pq, (ng + h, ng, nxt, 0))

            if found is None:
                print(f"ERROR: Could not route {net_name} to {t_ref}.{t_num} at ({t_cx}, {t_cy})")
                sys.exit(1)

            path = []
            cur = found
            while cur in parent:
                path.append(cur)
                cur = parent[cur]
            path.append(cur)
            path.reverse()

            for node in path:
                tree_nodes.add(node)
            for pl in plist[best_pair]["layers"]:
                tree_nodes.add((pl, t_ix, t_iy))
            connected.add(best_pair)

            start_pad_idx = next(
                (i for i, pn in enumerate(pad_nodes) if pn[1] == path[0][1] and pn[2] == path[0][2]),
                None,
            )
            pts_mm = []
            for idx_p, (pl, px_i, py_i) in enumerate(path):
                if idx_p == 0 and start_pad_idx is not None:
                    pts_mm.append((pl, pad_nodes[start_pad_idx][3], pad_nodes[start_pad_idx][4]))
                elif idx_p == len(path) - 1:
                    pts_mm.append((pl, t_cx, t_cy))
                else:
                    pts_mm.append((pl, gx_of(px_i), gy_of(py_i)))

            i = 0
            while i < len(pts_mm) - 1:
                l1, x1, y1 = pts_mm[i]
                l2, x2, y2 = pts_mm[i + 1]
                if l1 != l2:
                    add_via(x1, y1, net_name)
                    i += 1
                    continue
                j = i + 1
                dx0 = round(pts_mm[j][1] - x1, 4)
                dy0 = round(pts_mm[j][2] - y1, 4)
                while j + 1 < len(pts_mm) and pts_mm[j + 1][0] == l1:
                    dx1 = round(pts_mm[j + 1][1] - pts_mm[j][1], 4)
                    dy1 = round(pts_mm[j + 1][2] - pts_mm[j][2], 4)
                    if abs(dx0 * dy1 - dy0 * dx1) < 1e-5 and (dx0 * dx1 + dy0 * dy1) >= 0:
                        j += 1
                    else:
                        break
                add_seg(l1, x1, y1, pts_mm[j][1], pts_mm[j][2], w, net_name)
                i = j

    # ==========================================================================
    # 3. Add Silkscreen Labels & Orientation Guides on F.SilkS and B.SilkS
    # ==========================================================================
    def add_silk_text(txt, x, y, size=0.70, thick=0.12, rot=0, layer=pcb.F_SilkS):
        t = pcb.PCB_TEXT(b)
        t.thisown = 0
        t.SetText(txt)
        t.SetLayer(layer)
        t.SetPosition(pcb.VECTOR2I(pcb.FromMM(x), pcb.FromMM(y)))
        t.SetTextSize(pcb.VECTOR2I(pcb.FromMM(size), pcb.FromMM(size)))
        t.SetTextThickness(pcb.FromMM(thick))
        t.SetTextAngleDegrees(rot)
        if layer == pcb.B_SilkS:
            t.SetMirrored(True)
        b.Add(t)
        keep_refs.append(t)

    # Top title & SuperMini orientation markers
    add_silk_text("DragonV1SuperSimple", 101.62, 62.80, 0.70, 0.11)
    add_silk_text("5V", 107.00, 64.50, 0.65, 0.11)
    add_silk_text("GND", 107.00, 67.04, 0.65, 0.11)
    add_silk_text("3.3V", 107.00, 69.58, 0.65, 0.11)
    add_silk_text("CHECK PINOUT", 101.65, 70.20, 0.65, 0.11)
    add_silk_text("ANTENNA CLEAR ZONE", 101.62, 82.80, 0.60, 0.10)

    # Left-Side Sensor Labels (J3 Touch: 1=VCC top, 2=I/O mid, 3=GND bot; J5 Mic; J4 NFC; Bottom-Left LDR1)
    add_silk_text("VCC", 89.20, 62.50, 0.60, 0.10)
    add_silk_text("I/O", 89.20, 65.04, 0.60, 0.10)
    add_silk_text("GND", 89.20, 67.58, 0.60, 0.10)
    add_silk_text("J3 TCH", 88.80, 69.20, 0.60, 0.10)
    add_silk_text("J5 MIC", 90.50, 81.20, 0.60, 0.10)
    add_silk_text("J4 NFC", 90.50, 90.80, 0.60, 0.10)
    add_silk_text("LDR1", 89.77, 96.80, 0.65, 0.11)

    # Right-Side Power & Matrix Stack Labels (J2 8A Matrix, J6 8A In, C1 1000uF, J1 USB-C)
    add_silk_text("GND", 115.00, 62.60, 0.60, 0.10)
    add_silk_text("DAT", 115.00, 66.56, 0.60, 0.10)
    add_silk_text("5V",  115.00, 70.52, 0.60, 0.10)
    add_silk_text("J2 8A", 118.20, 73.16, 0.60, 0.10)

    add_silk_text("+5V", 115.00, 75.80, 0.60, 0.10)
    add_silk_text("GND", 115.00, 79.76, 0.60, 0.10)
    add_silk_text("J6 8A", 118.20, 81.90, 0.60, 0.10)

    add_silk_text("+ C1 1000uF -", 118.20, 92.00, 0.65, 0.11)
    add_silk_text("J1 USB-C 5V", 106.50, 88.80, 0.70, 0.11)

    # Back silkscreen summary (mirrored, inside central corridor clear of U1 pads)
    add_silk_text("DragonV1SuperSimple", 101.62, 66.00, 0.65, 0.11, 0, pcb.B_SilkS)
    add_silk_text("38.5x40.0mm 5V 7A", 101.62, 68.00, 0.65, 0.11, 0, pcb.B_SilkS)

    # ==========================================================================
    # 4. Add F.Cu & B.Cu GND Copper Zones with Antenna Cutout Hole and Fill
    # ==========================================================================
    for lyr in (pcb.F_Cu, pcb.B_Cu):
        gz = pcb.ZONE(b)
        gz.thisown = 0
        gz.SetNet(net_objs["GND"])
        gz.SetLayer(lyr)
        gz.SetLocalClearance(pcb.FromMM(0.20))
        gz.SetMinThickness(pcb.FromMM(0.20))
        gz.SetThermalReliefGap(pcb.FromMM(0.20))
        gz.SetThermalReliefSpokeWidth(pcb.FromMM(0.25))
        if hasattr(gz, "SetIslandRemovalMode") and hasattr(pcb, "ISLAND_REMOVAL_MODE_ALWAYS"):
            gz.SetIslandRemovalMode(pcb.ISLAND_REMOVAL_MODE_ALWAYS)
        # A separate rule area excludes pours, tracks, vias and pads on both layers.
        # Do not append hole points to the outer contour (Append defaults to aHole=-1).
        set_ground_boundary(gz)
        b.Add(gz)
        keep_refs.append(gz)

    keep_refs.append(add_rule_area(b))
    filler = pcb.ZONE_FILLER(b)
    filler.Fill(b.Zones())

    pcb.SaveBoard(str(PCB_FILE), b)
    print(f"Saved routed board: {len(routed_segs)} segments, {len(routed_vias)} vias.")

    drc_rpt = P / "checks/drc-routed.json"
    subprocess.run(
        [str(KICAD_CLI), "pcb", "drc", "--format", "json", "--refill-zones", "--all-track-errors", "--severity-all", "--schematic-parity", "-o", str(drc_rpt), str(PCB_FILE)],
        check=True,
    )
    drc_data = json.loads(drc_rpt.read_text(encoding="utf-8"))
    v_list = drc_data.get("violations", [])
    u_list = drc_data.get("unconnected_items", [])
    p_list = drc_data.get("schematic_parity", [])
    print(f"Routed DRC: violations={len(v_list)}, unconnected={len(u_list)}, parity={len(p_list)}")
    for v in v_list[:20]:
        print("  VIOLATION:", v.get("type"), v.get("severity"), v.get("description"))
        for it in v.get("items", []):
            print("    ->", it.get("description"), it.get("pos"))
    for u in u_list[:20]:
        print("  UNCONN:", u.get("type"), u.get("description"))
        for it in u.get("items", []):
            print("    ->", it.get("description"), it.get("pos"))

if __name__ == "__main__":
    route_all()
