"""Replay PD routing on combined geometry, with documented local signal rework.

CLI INPUT OUTPUT. Existing locked geometry and SDA stay unchanged. The original
job02 snapshot distinguishes new, unlocked IMON repairs from original routes.
"""
from pathlib import Path
import argparse,sys,json,shutil
import pcbnew as p
ap=argparse.ArgumentParser();ap.add_argument('input',type=Path);ap.add_argument('output',type=Path);options=ap.parse_args()
engine=Path(__file__).with_name('finish_pd_routes.py')
prefix=engine.read_text().split('# Explicitly authorized relocation of one unlocked autorouter GND via.')[0]
prefix=prefix.replace('if q.IsOnLayer(l):add(q.GetEffectiveShape(l),l)',"if q.IsOnLayer(l):add(p.SHAPE_CIRCLE(q.GetPosition(),max(q.GetDrillSize().x,q.GetDrillSize().y)//2+p.FromMM(.3)) if q.GetAttribute()==p.PAD_ATTRIB_NPTH else q.GetEffectiveShape(l),l)")
prefix=prefix.replace('via_permitted=set()','via_permitted=set();rule_shapes=set()')
prefix=prefix.replace('shape=z.Outline();add(shape,l)','shape=z.Outline();add(shape,l)\n            if z.GetIsRuleArea():rule_shapes.add(id(shape))')
prefix=prefix.replace('return bins,allpads,via_permitted','return bins,allpads,via_permitted,rule_shapes')
prefix=prefix.replace('bins,pads,via_permitted=obstacles(net)','bins,pads,via_permitted,rule_shapes=obstacles(net)')
prefix=prefix.replace('p.SHAPE.Collide(shape,s,clear)','p.SHAPE.Collide(shape,s,0 if id(s)in rule_shapes else clear)')
sys.argv=[str(engine),str(options.input),str(options.output)]
exec(compile(prefix,str(engine),'exec'))
snapshot=Path(__file__).resolve().parents[4]/'.tools/routing/dragon-a0-12-job02/stitched.kicad_pcb'
original=p.LoadBoard(str(snapshot));original_ids={t.m_Uuid.AsString()for t in original.GetTracks()}
removed=[];retained=[];removed_ids=set()
imon_escape={'ffb79bb9-eec1-4ac7-92d0-2e8c42897219','9ad5ab2f-d4b3-4dee-bd8e-e1d82f74da14','a8300401-43b8-471e-9873-1f4b81625cab','a87a8aa3-018f-4b2b-b84e-78bf011e074c'}
for t in list(b.GetTracks()):
    uid=t.m_Uuid.AsString()
    boot_rework=uid=='9c24dd7d-a036-4487-ad57-7446a73efcf1'
    if not boot_rework and t.GetNetname() not in ['PD_DISCH','INPUT_IMON_FILTERED']:continue
    if uid in original_ids or uid in imon_escape:continue
    assert not t.IsLocked()
    removed_ids.add(t.m_Uuid.AsString())
    removed.append({'uuid':t.m_Uuid.AsString(),'net':t.GetNetname(),'layer':t.GetLayerName(),'start':xy(t.GetStart()),'end':xy(t.GetEnd()),'via':isinstance(t,p.PCB_VIA)})
    retained.append(t);b.Remove(t)
boot=[(58.5,74.1),(58.5,73.65),(60.6,73.65),(61,74.05),(61,74.1)]
for a,z in zip(boot,boot[1:]):track('BOOT_N',a,z,p.B_Cu)
route('PD_RESET',pad('U1',6,'PD_RESET'),p.F_Cu,pad('R9',1,'PD_RESET'),p.F_Cu)
route('PD_RESET',pad('U1',6,'PD_RESET'),p.F_Cu,pad('U3',31,'PD_RESET'),p.F_Cu)
route('PD_VDD',pad('U1',24,'PD_VDD'),p.F_Cu,(62.2066,68.1835),p.B_Cu)
escape=[pad('U1',9,'PD_DISCH'),(58.95,74.05),(59.4,74.5),(59.8,74.5)]
for a,z in zip(escape,escape[1:]):track('PD_DISCH',a,z,p.F_Cu)
via('PD_DISCH',escape[-1])
route('PD_DISCH',escape[-1],p.In2_Cu,pad('R4',2,'PD_DISCH'),p.F_Cu)
route('INPUT_IMON_FILTERED',(53.8,65.025),p.In2_Cu,pad('R66',2,'INPUT_IMON_FILTERED'),p.F_Cu)
after={x.m_Uuid.AsString():(x.GetStart().x,x.GetStart().y,x.GetEnd().x,x.GetEnd().y,x.GetLayer(),x.GetNetname(),x.GetWidth(p.F_Cu)if isinstance(x,p.PCB_VIA)else x.GetWidth())for x in b.GetTracks()}
assert all(after.get(k)==q for k,q in before.items()if k not in removed_ids)
assert fixed_geometry()==fixed_before
paste=[]
for t in added:
    if not isinstance(t,p.PCB_VIA):continue
    hole=p.SHAPE_CIRCLE(t.GetPosition(),t.GetDrillValue()//2)
    assert not any(q.IsOnLayer(p.F_Paste)and p.SHAPE.Collide(hole,q.GetEffectiveShape(p.F_Cu),p.FromMM(.05))for f in b.GetFootprints()for q in f.Pads())
    paste.append({'net':t.GetNetname(),'xy':xy(t.GetPosition()),'drill_mm':p.ToMM(t.GetDrillValue()),'outside_paste_mm':.05})
options.output.parent.mkdir(parents=True,exist_ok=True)
p.ZONE_FILLER(b).Fill(b.Zones());p.SaveBoard(str(options.output),b)
for suffix in ['.kicad_pro','.kicad_dru']:
    src=options.input.with_suffix(suffix)
    if src.exists():shutil.copy2(src,options.output.with_suffix(suffix))
options.output.with_suffix('.pd-combined.json').write_text(json.dumps({'input':str(options.input),'removed_unlocked_new_items':removed,'added_item_uuids':[t.m_Uuid.AsString()for t in added],'ordinary_via_paste_checks':paste,'all_other_original_geometry_preserved':True,'locked_placement_and_zones_preserved':True},indent=2))

