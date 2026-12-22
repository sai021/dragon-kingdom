"""Prepare an isolated economy candidate; never overwrite the promoted board.

Enlarge 0.40 mm via lands to 0.45 mm. Move only explicitly identified local
fanout vias and their attached endpoints, checking native shapes. U4 external
fanout starts from the separately reviewed trial. Full DRC remains mandatory.
"""
from pathlib import Path
import json, math, shutil, argparse
import pcbnew as p
import finish_supply_routes as lib

project=Path(__file__).resolve().parents[1];root=project.parents[2]
directory=root/'.tools/routing/economy-review'
ap=argparse.ArgumentParser();ap.add_argument('--paste-repair',action='store_true');args=ap.parse_args()
source=directory/('economy-signals.kicad_pcb' if args.paste_repair else 'economy-u4-external-probe.kicad_pcb')
output=directory/('economy-paste.kicad_pcb' if args.paste_repair else 'economy-prepared.kicad_pcb')
lib.copy_support(project/'kicad/Dragon-V2.kicad_pcb',output)
b=p.LoadBoard(str(source))
for v in b.GetTracks():
    if isinstance(v,p.PCB_VIA) and v.GetWidth(p.F_Cu)<p.FromMM(.45):v.SetWidth(p.FromMM(.45))

ids=['8b214a2e-66f7-46bc-ab24-60014e815271','52b77b53-9c74-4331-bcf4-492a54dea688',
     '6e143397-eb9a-4100-b054-66cab1fb50f4','a850b943-e53a-4009-96ff-75c66683f6bd',
     'c394e546-0ea5-437d-94e0-182374be7b55','cfe022f0-0a94-4c15-bd7c-37efb86e1f24',
     'de7527f5-09ed-4586-b8ec-1c120ae61e9c','e999cab1-5e0f-4117-8edd-d78ff77bb249',
     '80926cd5-b972-461d-82d2-f350b1400f04','4bfcc20c-b6d8-417c-805e-9b9019f1a8d0']
if args.paste_repair:
    ids=['7fc8ab76-8cd9-4972-887a-d6dfd9c4b419','a1d30105-69c8-4c55-be84-f3ac0f3c6406']
pads=[q for f in b.GetFootprints() for q in f.Pads()]
history=[]
def distance(a,c):return math.hypot(a.x-c.x,a.y-c.y)
for key in ids:
    via=next(v for v in b.GetTracks() if lib.uid(v)==key);start=via.GetPosition()
    tails=[t for t in b.GetTracks() if not isinstance(t,p.PCB_VIA)
           and (t.GetStart()==start or t.GetEnd()==start)]
    snapshots=[(t,t.GetStart(),t.GetEnd()) for t in tails]
    foreign=[]
    for q in pads+list(b.GetTracks()):
        if q.GetNetname()==via.GetNetname():continue
        for layer in lib.ALL_CU:
            if q.IsOnLayer(layer):
                s=q.GetEffectiveShape(layer);box=s.BBox();box.Inflate(p.FromMM(2 if args.paste_repair else 1))
                if box.Contains(start):foreign.append((q,layer,s))
    def legal(candidate):
        radius=via.GetWidth(p.F_Cu)//2
        if any(shape.Collide(candidate,radius+p.FromMM(.201)) for _,_,shape in foreign):return False
        for q in pads:
            for layer in [p.F_Paste,p.B_Paste]:
                if q.IsOnLayer(layer) and q.GetEffectiveShape(layer).Collide(candidate,via.GetDrillValue()//2+p.FromMM(.10)):return False
            if q.GetNetname()==via.GetNetname() and q.IsOnLayer(p.F_Cu):
                if q.GetEffectiveShape(p.F_Cu).Collide(candidate,via.GetDrillValue()//2+p.FromMM(.10)):return False
        for other in b.GetTracks():
            if isinstance(other,p.PCB_VIA) and lib.uid(other)!=key:
                if distance(candidate,other.GetPosition()) < via.GetDrillValue()/2+other.GetDrillValue()/2+p.FromMM(.251):return False
        for t,_,_ in snapshots:
            shape=t.GetEffectiveShape(t.GetLayer())
            for _,layer,obstacle in foreign:
                if layer==t.GetLayer() and shape.Collide(obstacle,p.FromMM(.1999)):return False
        return True
    limit=100 if args.paste_repair else 35
    offsets=[(x,y) for x in range(-limit,limit+1) for y in range(-limit,limit+1)]
    offsets.sort(key=lambda xy:xy[0]**2+xy[1]**2)
    for x,y in offsets:
        new=p.VECTOR2I(start.x+p.FromMM(x*.01),start.y+p.FromMM(y*.01))
        via.SetPosition(new)
        for t,a,z in snapshots:
            t.SetStart(new if a==start else a);t.SetEnd(new if z==start else z)
        if legal(new):break
    else:raise RuntimeError('No legal local position for '+key)
    history.append({'uuid':key,'net':via.GetNetname(),'old_mm':[lib.mm(start.x),lib.mm(start.y)],'new_mm':[lib.mm(new.x),lib.mm(new.y)]})
    print(history[-1],flush=True)

if args.paste_repair:
    # Keep both 0.60/0.30 mm input-current vias and their separation. Move
    # their row north of the fuse paste land; repair intersected signal nets.
    for t in b.GetTracks():
        if t.GetNetname()!='VBUS_RAW':continue
        if isinstance(t,p.PCB_VIA):
            if lib.uid(t) in ['08dbd6de-28f0-40c2-9eed-59891d523891','7ad15ac2-5adc-434e-8f3c-2f1d489638df']:
                v=t.GetPosition();t.SetPosition(p.VECTOR2I(v.x,p.FromMM(75.6)))
        else:
            for get,setter in [('GetStart','SetStart'),('GetEnd','SetEnd')]:
                v=getattr(t,get)()
                if v.y==p.FromMM(76) and v.x in [p.FromMM(57.145),p.FromMM(57.845)]:
                    getattr(t,setter)(p.VECTOR2I(v.x,p.FromMM(75.6)))

# Remove only the low-current segments intersected by the two external PGND
# drills. Their nets are reconnected by the whitelist router after fresh DRC.
report=json.loads((directory/'economy-u4-external-probe-drc.json').read_text())
remove_ids={item['uuid'] for issue in report['violations'] for item in issue['items']
            if item['description'].startswith('Track')}
removed=[]
for t in list(b.GetTracks()):
    if not args.paste_repair and lib.uid(t) in remove_ids:
        assert t.GetNetname() in ['INPUT_IMON_FILTERED','BUCK_EN','NTC_ADC']
        removed.append(t);b.Remove(t)
p.SaveBoard(str(output),b)
b=p.LoadBoard(str(output));p.ZONE_FILLER(b).Fill(b.Zones());p.SaveBoard(str(output),b)
(directory/('economy-paste-changes.json' if args.paste_repair else 'economy-prepared-changes.json')).write_text(json.dumps({'moved_vias':history,'removed_signal_segments':[] if args.paste_repair else sorted(remove_ids)},indent=2))
print('Saved isolated candidate',output)
