"""Repair the three final ground islands on an isolated candidate.

The four explicitly authorized locked exceptions are the C60 VIN bypass
branch's three In2 segments and the TMUX 3V3 via diameter (0.45 -> 0.40 mm).
Only enumerated unlocked ESP_EN/MIC_LR local geometry otherwise changes.
"""
from pathlib import Path
import argparse,json,shutil,math
import pcbnew as p
ap=argparse.ArgumentParser();ap.add_argument('input',type=Path);ap.add_argument('output',type=Path);a=ap.parse_args()
b=p.LoadBoard(str(a.input));added=[]
def v(q):return p.VECTOR2I(p.FromMM(q[0]),p.FromMM(q[1]))
def xy(q):return(q.x/1e6,q.y/1e6)
def geom(t):return {'net':t.GetNetname(),'start':xy(t.GetStart()),'end':xy(t.GetEnd()),'layer':t.GetLayerName(),'width_mm':t.GetWidth(p.F_Cu)/1e6 if isinstance(t,p.PCB_VIA)else t.GetWidth()/1e6,'drill_mm':t.GetDrillValue()/1e6 if isinstance(t,p.PCB_VIA)else None,'locked':t.IsLocked()}
before={t.m_Uuid.AsString():geom(t)for t in b.GetTracks()}
placements={f.GetReference():(xy(f.GetPosition()),f.GetOrientationDegrees(),f.GetLayer())for f in b.GetFootprints()}
def zone_geometry():
 out=[]
 for z in b.Zones():
  shape=[]
  for i in range(z.Outline().OutlineCount()):
   c=z.Outline().COutline(i);shape.append([xy(c.CPoint(j))for j in range(c.PointCount())])
  out.append((z.m_Uuid.AsString(),z.GetNetname(),z.GetLayerSet().FmtBin(),shape,z.GetIsRuleArea(),z.GetDoNotAllowTracks(),z.GetDoNotAllowVias(),z.GetDoNotAllowZoneFills(),z.GetLocalClearance(),z.GetPadConnection()))
 return out
zones_before=zone_geometry()
def tr(net,pts,l,width=.15):
 for x,y in zip(pts,pts[1:]):
  t=p.PCB_TRACK(b);t.SetStart(v(x));t.SetEnd(v(y));t.SetLayer(l);t.SetWidth(p.FromMM(width));t.SetNet(b.FindNet(net));b.Add(t);added.append(t)
def via(q):
 t=p.PCB_VIA(b);t.SetPosition(v(q));t.SetWidth(p.FromMM(.4));t.SetDrill(p.FromMM(.2));t.SetViaType(p.VIATYPE_THROUGH);t.SetLayerPair(p.F_Cu,p.B_Cu);t.SetNet(b.FindNet('GND'));b.Add(t);added.append(t)
def find(uid,net,locked):
 t=next(t for t in b.GetTracks()if t.m_Uuid.AsString()==uid);assert t.GetNetname()==net and t.IsLocked()==locked;return t
exceptions={
 'bf44e0c7-e15e-4b3e-99f0-4a38e0a13a31':((69,84),(67.5,82.5)),
 'd6d2461d-bcff-47da-b8df-02dc4b7e6012':((67.5,82.5),(67.5,78.3)),
 '9bbeae66-d718-4dc2-87cc-f2420a9fa4f4':((67.5,78.3),(66.2,78.3)),
}
for uid,(x,y)in exceptions.items():
 t=find(uid,'VIN_PD',True);assert t.GetLayer()==p.In2_Cu;t.SetStart(v(x));t.SetEnd(v(y))
via3=find('8b214a2e-66f7-46bc-ab24-60014e815271','+3V3',True)
assert isinstance(via3,p.PCB_VIA)and xy(via3.GetPosition())==(53.2,62.9)and abs(via3.GetWidth(p.F_Cu)/1e6-.45)<1e-6
via3.SetWidth(p.FromMM(.4));exceptions[via3.m_Uuid.AsString()]='diameter_only'
esp_f=find('65c9baf6-a033-4e07-8f17-e431324136cf','ESP_EN',False);esp_f.SetStart(v((54.135,62.28)))
esp_v=find('4bfcc20c-b6d8-417c-805e-9b9019f1a8d0','ESP_EN',False);assert isinstance(esp_v,p.PCB_VIA);esp_v.SetPosition(v((54.135,62.28)));esp_v.SetWidth(p.FromMM(.4))
esp_i=find('ab8e08de-a17d-4118-89b6-056239daf8ff','ESP_EN',False);esp_i.SetEnd(v((53.9,62.28)))
tr('ESP_EN',[(53.9,62.28),(53.92,62.28)],p.In2_Cu)
for uid in ['6d42381e-983e-4fda-85be-49a814d6a81e','8389bb82-2ade-436a-80b8-22bcf5023e9a']:
 t=find(uid,'MIC_LR',False)
 if math.dist(xy(t.GetStart()),(84.8,50.6))<.001:t.SetStart(v((84.7,50.5)))
 if math.dist(xy(t.GetEnd()),(84.8,50.6))<.001:t.SetEnd(v((84.7,50.5)))
tr('GND',[(66.1,80.225),(66.7,80.25)],p.F_Cu,.2);via((66.7,80.25))
tr('GND',[(53.6,63.5),(53.6,63.16),(53.6433,63.09),(53.75,62.9),(53.85,62.78),(54.5,62.78)],p.F_Cu);via((54.5,62.78))
tr('GND',[(85.575,51.5),(84.95,51)],p.F_Cu);via((84.95,51))
after={t.m_Uuid.AsString():geom(t)for t in b.GetTracks()}
changed={uid:{'before':q,'after':after[uid]}for uid,q in before.items()if after[uid]!=q}
assert all(not q['before']['locked']or uid in exceptions for uid,q in changed.items())
assert len(changed)==9
assert {f.GetReference():(xy(f.GetPosition()),f.GetOrientationDegrees(),f.GetLayer())for f in b.GetFootprints()}==placements
assert zone_geometry()==zones_before
paste=[]
for t in added+[esp_v]:
 if not isinstance(t,p.PCB_VIA):continue
 hole=p.SHAPE_CIRCLE(t.GetPosition(),t.GetDrillValue()//2)
 hits=[(f.GetReference(),q.GetNumber())for f in b.GetFootprints()for q in f.Pads()if q.IsOnLayer(p.F_Paste)and p.SHAPE.Collide(hole,q.GetEffectiveShape(p.F_Cu),p.FromMM(.05))]
 assert not hits,(xy(t.GetPosition()),hits)
 paste.append({'net':t.GetNetname(),'xy':xy(t.GetPosition()),'outside_land_margin_mm':.05})
p.ZONE_FILLER(b).Fill(b.Zones());a.output.parent.mkdir(parents=True,exist_ok=True);p.SaveBoard(str(a.output),b)
for suffix in ['.kicad_pro','.kicad_dru']:
 src=a.input.with_suffix(suffix)
 if src.exists():shutil.copy2(src,a.output.with_suffix(suffix))
a.output.with_suffix('.ground-final.json').write_text(json.dumps({'input':str(a.input),'changed_existing_geometry':changed,'authorized_locked_exceptions':list(exceptions),'added_item_uuids':[t.m_Uuid.AsString()for t in added],'ordinary_via_paste_checks':paste,'all_other_existing_geometry_preserved':True,'component_placement_and_zone_rules_outlines_preserved':True},indent=2))

