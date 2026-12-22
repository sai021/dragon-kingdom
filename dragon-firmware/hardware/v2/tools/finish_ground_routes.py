"""Candidate ground repair; preserves all locked routing and component placement.

Move only the two identified unlocked FRONT_OV inner-layer segments to make
room for an ordinary external R62 ground via. No new via-in-pad is introduced.
"""
from pathlib import Path
import argparse,shutil
import pcbnew as p
ap=argparse.ArgumentParser();ap.add_argument('input',type=Path);ap.add_argument('output',type=Path);a=ap.parse_args()
b=p.LoadBoard(str(a.input));fs={f.GetReference():f for f in b.GetFootprints()}
def pt(x,y):return p.VECTOR2I(p.FromMM(x),p.FromMM(y))
def tr(net,points,w,layer):
    for start,end in zip(points,points[1:]):
        t=p.PCB_TRACK(b);t.SetStart(pt(*start));t.SetEnd(pt(*end));t.SetLayer(layer);t.SetWidth(p.FromMM(w));t.SetNet(b.FindNet(net));t.SetLocked(True);b.Add(t)
def via(x,y):
    v=p.PCB_VIA(b);v.SetPosition(pt(x,y));v.SetWidth(p.FromMM(.4));v.SetDrill(p.FromMM(.2));v.SetViaType(p.VIATYPE_THROUGH)
    v.SetLayerPair(p.F_Cu,p.B_Cu);v.SetNet(b.FindNet('GND'));v.SetLocked(True);b.Add(v)
ids={'b237f43d-4a77-40bf-a49b-520282957b41','fe696d57-145d-432b-b017-67a986751d55'}
found=[t for t in b.GetTracks() if t.m_Uuid.AsString() in ids]
assert len(found)==2 and all(not t.IsLocked() and t.GetNetname()=='FRONT_OV' and t.GetLayer()==p.In2_Cu for t in found)
for t in found:b.Remove(t)
tr('FRONT_OV',[(63.9689,78.2847),(65.3,76.9536),(65.3,75.8),(68.5,75.8),(68.865,76.165),(70.5043,76.165)],.15,p.In2_Cu)
pad=next(q for q in fs['R62'].Pads() if q.GetNumber()=='2');assert pad.GetNetname()=='GND'
q=pad.GetPosition();tr('GND',[(p.ToMM(q.x),p.ToMM(q.y)),(66.125,76.425)],.2,p.F_Cu);via(66.125,76.425)
via(96.365,74.040744)
p.ZONE_FILLER(b).Fill(b.Zones());p.SaveBoard(str(a.output),b)
for suffix in ['.kicad_pro','.kicad_dru']:
    src=a.input.with_suffix(suffix)
    if src.exists():shutil.copy2(src,a.output.with_suffix(suffix))
print('Saved ground repair candidate',a.output)
