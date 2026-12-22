from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / ".tools/v2-python"))
import pcbnew as pcb

b = pcb.LoadBoard(str(Path(__file__).resolve().parents[1] / "kicad/DragonV1Simplified.kicad_pcb"))
by_net = {}
for f in b.GetFootprints():
    ref = f.GetReference()
    for p in f.Pads():
        n = p.GetNetname()
        if not n:
            continue
        pos = p.GetPosition()
        sz = p.GetSize()
        ang = p.GetOrientationDegrees()
        w, h = (pcb.ToMM(sz.y), pcb.ToMM(sz.x)) if ang in (90, 270) else (pcb.ToMM(sz.x), pcb.ToMM(sz.y))
        th = "TH" if p.GetAttribute() == pcb.PAD_ATTRIB_PTH else "SMD"
        by_net.setdefault(n, []).append((ref, p.GetNumber(), round(pcb.ToMM(pos.x), 3), round(pcb.ToMM(pos.y), 3), round(w, 2), round(h, 2), th))

for n in sorted(by_net):
    print(f"\n=== NET: {n} ({len(by_net[n])} pads) ===")
    for item in by_net[n]:
        print(f"  {item[0]:4s}.{item[1]:3s} ({item[6]:3s}) at ({item[2]:7.3f}, {item[3]:7.3f}) size=({item[4]:.2f}x{item[5]:.2f})")
