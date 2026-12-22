"""Three-way routing-only merge of an independently reviewed candidate.

BASE VARIANT CURRENT OUTPUT. Changes to locked base routing, placements,
pad nets or zone definitions are rejected. Unlocked edits merge only when
CURRENT still matches BASE (or already matches VARIANT). Native DRC follows.
"""
from pathlib import Path
import argparse,json,shutil
import pcbnew as p
ap=argparse.ArgumentParser()
for name in ['base','variant','current','output']:ap.add_argument(name,type=Path)
a=ap.parse_args();base=p.LoadBoard(str(a.base));var=p.LoadBoard(str(a.variant));cur=p.LoadBoard(str(a.current))
def uid(x):return x.m_Uuid.AsString()
def tracks(b):return {uid(t):t for t in b.GetTracks()}
def sig(t):
    v=isinstance(t,p.PCB_VIA)
    return (t.GetClass(),t.GetNetname(),t.GetStart().x,t.GetStart().y,t.GetEnd().x,t.GetEnd().y,
        t.GetLayer(),t.GetWidth(p.F_Cu) if v else t.GetWidth(),t.IsLocked(),
        t.GetDrillValue() if v else None,t.GetPrimaryDrillFilledFlag() if v else None,t.GetPrimaryDrillCappedFlag() if v else None)
def parts(b):
    return {f.GetReference():(f.GetPosition().x,f.GetPosition().y,f.GetOrientationDegrees(),f.GetLayer(),
        tuple(sorted((q.GetNumber(),q.GetNetname(),q.GetPosition().x,q.GetPosition().y) for q in f.Pads()))) for f in b.GetFootprints()}
def zones(b):
    return {uid(z):(z.GetNetname(),z.GetLayerSet().FmtBin(),z.GetIsRuleArea(),z.GetAssignedPriority(),
        z.GetDoNotAllowTracks(),z.GetDoNotAllowVias(),z.GetDoNotAllowZoneFills(),
        tuple(tuple((z.Outline().COutline(k).CPoint(i).x,z.Outline().COutline(k).CPoint(i).y)
        for i in range(z.Outline().COutline(k).PointCount())) for k in range(z.Outline().OutlineCount()))) for z in b.Zones()}
assert parts(base)==parts(var)==parts(cur),'Placement/pad-net change is outside routing merge'
assert zones(base)==zones(var)==zones(cur),'Zone definition changed'
bs,vs,cs=tracks(base),tracks(var),tracks(cur);removed=[];changed=[];added=[]
def put(t):
    q=t.Duplicate();q.SetUuid(p.KIID(uid(t)));q.SetNet(cur.FindNet(t.GetNetname()));cur.Add(q)
for key,t in bs.items():
    other=vs.get(key)
    if other is not None and sig(t)==sig(other):continue
    assert not t.IsLocked(),('Locked base route changed',key)
    if key not in cs:
        assert other is None,('Conflicting removal',key)
        continue
    if other is not None and sig(cs[key])==sig(other):continue
    assert sig(cs[key])==sig(t),('Conflicting independent edits',key)
    cur.Remove(cs[key])
    if other is None:removed.append(key)
    else:put(other);changed.append(key)
for key,t in vs.items():
    if key in bs:continue
    if key in cs:
        assert sig(cs[key])==sig(t),('Duplicate UUID with different geometry',key)
        continue
    put(t);added.append(key)
after=tracks(cur)
assert all(key in after and sig(t)==sig(after[key]) for key,t in bs.items() if t.IsLocked()),'Locked routing not preserved'
p.ZONE_FILLER(cur).Fill(cur.Zones());p.SaveBoard(str(a.output),cur)
for suffix in ['.kicad_pro','.kicad_dru']:
    src=a.current.with_suffix(suffix)
    if src.exists():shutil.copy2(src,a.output.with_suffix(suffix))
report={'base':str(a.base),'variant':str(a.variant),'current':str(a.current),
        'added':added,'changed_unlocked':changed,'removed_unlocked':removed,
        'locked_base_geometry_preserved':True,'placements_pad_nets_zones_preserved':True,'requires_native_DRC':True}
a.output.with_suffix('.merge.json').write_text(json.dumps(report,indent=2))
print(json.dumps({k:len(v) for k,v in [('added',added),('changed_unlocked',changed),('removed_unlocked',removed)]}))
