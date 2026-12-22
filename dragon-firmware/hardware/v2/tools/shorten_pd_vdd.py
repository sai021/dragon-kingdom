"""Shorten U1's VDD bypass route using a 0.40/0.20mm ordinary via.

Replace only the prior owned VDD additions and one explicitly authorized
unlocked SDA B.Cu segment. Preserve its endpoints and all locked geometry.
"""
from pathlib import Path
import argparse,sys,json,shutil
import pcbnew as p
ap=argparse.ArgumentParser();ap.add_argument('input',type=Path);ap.add_argument('output',type=Path);options=ap.parse_args()
engine=Path(__file__).with_name('finish_pd_routes.py')
prefix=engine.read_text().split('# Explicitly authorized relocation of one unlocked autorouter GND via.')[0]
prefix=prefix.replace('def via(net,q):','def via(net,q,diameter=.45):').replace('t.SetWidth(p.FromMM(.45))','t.SetWidth(p.FromMM(diameter))')
sys.argv=[str(engine),str(options.input),str(options.output)];exec(compile(prefix,str(engine),'exec'))
snapshot=Path(__file__).resolve().parents[4]/'.tools/routing/dragon-a0-12-job02/stitched.kicad_pcb'
original=p.LoadBoard(str(snapshot));original_ids={t.m_Uuid.AsString()for t in original.GetTracks()}
removed=[];retained=[];removed_ids=set()
sda_id='83765223-d4dc-4338-a6b5-2718e5485475'
for t in list(b.GetTracks()):
 uid=t.m_Uuid.AsString()
 if not(uid==sda_id or(t.GetNetname()=='PD_VDD'and uid not in original_ids)):continue
 assert not t.IsLocked()
 assert t.GetNetname()in ['PD_VDD','I2C_SDA']
 removed_ids.add(uid);removed.append({'uuid':uid,'net':t.GetNetname(),'layer':t.GetLayerName(),'start':xy(t.GetStart()),'end':xy(t.GetEnd()),'via':isinstance(t,p.PCB_VIA)})
 retained.append(t);b.Remove(t)
assert sda_id in removed_ids
# Reload after bulk removal, before zone filling, to avoid stale native handles.
options.output.parent.mkdir(parents=True,exist_ok=True)
staging=options.output.with_suffix('.stripped.kicad_pcb');p.SaveBoard(str(staging),b)
b=p.LoadBoard(str(staging));fps={f.GetReference():f for f in b.GetFootprints()}
sda=[(57.6614,64.5591),(57.6614,67.8),(58.55,68.6886),(58.55,69.5),(57.6614,70.3886),(57.6614,74.5154)]
for x,y in zip(sda,sda[1:]):track('I2C_SDA',x,y,p.B_Cu)
track('PD_VDD',pad('U1',24,'PD_VDD'),(57.95,68.95),p.F_Cu);via('PD_VDD',(57.95,68.95),.4)
route('PD_VDD',(57.95,68.95),p.In2_Cu,(62.2066,68.1835),p.In2_Cu)
after={x.m_Uuid.AsString():(x.GetStart().x,x.GetStart().y,x.GetEnd().x,x.GetEnd().y,x.GetLayer(),x.GetNetname(),x.GetWidth(p.F_Cu)if isinstance(x,p.PCB_VIA)else x.GetWidth())for x in b.GetTracks()}
assert all(after.get(k)==q for k,q in before.items()if k not in removed_ids)
assert fixed_geometry()==fixed_before
paste=[]
for t in added:
 if not isinstance(t,p.PCB_VIA):continue
 hole=p.SHAPE_CIRCLE(t.GetPosition(),t.GetDrillValue()//2)
 assert not any(q.IsOnLayer(p.F_Paste)and p.SHAPE.Collide(hole,q.GetEffectiveShape(p.F_Cu),p.FromMM(.05))for f in b.GetFootprints()for q in f.Pads())
 paste.append({'net':t.GetNetname(),'xy':xy(t.GetPosition()),'drill_mm':t.GetDrillValue()/1e6,'diameter_mm':t.GetWidth(p.F_Cu)/1e6,'outside_land_mm':.05})
p.ZONE_FILLER(b).Fill(b.Zones());p.SaveBoard(str(options.output),b)
for suffix in ['.kicad_pro','.kicad_dru']:
 src=options.input.with_suffix(suffix)
 if src.exists():shutil.copy2(src,options.output.with_suffix(suffix))
options.output.with_suffix('.vdd-short.json').write_text(json.dumps({'input':str(options.input),'removed_original_items':removed,'added_item_uuids':[t.m_Uuid.AsString()for t in added],'all_other_original_geometry_preserved':True,'locked_placement_zones_preserved':True,'new_ordinary_via_checks':paste},indent=2))
