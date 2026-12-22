"""Polish the owned combined-PD candidate without touching baseline routes.

Merge two closely spaced new RESET vias and duplicate DISCH vias; move the
owned DISCH transition away from the J1 shield thermal-spoke area. Run after
finish_pd_combined.py, then execute native DRC and compare with the input base.
"""
import argparse,json,shutil,math
from pathlib import Path
import pcbnew as p
ap=argparse.ArgumentParser();ap.add_argument('input',type=Path);ap.add_argument('output',type=Path);a=ap.parse_args()
b=p.LoadBoard(str(a.input));added=[];removed=[];retained=[]
def v(q):return p.VECTOR2I(p.FromMM(q[0]),p.FromMM(q[1]))
def xy(q):return(q.x/1e6,q.y/1e6)
def track(net,x,y,l):
 t=p.PCB_TRACK(b);t.SetStart(v(x));t.SetEnd(v(y));t.SetWidth(p.FromMM(.15));t.SetLayer(l);t.SetNet(b.FindNet(net));b.Add(t);added.append(t)
relocated=[]
for t in b.GetTracks():
 if t.GetNetname()!='PD_DISCH':continue
 assert not t.IsLocked()
 changed=False
 for getter,setter in [(t.GetStart,t.SetStart),(t.GetEnd,t.SetEnd)]:
  if math.dist(xy(getter()),(56.5,82.6))<.001:setter(v((58.3,82.6)));changed=True
 if changed:relocated.append(t.m_Uuid.AsString())
seen_vias=set()
for t in list(b.GetTracks()):
 key=(t.GetNetname(),t.GetPosition().x,t.GetPosition().y)if isinstance(t,p.PCB_VIA)else None
 remove=(key is not None and key in seen_vias and t.GetNetname()in ['PD_RESET','PD_DISCH'])or (isinstance(t,p.PCB_VIA)and t.GetNetname()=='PD_RESET'and math.dist(xy(t.GetPosition()),(56.8,73.2))<.001)
 if key is not None:seen_vias.add(key)
 if not remove:continue
 assert not t.IsLocked()
 removed.append({'uuid':t.m_Uuid.AsString(),'net':t.GetNetname(),'layer':t.GetLayerName(),'start':xy(t.GetStart()),'end':xy(t.GetEnd()),'via':isinstance(t,p.PCB_VIA)})
 retained.append(t);b.Remove(t)
track('PD_RESET',(56.8,73.2),(57.1,73.1),p.B_Cu)
track('PD_RESET',(56.8,73.2),(57.1,73.1),p.F_Cu)
p.ZONE_FILLER(b).Fill(b.Zones());a.output.parent.mkdir(parents=True,exist_ok=True);p.SaveBoard(str(a.output),b)
for suffix in ['.kicad_pro','.kicad_dru']:
 src=a.input.with_suffix(suffix)
 if src.exists():shutil.copy2(src,a.output.with_suffix(suffix))
a.output.with_suffix('.pd-polish.json').write_text(json.dumps({'input':str(a.input),'removed_owned_items':removed,'relocated_owned_DISCH_endpoint_uuids':relocated,'DISCH_endpoint_old':[56.5,82.6],'DISCH_endpoint_new':[58.3,82.6],'added_item_uuids':[t.m_Uuid.AsString()for t in added]},indent=2))

