"""Replace the two-pad prototype switches with TS-2630-B four-terminal lands.

Run once on the routed board, then run native DRC and the manufacturing exporter.
The manufacturer's 3.50 x 2.60 mm recommended pattern has 0.55 x 0.70 mm
lands at (+/-1.475, +/-0.95) mm. The duplicate numbers reflect the two
internally common terminal pairs in the schematic's two-pin push switch.
"""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / ".tools/v2-python"))
import pcbnew as pcb

PROJECT = Path(__file__).resolve().parents[1]
BOARD = PROJECT / "kicad/DragonV1Simplified.kicad_pcb"
FOOTPRINT = PROJECT / "kicad/DragonV1S.pretty/Local__SW_SMD_3.0x2.6mm.kicad_mod"

def mm(x): return pcb.FromMM(x)
def xy(x, y): return pcb.VECTOR2I(mm(x), mm(y))
def point(item): return (round(pcb.ToMM(item.x), 3), round(pcb.ToMM(item.y), 3))

b = pcb.LoadBoard(str(BOARD))
print("Loaded board", flush=True)
switches = {f.GetReference(): f for f in b.GetFootprints() if f.GetReference() in ("SW1", "SW2")}
if set(switches) != {"SW1", "SW2"}:
    raise ValueError("Both switches are required")
for ref, f in switches.items():
    print("Updating", ref, flush=True)
    pads = list(f.Pads())
    if len(pads) != 2:
        raise ValueError(f"{ref} no longer has the expected original two pads")
    nets = {pad.GetNumber(): pad.GetNet() for pad in pads}
    layers = pads[0].GetLayerSet()
    cx, cy = point(f.GetPosition())
    for pad in pads:
        f.Remove(pad)
    cy = 64.0 if ref == "SW1" else 66.75
    f.SetPosition(xy(cx, cy))
    for number, dx, dy in (
        ("1", -1.475, -0.95), ("1", 1.475, -0.95),
        ("2", -1.475, 0.95), ("2", 1.475, 0.95),
    ):
        pad = pcb.PAD(f)
        pad.SetNumber(number)
        pad.SetAttribute(pcb.PAD_ATTRIB_SMD)
        pad.SetShape(pcb.PAD_SHAPE_RECT)
        pad.SetSize(xy(0.55, 0.70))
        pad.SetLayerSet(layers)
        pad.SetNet(nets[number])
        f.Add(pad)
        pad.SetPosition(xy(cx + dx, cy + dy))
    f.SetLibDescription("XKB TS-2630-B four-terminal 3.0x2.6mm switch; JLCPCB C1121888")
print("Updated pads", flush=True)

# Remove the old stubs and old ground link that would cross the new signal lands.
remove_endpoints = {(113.45,64.1),(116.25,64.1),(113.45,66.9),(116.25,66.9)}
remove_segments = {
    frozenset(((116.25,64.1),(116.25,66.9))),
    frozenset(((116.0,67.1),(116.25,66.9))),
    frozenset(((115.7,67.4),(116.0,67.1))),
    frozenset(((113.2,67.3),(113.3,67.2))),
    frozenset(((112.5,65.0),(113.2,64.3))),
    frozenset(((115.625,69.0),(115.7,68.7))),
    frozenset(((115.7,68.7),(115.7,67.4))),
    frozenset(((116.4,75.5),(116.4,67.5))),
    frozenset(((116.4,67.5),(117.6,66.3))),
    frozenset(((114.075,69.0),(114.075,68.05))),
    frozenset(((114.075,68.05),(117.12,68.05))),
    frozenset(((117.12,68.05),(117.75,68.68))),
}
all_tracks = list(b.GetTracks())
for track in all_tracks:
    if isinstance(track, pcb.PCB_VIA):
        continue
    a, z = point(track.GetStart()), point(track.GetEnd())
    if a in remove_endpoints or z in remove_endpoints or frozenset((a,z)) in remove_segments:
        b.Remove(track)
for via in all_tracks:
    if isinstance(via, pcb.PCB_VIA) and point(via.GetPosition()) in ((113.2,67.3),(115.7,67.4),(115.7,68.7)):
        b.Remove(via)

net = {n.GetNetname(): n for n in b.GetNetInfo().NetsByNetcode().values()}
print("Updated old tracks", flush=True)
def trace(name, a, z, layer=pcb.F_Cu, width=0.16):
    t = pcb.PCB_TRACK(b)
    t.SetStart(xy(*a)); t.SetEnd(xy(*z))
    t.SetWidth(mm(width)); t.SetLayer(layer); t.SetNet(net[name])
    b.Add(t)

# Pair the two top contacts and two bottom contacts of each switch.
for name, cx, cy in (("ESP_EN",114.85,64.0),("BOOT_N",114.85,66.75)):
    trace(name,(cx-1.475,cy-0.95),(cx+1.475,cy-0.95))
    trace("GND",(cx-1.475,cy+0.95),(cx+1.475,cy+0.95))

# Reconnect the existing switch nets to the new lands.
trace("ESP_EN",(112.5,65.0),(112.7,64.3))
trace("ESP_EN",(112.7,64.3),(113.2,63.05))
trace("ESP_EN",(113.2,63.05),(113.375,63.05))
trace("BOOT_N",(113.2,67.3),(112.55,67.3),pcb.B_Cu)
trace("BOOT_N",(112.55,67.3),(113.1,66.8))
trace("BOOT_N",(113.1,66.8),(113.375,65.8))
trace("GND",(116.325,65.0),(116.9,64.65))
trace("GND",(116.9,64.65),(116.8,64.1))
trace("GND",(116.325,67.7),(117.0,67.6))
trace("GND",(115.625,69.0),(115.2,69.6),width=0.2)
trace("+3V3",(114.075,69.0),(114.075,68.3),width=0.2)
trace("+3V3",(114.075,68.3),(117.12,68.3),width=0.15)
trace("+3V3",(117.12,68.3),(117.75,68.68),width=0.2)
trace("TOUCH_OUT",(116.4,75.5),(115.9,75.5),pcb.B_Cu,width=0.2)
trace("TOUCH_OUT",(115.9,75.5),(115.9,67.5),pcb.B_Cu,width=0.2)
trace("TOUCH_OUT",(115.9,67.5),(117.6,66.3),pcb.B_Cu,width=0.2)

for x, y, name in ((116.9,64.65,"GND"),(117.0,67.6,"GND"),(115.2,69.6,"GND"),(112.55,67.3,"BOOT_N")):
    via = pcb.PCB_VIA(b)
    via.SetPosition(xy(x,y))
    via.SetViaType(pcb.VIATYPE_THROUGH)
    via.SetWidth(mm(0.6))
    via.SetDrill(mm(0.3))
    via.SetLayerPair(pcb.F_Cu, pcb.B_Cu)
    via.SetNet(net[name])
    b.Add(via)
print("Updated new tracks", flush=True)

pcb.SaveBoard(str(BOARD), b)

# Keep the local library representation aligned with the placed board.
s = FOOTPRINT.read_text(encoding="utf-8")
start = s.index('(pad "1" smd')
end = s.index('(fp_rect (start -1.9', start)
replacement = (
    '(pad "1" smd rect (at -1.475 -0.95) (size 0.55 0.7) (layers "F.Cu" "F.Paste" "F.Mask")) '
    '(pad "1" smd rect (at 1.475 -0.95) (size 0.55 0.7) (layers "F.Cu" "F.Paste" "F.Mask")) '
    '(pad "2" smd rect (at -1.475 0.95) (size 0.55 0.7) (layers "F.Cu" "F.Paste" "F.Mask")) '
    '(pad "2" smd rect (at 1.475 0.95) (size 0.55 0.7) (layers "F.Cu" "F.Paste" "F.Mask")) '
)
s = s[:start] + replacement + s[end:]
s = s.replace('Compact 3.0x2.6mm 2-Pad SMD Tactile Pushbutton (XKB TS-1088R-02526, LCSC C720477)',
              'XKB TS-2630-B four-terminal 3.0x2.6mm tactile switch, JLCPCB C1121888')
FOOTPRINT.write_text(s, encoding="utf-8")
print("Updated SW1 and SW2 to TS-2630-B lands")
