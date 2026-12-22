"""Verify and promote the isolated ECO1 candidate, with no CAD regeneration."""
from pathlib import Path
import hashlib, json, re, shutil, subprocess, math
import pcbnew as p
import finish_supply_routes as lib

project=Path(__file__).resolve().parents[1];root=project.parents[2]
gold=project/'kicad/Dragon-V2.kicad_pcb'
candidate=root/'.tools/routing/economy-review/economy-clean.kicad_pcb'
baseline='9d6b8c5c9584449debff5e520f880f5e9da56d203a37e787b127cf704f8d4e73'
digest=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()
assert digest(gold)==baseline,'Promoted source changed; do not replay automatically'
before=p.LoadBoard(str(gold));after=p.LoadBoard(str(candidate))
assert lib.placement_snapshot(before)==lib.placement_snapshot(after)
assert lib.zone_snapshot(before)==lib.zone_snapshot(after),'Zone/keepout definitions changed'
assert before.GetCopperLayerCount()==after.GetCopperLayerCount()==4

def footprints(path):
    tokens=re.findall(r'"(?:\\.|[^"\\])*"|[()]|[^\s()]+',path.read_text(encoding='utf-8'))
    result={}
    for i,token in enumerate(tokens):
        if token!='footprint' or i==0 or tokens[i-1]!='(':continue
        depth,j=1,i+1
        while depth:
            depth+=(tokens[j]=='(')-(tokens[j]==')');j+=1
        block=tokens[i-1:j]
        k=next(k for k in range(len(block)-2) if block[k:k+2]==['property','"Reference"'])
        result[json.loads(block[k+2])]=block
    return result
assert footprints(gold)==footprints(candidate),'Footprint or pad definition changed'
a,b=lib.track_snapshot(before),lib.track_snapshot(after)
removed={k:a[k] for k in a.keys()-b.keys()};added={k:b[k] for k in b.keys()-a.keys()}
changed={k:{'before':a[k],'after':b[k]} for k in a.keys()&b.keys() if a[k]!=b[k]}
signals={'INPUT_IMON_FILTERED','BUCK_EN','NTC_ADC','I2C_SCL','BOOT_N'}
for key,state in removed.items():
    assert state[1] in signals or (state[0]=='PCB_VIA' and state[1]=='GND' and state[-1][0] and state[-1][1]),(key,state)
for key,change in changed.items():
    old,new=change['before'],change['after']
    assert old[0:2]==new[0:2] and old[6]==new[6] and old[8:]==new[8:],(key,change)
    size_only=(old[0]=='PCB_VIA' and old[2:7]==new[2:7]
               and old[7]==p.FromMM(.4) and new[7]==p.FromMM(.45))
    assert size_only or old[1] in {'GND','+3V3','PD_VDD','ESP_EN','AGND','BUCK_SS','LED_5V_RAW','LED_5V','VBUS_RAW'},(key,change)
    assert new[7]>=old[7],'Existing track width reduced'
    if old[0]!='PCB_VIA':assert new[7]==old[7]
for key,state in added.items():
    assert state[1] in signals|{'GND'},(key,state)
    assert state[0]=='PCB_VIA' or state[6]!=p.In1_Cu,'New track on ground-reference layer'
for key,state in a.items():
    if 'USB' in state[1] or state[1] in ['CC1','CC2']:
        assert b.get(key)==state,'USB/CC geometry changed'

vias=[v for v in after.GetTracks() if isinstance(v,p.PCB_VIA)]
assert all(v.GetWidth(p.F_Cu)>=p.FromMM(.45) and v.GetDrillValue()>=p.FromMM(.2) for v in vias)
assert not any(v.GetPrimaryDrillFilledFlag() or v.GetPrimaryDrillCappedFlag() for v in vias)
paste=[(f.GetReference(),q) for f in after.GetFootprints() for q in f.Pads() if q.IsOnLayer(p.F_Paste)]
hits=[]
for v in vias:
    for ref,q in paste:
        if q.GetEffectiveShape(p.F_Paste).Collide(v.GetPosition(),v.GetDrillValue()//2+p.FromMM(.025)):
            hits.append([lib.uid(v),ref])
assert not hits,('Routing drill intersects paste including25um allowance',hits)
for i,v in enumerate(vias):
    for other in vias[i+1:]:
        distance=math.hypot(v.GetPosition().x-other.GetPosition().x,v.GetPosition().y-other.GetPosition().y)
        assert distance>=v.GetDrillValue()/2+other.GetDrillValue()/2+p.FromMM(.2499),'Via drill separation'

back=[t for t in after.GetDrawings() if isinstance(t,p.PCB_TEXT) and t.GetText()=='DRAGON V2 A0-12 / DEVELOPMENT']
assert len(back)==1
back[0].SetText('DRAGON V2 A0-12-ECO1')
p.SaveBoard(str(candidate),after)
settings=json.loads(candidate.with_suffix('.kicad_pro').read_text())
settings['board']['design_settings']['rules']['min_via_diameter']=.45
candidate.with_suffix('.kicad_pro').write_text(json.dumps(settings,indent=2)+'\n')
report_path=candidate.with_suffix('.promotion-drc.json')
subprocess.run([str(root/'.tools/KiCad/10.0/bin/kicad-cli.exe'),'pcb','drc','--severity-all',
                '--exit-code-violations','--format','json','-o',str(report_path),str(candidate)],check=True)
report=json.loads(report_path.read_text());assert not report['violations'] and not report['unconnected_items']
backup=root/'.tools/v2-reference/before-ECO1-2026-11-07'
shutil.copytree(project/'kicad',backup/'kicad',dirs_exist_ok=False)
shutil.copy2(candidate,gold);shutil.copy2(candidate.with_suffix('.kicad_pro'),gold.with_suffix('.kicad_pro'))
marker_path=project/'checks/routed-candidate-promoted.json';marker=json.loads(marker_path.read_text())
marker['prior_pcb_sha256']=baseline;marker['sha256']=digest(gold);marker['tracks_and_vias']=len(b)
marker['post_promotion_changes'].append({'date':'2026-11-07','revision':'A0-12-ECO1',
    'change':'Economy >=0.45mm via lands, external U4 ground vias, local signal/paste repair and revision silk',
    'candidate_sha256':digest(candidate),'backup':str(backup.relative_to(root)),'drc_violations':0,'unconnected':0})
marker_path.write_text(json.dumps(marker,indent=2)+'\n')
lengths={net:{'before_mm':sum(lib.mm(t.GetLength()) for t in before.GetTracks() if not isinstance(t,p.PCB_VIA) and t.GetNetname()==net),
              'after_mm':sum(lib.mm(t.GetLength()) for t in after.GetTracks() if not isinstance(t,p.PCB_VIA) and t.GetNetname()==net)} for net in signals}
audit={'revision':'A0-12-ECO1','prior_sha256':baseline,'pcb_sha256':digest(gold),
       'changed_routes':changed,'removed_routes':removed,'added_routes':added,
       'signal_lengths':lengths,'unchanged_route_count':len(a)-len(changed)-len(removed),
       'footprints_pads_placements_identical':True,'zone_keepout_definitions_identical':True,
       'USB_CC_routes_identical':True,'no_filled_or_capped_routing_vias':True,
       'routing_drills_clear_F_Paste_plus25um':True,'minimum_via_land_mm':.45,
       'minimum_via_drill_mm':.2,'ordinary_via_count':len(vias),
       'native_DRC':0,'native_unconnected':0,'physical_tests_performed':False,
       'factory_process_accepted':False,'live_cart_price_verified':False}
(project/'checks/ECO1-promotion.json').write_text(json.dumps(audit,indent=2)+'\n')
print(json.dumps({k:v for k,v in audit.items() if k not in ['changed_routes','removed_routes','added_routes']},indent=2))
