"""Replay only RESET/VDD PD repairs against the combined signal geometry.

The standalone PD helper also creates the SDA escape and relocates its GND
via; those reviewed changes are already merged. Reuse its native-shape search
definitions before that operation, preserving all existing combined objects.
"""
from pathlib import Path
import argparse,sys,shutil,json
import pcbnew as p
ap=argparse.ArgumentParser();ap.add_argument('input',type=Path);ap.add_argument('output',type=Path);options=ap.parse_args()
engine=Path(__file__).with_name('finish_pd_routes.py')
prefix=engine.read_text().split('# Explicitly authorized relocation of one unlocked autorouter GND via.')[0]
assert 'def route(' in prefix and 'ground_via=' not in prefix
sys.argv=[str(engine),str(options.input),str(options.output)]
exec(compile(prefix,str(engine),'exec'))
route('PD_VDD',pad('U1',24,'PD_VDD'),p.F_Cu,(62.2066,68.1835),p.B_Cu)
route('PD_RESET',pad('U1',6,'PD_RESET'),p.F_Cu,pad('R9',1,'PD_RESET'),p.F_Cu)
route('PD_RESET',pad('U1',6,'PD_RESET'),p.F_Cu,pad('U3',31,'PD_RESET'),p.F_Cu)
after={x.m_Uuid.AsString():(x.GetStart().x,x.GetStart().y,x.GetEnd().x,x.GetEnd().y,x.GetLayer(),x.GetNetname(),x.GetWidth(p.F_Cu) if isinstance(x,p.PCB_VIA) else x.GetWidth()) for x in b.GetTracks()}
assert all(after.get(k)==q for k,q in before.items()),'Existing combined route changed'
assert fixed_geometry()==fixed_before
for t in added:
    if not isinstance(t,p.PCB_VIA):continue
    hole=p.SHAPE_CIRCLE(t.GetPosition(),t.GetDrillValue()//2)
    assert not any(q.IsOnLayer(p.F_Paste) and p.SHAPE.Collide(hole,q.GetEffectiveShape(p.F_Cu),p.FromMM(.05)) for f in b.GetFootprints() for q in f.Pads()),'New ordinary via overlaps solder land'
p.ZONE_FILLER(b).Fill(b.Zones());p.SaveBoard(str(options.output),b)
for suffix in ['.kicad_pro','.kicad_dru']:
    src=options.input.with_suffix(suffix)
    if src.exists():shutil.copy2(src,options.output.with_suffix(suffix))
options.output.with_suffix('.pd-integration.json').write_text(json.dumps({'input':str(options.input),'added_item_uuids':[t.m_Uuid.AsString() for t in added],'existing_geometry_preserved':True},indent=2))
