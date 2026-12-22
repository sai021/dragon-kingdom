"""Deterministic 2-layer PCB router & GND copper zone filler for DragonV1Simplified."""
from pathlib import Path
import heapq, json, math, subprocess, sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / ".tools/v2-python"))
import pcbnew as pcb

P = Path(__file__).resolve().parents[1]
KICAD_CLI = ROOT / ".tools/KiCad/10.0/bin/kicad-cli.exe"
PCB_FILE = P / "kicad/DragonV1Simplified.kicad_pcb"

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

def inside_board(x, y, margin=0.36):
    if y < 62.45 + margin or y > 100.55 - margin:
        return False
    if y <= 87.55 - margin:
        return (91.30 + margin) <= x <= (119.05 - margin)
    elif y < 88.10 + margin:
        return (91.30 + margin) <= x <= (110.75 - margin)
    else:
        return (89.25 + margin) <= x <= (110.75 - margin)

def in_antenna_keepout(x, y):
    return x <= 110.55 and y <= 68.35

def route_all():
    b = pcb.LoadBoard(str(PCB_FILE))
    keep_refs = []
    for t in list(b.GetTracks()):
        b.Remove(t)
        keep_refs.append(t)
    for z in list(b.Zones()):
        b.Remove(z)
        keep_refs.append(z)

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
            w, h = (pcb.ToMM(sz.y), pcb.ToMM(sz.x)) if ang in (90, 270) else (pcb.ToMM(sz.x), pcb.ToMM(sz.y))
            cx, cy = round(pcb.ToMM(pos.x), 4), round(pcb.ToMM(pos.y), 4)
            attr = p.GetAttribute()
            layers = (0, 1) if attr in (pcb.PAD_ATTRIB_PTH, pcb.PAD_ATTRIB_NPTH) else (0,)
            dsz = p.GetDrillSize()
            dw, dh = (pcb.ToMM(dsz.y), pcb.ToMM(dsz.x)) if ang in (90, 270) else (pcb.ToMM(dsz.x), pcb.ToMM(dsz.y))
            drill = round(max(dw, dh), 4) if attr in (pcb.PAD_ATTRIB_PTH, pcb.PAD_ATTRIB_NPTH) else 0.0
            pinfo = {
                "ref": ref,
                "num": p.GetNumber(),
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

    for n, plist in list(net_pads.items()):
        uniq = []
        for p in plist:
            if p["ref"] == "U1" and p["num"] == "41" and any(q["ref"] == "U1" and q["num"] == "41" for q in uniq):
                continue
            if not any(abs(p["cx"] - q["cx"]) < 0.02 and abs(p["cy"] - q["cy"]) < 0.02 for q in uniq):
                uniq.append(p)
        net_pads[n] = uniq

    STEP = 0.10
    X0, Y0 = 89.20, 62.40
    NX = int(round((119.10 - X0) / STEP)) + 1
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
            if inside_board(x, y, 0.36) and not in_antenna_keepout(x, y):
                valid_cell[ix][iy] = True

    routed_segs = []
    routed_vias = []

    def add_seg(layer, x1, y1, x2, y2, w, net_name):
        if abs(x1 - x2) < 1e-4 and abs(y1 - y2) < 1e-4:
            return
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

    def add_via(x, y, net_name):
        if any(math.hypot(x - vx, y - vy) < 0.65 for vx, vy, vn in routed_vias if vn == net_name):
            return
        v = pcb.PCB_VIA(b)
        v.thisown = 0
        v.SetPosition(pcb.VECTOR2I(pcb.FromMM(x), pcb.FromMM(y)))
        v.SetWidth(pcb.FromMM(0.60))
        v.SetDrill(pcb.FromMM(0.30))
        v.SetNet(net_objs[net_name])
        b.Add(v)
        keep_refs.append(v)
        routed_vias.append((x, y, net_name))
        holes.append((x, y, 0.15, 0.15, net_name))

    # Pre-route clean local F.Cu jumpers inside/between adjacent components
    pre_links = []  # (net, (ref1, pin1), (ref2, pin2), pts)
    def pre_route(net, r1p1, r2p2, pts, layer=0, w=0.20):
        p1 = pad_by_ref[r1p1]
        p2 = pad_by_ref[r2p2]
        full = [(p1["cx"], p1["cy"])] + pts + [(p2["cx"], p2["cy"])]
        for (xa, ya), (xb, yb) in zip(full, full[1:]):
            add_seg(layer, xa, ya, xb, yb, w, net)
        pre_links.append((net, r1p1, r2p2, full, layer))

    # 1. U3.5 (+3V3) <-> U3.1 (+3V3) inside U3 body + F.Cu bridge to LDR1.1 & right-edge F.Cu bridge M2.3 <-> LDR1.1
    pre_route("+3V3", ("U3", "5"), ("U3", "1"), [(108.45, 89.60), (108.45, 88.65)], w=0.18, layer=0)
    pre_route("+3V3", ("U3", "1"), ("LDR1", "1"), [(108.45, 88.65), (108.45, 88.405), (109.00, 87.855), (109.00, 86.75), (113.90, 86.75)], w=0.18, layer=0)
    pre_route("+3V3", ("M2", "3"), ("LDR1", "1"), [(118.69, 68.68), (118.69, 85.40), (116.15, 85.40), (115.30, 86.55)], w=0.16, layer=0)
    # 2. U2.1 (+5V) <-> U2.3 (+5V) inside U2 body (Y=93.95, clear of U2.2 and C2.2)
    pre_route("+5V", ("U2", "1"), ("U2", "3"), [(105.50, 93.95), (107.40, 93.95)])
    # 3. D1 flow-through pairs
    pre_route("USB_DM_CONN", ("D1", "1"), ("D1", "6"), [])
    pre_route("USB_DP_CONN", ("D1", "3"), ("D1", "4"), [])
    # 4. Left +3V3 column bus + bottom-left F.Cu link around H1 to C3.1
    pre_route("+3V3", ("R12", "1"), ("R13", "1"), [])
    pre_route("+3V3", ("R13", "1"), ("R6", "1"), [])
    pre_route("+3V3", ("R6", "1"), ("C5", "1"), [])
    pre_route("+3V3", ("C5", "1"), ("R5", "1"), [])
    pre_route("+3V3", ("J3", "2"), ("R6", "1"), [])
    pre_route("+3V3", ("C5", "1"), ("C3", "1"), [(92.65, 92.35), (92.65, 96.25), (89.80, 96.25), (89.80, 100.05), (94.20, 100.05)], w=0.18, layer=0)
    pre_route("NFC_SDA_TX", ("U1", "10"), ("R12", "2"), [(93.30, 80.82), (95.65, 83.17), (95.65, 85.50), (93.3825, 85.50), (93.3825, 88.75)], w=0.16, layer=0)
    # 5. ESP_EN R5.2 <-> C6.1
    pre_route("ESP_EN", ("R5", "2"), ("C6", "1"), [])
    # 6. Upper-right +3V3 column bus + M2.3 link + MIC_SD M1.4 <-> R11.1 link
    pre_route("+3V3", ("C10", "1"), ("C11", "1"), [])
    pre_route("+3V3", ("C11", "1"), ("C4", "1"), [])
    pre_route("+3V3", ("C10", "1"), ("M2", "3"), [(114.075, 68.05), (117.12, 68.05)])
    pre_route("MIC_SD", ("M1", "4"), ("R11", "1"), [(112.95, 71.07), (112.95, 73.15)], w=0.18, layer=0)
    # 7. Upper-right GND column buses
    pre_route("GND", ("C10", "2"), ("C11", "2"), [])
    pre_route("GND", ("C11", "2"), ("C4", "2"), [])
    pre_route("GND", ("C4", "2"), ("R11", "2"), [])
    pre_route("GND", ("R11", "2"), ("J2", "2"), [(116.50, 73.15)])
    pre_route("GND", ("SW1", "2"), ("SW2", "2"), [])
    pre_route("GND", ("SW1", "2"), ("M2", "1"), [(116.80, 64.10), (117.25, 63.60)])
    pre_route("GND", ("M1", "6"), ("C1", "2"), [(112.60, 77.20), (114.85, 77.20)], layer=0)
    pre_route("GND", ("C5", "2"), ("R1", "2"), [(93.70, 92.20), (94.00, 91.90), (94.30, 91.70), (94.50, 91.70)], w=0.18, layer=0)
    pre_route("GND", ("R1", "2"), ("J1", "A1"), [(94.90, 91.70), (95.10, 91.80), (95.50, 92.20), (95.50, 92.30), (96.60, 93.40), (96.70, 93.60)], w=0.18, layer=0)
    # 8. Lower-center GND column bus (C9.2, C7.2, C8.2) and local GND stitching vias
    pre_route("GND", ("C9", "2"), ("C7", "2"), [])
    pre_route("GND", ("C7", "2"), ("C8", "2"), [])
    pre_route("GND", ("C7", "2"), ("U3", "2"), [(105.625, 89.60), (106.15, 89.60)], layer=0)
    add_via(106.15, 89.60, "GND")
    pre_route("GND", ("R8", "2"), ("R2", "2"), [])
    add_seg(0, 102.875, 91.45, 102.875, 92.35, 0.20, "GND")
    add_via(102.875, 92.35, "GND")
    pre_route("GND", ("U2", "2"), ("C2", "2"), [(106.45, 96.50)], layer=0)
    add_seg(1, 90.30, 89.20, 91.90, 89.20, 0.20, "GND")
    add_seg(1, 91.90, 89.20, 91.90, 69.39, 0.20, "GND")
    add_seg(1, 91.90, 69.39, 93.80, 69.39, 0.20, "GND")
    add_via(93.80, 69.39, "GND")
    add_seg(0, 92.35, 69.39, 93.80, 69.39, 0.20, "GND")
    pre_links.append(("GND", ("J3", "1"), ("U1", "1"), [], 1))
    add_seg(0, 97.7125, 90.50, 98.65, 90.45, 0.20, "GND")
    add_via(98.65, 90.45, "GND")
    pre_links.append(("GND", ("D1", "2"), ("J3", "1"), [], 1))

    # Order nets: short local signals first, then cross-board signals, then power & GND
    net_order = [
        "USB_DM_CONN",
        "USB_DP_CONN",
        "CC1",
        "CC2",
        "USB_DM",
        "USB_DP",
        "VBUS_ADC",
        "VBUS_RAW",
        "LED_DATA_3V3",
        "LED_DATA_5V",
        "LED_DIN",
        "NFC_SCL_RX",
        "BOOT_N",
        "NFC_SDA_TX",
        "ESP_EN",
        "MIC_SD",
        "MIC_SCK",
        "MIC_WS",
        "LIGHT_ADC",
        "+5V",
        "TOUCH_OUT",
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
        w = 0.20
        clr = 0.165 + w / 2.0
        hole_clr = 0.215 + w / 2.0

        blocked = [[[False] * NY for _ in range(NX)] for _ in range(2)]
        via_ok = [[True] * NY for _ in range(NX)]
        via_pad_margin = 0.165 + 0.30
        via_hole_margin = 0.52  # >= 0.20mm hole_clearance + 0.30mm via copper radius

        for ix in range(NX):
            for iy in range(NY):
                if not valid_cell[ix][iy]:
                    blocked[0][ix][iy] = True
                    blocked[1][ix][iy] = True
                    via_ok[ix][iy] = False
                else:
                    x, y = gx_of(ix), gy_of(iy)
                    if not inside_board(x, y, 0.56) or (x <= 110.80 and y <= 68.50):
                        via_ok[ix][iy] = False

        for p in pads:
            if p["net"] == net_name:
                continue
            rx1, ry1, rx2, ry2 = p["rx1"], p["ry1"], p["rx2"], p["ry2"]
            ixmin = max(0, ix_of(rx1 - via_pad_margin - 0.2))
            ixmax = min(NX - 1, ix_of(rx2 + via_pad_margin + 0.2))
            iymin = max(0, iy_of(ry1 - via_pad_margin - 0.2))
            iymax = min(NY - 1, iy_of(ry2 + via_pad_margin + 0.2))
            for ix in range(ixmin, ixmax + 1):
                x = gx_of(ix)
                for iy in range(iymin, iymax + 1):
                    y = gy_of(iy)
                    d = pt_rect_dist(x, y, rx1, ry1, rx2, ry2)
                    if d < clr:
                        for l in p["layers"]:
                            blocked[l][ix][iy] = True
                    if d < via_pad_margin:
                        via_ok[ix][iy] = False

        for hx, hy, hradx, hrady, hnet in holes:
            vhm = 0.52 if max(hradx, hrady) > 1.0 else 0.41
            margin_x = max(hole_clr + hradx if hnet != net_name else 0.0, vhm + hradx)
            margin_y = max(hole_clr + hrady if hnet != net_name else 0.0, vhm + hrady)
            ixmin = max(0, ix_of(hx - margin_x - 0.2))
            ixmax = min(NX - 1, ix_of(hx + margin_x + 0.2))
            iymin = max(0, iy_of(hy - margin_y - 0.2))
            iymax = min(NY - 1, iy_of(hy + margin_y + 0.2))
            for ix in range(ixmin, ixmax + 1):
                x = gx_of(ix)
                for iy in range(iymin, iymax + 1):
                    y = gy_of(iy)
                    if abs(hradx - hrady) < 1e-4:
                        d = math.hypot(x - hx, y - hy) - hradx
                    else:
                        d = pt_rect_dist(x, y, hx - hradx, hy - hrady, hx + hradx, hy + hrady)
                    if hnet != net_name and d < hole_clr:
                        blocked[0][ix][iy] = True
                        blocked[1][ix][iy] = True
                    if d < vhm:
                        via_ok[ix][iy] = False

        for sl, sx1, sy1, sx2, sy2, sw, snet in routed_segs:
            if snet == net_name:
                continue
            sc = 0.165 + (w + sw) / 2.0
            vc = 0.165 + 0.30 + sw / 2.0
            ixmin = max(0, ix_of(min(sx1, sx2) - vc - 0.2))
            ixmax = min(NX - 1, ix_of(max(sx1, sx2) + vc + 0.2))
            iymin = max(0, iy_of(min(sy1, sy2) - vc - 0.2))
            iymax = min(NY - 1, iy_of(max(sy1, sy2) + vc + 0.2))
            for ix in range(ixmin, ixmax + 1):
                x = gx_of(ix)
                for iy in range(iymin, iymax + 1):
                    y = gy_of(iy)
                    d = pt_seg_dist(x, y, sx1, sy1, sx2, sy2)
                    if d < sc:
                        blocked[sl][ix][iy] = True
                    if d < vc:
                        via_ok[ix][iy] = False

        for vx, vy, vnet in routed_vias:
            if vnet == net_name:
                continue
            sc = 0.165 + 0.30 + w / 2.0
            vc = 0.165 + 0.60
            ixmin = max(0, ix_of(vx - vc - 0.2))
            ixmax = min(NX - 1, ix_of(vx + vc + 0.2))
            iymin = max(0, iy_of(vy - vc - 0.2))
            iymax = min(NY - 1, iy_of(vy + vc + 0.2))
            for ix in range(ixmin, ixmax + 1):
                x = gx_of(ix)
                for iy in range(iymin, iymax + 1):
                    y = gy_of(iy)
                    d = math.hypot(x - vx, y - vy)
                    if d < sc:
                        blocked[0][ix][iy] = True
                        blocked[1][ix][iy] = True
                    if d < vc:
                        via_ok[ix][iy] = False

        pad_nodes = []
        pad_idx_map = {}
        for idx, p in enumerate(plist):
            pad_idx_map[(p["ref"], str(p["num"]))] = idx
            cx, cy = p["cx"], p["cy"]
            candidates = []
            for ix in range(max(0, ix_of(p["rx1"] - 0.55)), min(NX - 1, ix_of(p["rx2"] + 0.55)) + 1):
                for iy in range(max(0, iy_of(p["ry1"] - 0.55)), min(NY - 1, iy_of(p["ry2"] + 0.55)) + 1):
                    x, y = gx_of(ix), gy_of(iy)
                    for l in p["layers"]:
                        if not blocked[l][ix][iy]:
                            ok = True
                            for op in pads:
                                if op["net"] != net_name and l in op["layers"]:
                                    if seg_rect_dist(cx, cy, x, y, op["rx1"], op["ry1"], op["rx2"], op["ry2"]) < clr:
                                        ok = False
                                        break
                            if ok:
                                for hx, hy, hradx, hrady, hnet in holes:
                                    if hnet != net_name:
                                        if abs(hradx - hrady) < 1e-4:
                                            hd = pt_seg_dist(hx, hy, cx, cy, x, y) - hradx
                                        else:
                                            hd = seg_rect_dist(cx, cy, x, y, hx - hradx, hy - hrady, hx + hradx, hy + hrady)
                                        if hd < hole_clr:
                                            ok = False
                                            break
                            if ok:
                                for sl, sx1, sy1, sx2, sy2, sw, snet in routed_segs:
                                    if snet != net_name and sl == l:
                                        if seg_seg_dist(cx, cy, x, y, sx1, sy1, sx2, sy2) < 0.165 + (w + sw) / 2.0:
                                            ok = False
                                            break
                            if ok:
                                candidates.append((math.hypot(x - cx, y - cy), l, ix, iy))
            candidates.sort()
            if not candidates:
                ix, iy = ix_of(cx), iy_of(cy)
                l = p["layers"][0]
                blocked[l][ix][iy] = False
                candidates.append((0.0, l, ix, iy))
            pad_nodes.append((p, [(l, ix, iy) for _, l, ix, iy in candidates[:36]]))

        # Group pads already joined by pre_links into initial connected components
        comp_id = list(range(len(pad_nodes)))
        def find_c(i):
            while comp_id[i] != i:
                comp_id[i] = comp_id[comp_id[i]]
                i = comp_id[i]
            return i
        for lnet, r1p1, r2p2, pts, lyr in pre_links:
            if lnet == net_name and r1p1 in pad_idx_map and r2p2 in pad_idx_map:
                c1, c2 = find_c(pad_idx_map[r1p1]), find_c(pad_idx_map[r2p2])
                if c1 != c2:
                    comp_id[c2] = c1

        groups = {}
        for idx in range(len(pad_nodes)):
            r = find_c(idx)
            groups.setdefault(r, []).append(idx)

        comp_list = list(groups.values())
        unvisited_comps = set(range(len(comp_list)))

        while unvisited_comps:
            seed_c = min(unvisited_comps)
            unvisited_comps.remove(seed_c)
            connected_tree = set()
            pad_owner = {}
            for pidx in comp_list[seed_c]:
                p_obj, cands = pad_nodes[pidx]
                for st in cands:
                    connected_tree.add(st)
                    pad_owner[st] = p_obj

            while unvisited_comps:
                target_set = set()
                target_owner = {}
                target_comp = {}
                for cidx in unvisited_comps:
                    for pidx in comp_list[cidx]:
                        p_obj, cands = pad_nodes[pidx]
                        for st in cands:
                            target_set.add(st)
                            target_owner[st] = p_obj
                            target_comp[st] = cidx

                comp_reps = [
                    (
                        cidx,
                        sum(gx_of(ix) for pidx in comp_list[cidx] for _, ix, _ in pad_nodes[pidx][1])
                        / max(1, sum(len(pad_nodes[pidx][1]) for pidx in comp_list[cidx])),
                        sum(gy_of(iy) for pidx in comp_list[cidx] for _, _, iy in pad_nodes[pidx][1])
                        / max(1, sum(len(pad_nodes[pidx][1]) for pidx in comp_list[cidx])),
                    )
                    for cidx in unvisited_comps
                ]
                def heur(x, y):
                    return min(math.hypot(x - rx, y - ry) for _, rx, ry in comp_reps) * 0.95

                pq = []
                dist = {}
                parent = {}

                for state in connected_tree:
                    l, ix, iy = state
                    dist[state] = 0.0
                    h = heur(gx_of(ix), gy_of(iy))
                    heapq.heappush(pq, (h, 0.0, state))

                found = None
                while pq:
                    f_cost, g_cost, cur = heapq.heappop(pq)
                    if cur in target_set:
                        found = cur
                        break
                    if g_cost > dist.get(cur, 1e18):
                        continue
                    l, ix, iy = cur
                    x1, y1 = gx_of(ix), gy_of(iy)

                    for dx, dy, step_len in DIRS:
                        nx, ny = ix + dx, iy + dy
                        if 0 <= nx < NX and 0 <= ny < NY and not blocked[l][nx][ny]:
                            if dx != 0 and dy != 0:
                                if blocked[l][ix + dx][iy] or blocked[l][ix][iy + dy]:
                                    continue
                            nxt = (l, nx, ny)
                            # Directional preference: F.Cu prefers horizontal, B.Cu prefers vertical (crosses U1 bottom row & C1)
                            if l == 0:
                                dir_pen = 1.0 if dy == 0 else (1.35 if dx == 0 else 1.2)
                            else:
                                dir_pen = 1.05 if dx == 0 else (1.40 if dy == 0 else 1.25)
                            ng = g_cost + step_len * STEP * dir_pen
                            if ng < dist.get(nxt, 1e18):
                                dist[nxt] = ng
                                parent[nxt] = cur
                                h = heur(gx_of(nx), gy_of(ny))
                                heapq.heappush(pq, (ng + h, ng, nxt))

                    if via_ok[ix][iy]:
                        nl = 1 - l
                        if not blocked[nl][ix][iy]:
                            nxt = (nl, ix, iy)
                            ng = g_cost + 0.9
                            if ng < dist.get(nxt, 1e18):
                                dist[nxt] = ng
                                parent[nxt] = cur
                                h = heur(x1, y1)
                                heapq.heappush(pq, (ng + h, ng, nxt))

                if found is None:
                    for cidx in sorted(unvisited_comps):
                        rep_pad = pad_nodes[comp_list[cidx][0]][0]
                        if net_name == "GND":
                            if any(
                                len(pad_nodes[pidx][0]["layers"]) == 2
                                or any(cl == 1 for cl, _, _ in pad_nodes[pidx][1])
                                for pidx in comp_list[cidx]
                            ):
                                continue
                            # Fallback: drop a local GND stitching via at the nearest unblocked via_ok cell
                            q = []
                            vdist = {}
                            vpar = {}
                            vown = {}
                            for pidx in comp_list[cidx]:
                                p_obj, cands = pad_nodes[pidx]
                                for st in cands:
                                    vdist[st] = 0.0
                                    vown[st] = p_obj
                                    heapq.heappush(q, (0.0, st))
                            vfound = None
                            while q:
                                dcur, cur = heapq.heappop(q)
                                if dcur > vdist.get(cur, 1e18):
                                    continue
                                l, ix, iy = cur
                                vx_cand, vy_cand = gx_of(ix), gy_of(iy)
                                if (
                                    via_ok[ix][iy]
                                    and not blocked[0][ix][iy]
                                    and not blocked[1][ix][iy]
                                    and all(math.hypot(vx_cand - vx, vy_cand - vy) >= 0.65 for vx, vy, _ in routed_vias)
                                ):
                                    vfound = cur
                                    break
                                for dx, dy, step_len in DIRS:
                                    nx, ny = ix + dx, iy + dy
                                    if 0 <= nx < NX and 0 <= ny < NY and not blocked[l][nx][ny]:
                                        if dx != 0 and dy != 0 and (blocked[l][ix + dx][iy] or blocked[l][ix][iy + dy]):
                                            continue
                                        nxt = (l, nx, ny)
                                        nd = dcur + step_len * STEP
                                        if nd < vdist.get(nxt, 1e18):
                                            vdist[nxt] = nd
                                            vpar[nxt] = cur
                                            heapq.heappush(q, (nd, nxt))
                            if vfound is not None:
                                vpath = [vfound]
                                cur = vfound
                                while cur in vpar:
                                    cur = vpar[cur]
                                    vpath.append(cur)
                                vpath.reverse()
                                sp = vown[vpath[0]]
                                add_seg(vpath[0][0], sp["cx"], sp["cy"], gx_of(vpath[0][1]), gy_of(vpath[0][2]), w, "GND")
                                for (la, ixa, iya), (lb, ixb, iyb) in zip(vpath, vpath[1:]):
                                    add_seg(la, gx_of(ixa), gy_of(iya), gx_of(ixb), gy_of(iyb), w, "GND")
                                add_via(gx_of(vfound[1]), gy_of(vfound[2]), "GND")
                                print(f"Added local GND via at ({gx_of(vfound[1]):.2f}, {gy_of(vfound[2]):.2f}) for {rep_pad['ref']}.{rep_pad['num']}", flush=True)
                                continue
                        print(f"FAILED TO ROUTE {net_name} to {rep_pad['ref']}.{rep_pad['num']}!", flush=True)
                    unvisited_comps.clear()
                    break

                reached_c = target_comp[found]
                path = [found]
                cur = found
                while cur in parent:
                    cur = parent[cur]
                    path.append(cur)
                path.reverse()

                if path[0] in pad_owner:
                    sp = pad_owner[path[0]]
                    sl0, six0, siy0 = path[0]
                    add_seg(sl0, sp["cx"], sp["cy"], gx_of(six0), gy_of(siy0), w, net_name)

                for st in path:
                    connected_tree.add(st)
                for pidx in comp_list[reached_c]:
                    p_obj, cands = pad_nodes[pidx]
                    for st in cands:
                        connected_tree.add(st)
                        pad_owner[st] = p_obj

                i = 0
                while i < len(path) - 1:
                    l1, ix1, iy1 = path[i]
                    l2, ix2, iy2 = path[i + 1]
                    if l1 != l2:
                        add_via(gx_of(ix1), gy_of(iy1), net_name)
                        i += 1
                    else:
                        dx, dy = ix2 - ix1, iy2 - iy1
                        j = i + 1
                        while j + 1 < len(path):
                            l3, ix3, iy3 = path[j + 1]
                            if l3 == l1 and (ix3 - path[j][1]) == dx and (iy3 - path[j][2]) == dy:
                                j += 1
                            else:
                                break
                        add_seg(l1, gx_of(ix1), gy_of(iy1), gx_of(path[j][1]), gy_of(path[j][2]), w, net_name)
                        i = j

                target_pad = target_owner[found]
                fl, fix, fiy = found
                add_seg(fl, gx_of(fix), gy_of(fiy), target_pad["cx"], target_pad["cy"], w, net_name)
                if len(target_pad["layers"]) == 2:
                    connected_tree.add((1 - fl, fix, fiy))

                unvisited_comps.remove(reached_c)

    d1_gnd_bridge = [(98.65, 90.45), (98.65, 89.00), (100.20, 87.45), (101.16, 88.45), (101.16, 89.39), (101.64, 89.71), (102.875, 90.95), (102.875, 92.35)]
    for (xa, ya), (xb, yb) in zip(d1_gnd_bridge, d1_gnd_bridge[1:]):
        add_seg(1, xa, ya, xb, yb, 0.16, "GND")

    print(f"Routed {len(routed_segs)} segments and {len(routed_vias)} vias across signal/power/GND nets.", flush=True)

    kz = pcb.ZONE(b)
    kz.thisown = 0
    kz.SetIsRuleArea(True)
    kz.SetDoNotAllowTracks(True)
    kz.SetDoNotAllowVias(True)
    kz.SetDoNotAllowZoneFills(True)
    klayers = pcb.LSET()
    klayers.AddLayer(pcb.F_Cu)
    klayers.AddLayer(pcb.B_Cu)
    kz.SetLayerSet(klayers)
    kpoly = kz.Outline()
    kpoly.NewOutline()
    for kx, ky in [(91.30, 62.45), (110.40, 62.45), (110.40, 68.10), (91.30, 68.10)]:
        kpoly.Append(int(pcb.FromMM(kx)), int(pcb.FromMM(ky)))
    b.Add(kz)
    keep_refs.append(kz)

    outline_pts = [
        (91.30, 62.45),
        (119.05, 62.45),
        (119.05, 87.55),
        (110.75, 87.55),
        (110.75, 100.55),
        (89.25, 100.55),
        (89.25, 88.10),
        (91.30, 88.10),
    ]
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
        gpoly = gz.Outline()
        gpoly.NewOutline()
        for gx, gy in outline_pts:
            gpoly.Append(int(pcb.FromMM(gx)), int(pcb.FromMM(gy)))
        b.Add(gz)
        keep_refs.append(gz)

    filler = pcb.ZONE_FILLER(b)
    filler.Fill(b.Zones())

    pcb.SaveBoard(str(PCB_FILE), b)
    drc_rpt = P / "checks/drc-routed.json"
    subprocess.run(
        [str(KICAD_CLI), "pcb", "drc", "--format", "json", "--severity-all", "--schematic-parity", "-o", str(drc_rpt), str(PCB_FILE)],
        check=True,
    )
    d = json.loads(drc_rpt.read_text(encoding="utf-8"))
    print("ROUTED DRC -> violations:", len(d.get("violations", [])), "unconnected:", len(d.get("unconnected_items", [])), "parity:", len(d.get("schematic_parity", [])), flush=True)
    for v in d.get("violations", [])[:20]:
        items = " <-> ".join(i["description"] for i in v.get("items", []))
        print("  VIOL:", v["type"], "|", v["description"], "|", items, flush=True)
    for u in d.get("unconnected_items", [])[:20]:
        items = " <-> ".join(i["description"] for i in u.get("items", []))
        print("  UNCONN:", items, flush=True)

if __name__ == "__main__":
    import traceback
    try:
        route_all()
    except Exception:
        traceback.print_exc()
