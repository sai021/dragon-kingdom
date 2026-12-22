"""Promote the reviewed isolated L2 candidate, preserving unrelated routing.

Run once with KiCad Python after local candidate repair. No board regeneration.
The candidate must pass a fresh native DRC and explicit geometry invariants.
"""
from pathlib import Path
import hashlib, json, shutil, subprocess, re
import pcbnew as p

project = Path(__file__).resolve().parents[1]
root = project.parents[2]
gold = project/'kicad/Dragon-V2.kicad_pcb'
candidate = root/'.tools/routing/l2-cost-review/coilank-stitched.kicad_pcb'
baseline = '6e8d5858c986ef5d7919c2c15a497bb44a7aa46ca6f24efa4299936352621a19'
digest = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
assert digest(gold) == baseline, 'Baseline changed; review instead of replaying promotion'
before, after = p.LoadBoard(str(gold)), p.LoadBoard(str(candidate))
fps = lambda b: {f.GetReference(): f for f in b.GetFootprints()}
old, new = fps(before), fps(after)
def footprint_tokens(path):
    tokens = re.findall(r'"(?:\\.|[^"\\])*"|[()]|[^\s()]+',path.read_text(encoding='utf-8'))
    result = {}
    for i, token in enumerate(tokens):
        if token != 'footprint' or i == 0 or tokens[i-1] != '(':
            continue
        depth, j = 1, i+1
        while depth:
            depth += (tokens[j] == '(') - (tokens[j] == ')')
            j += 1
        block = tokens[i-1:j]
        ref_index = next(k for k in range(len(block)-2)
                         if block[k:k+2] == ['property','"Reference"'])
        result[json.loads(block[ref_index+2])] = block
    return result
old_tokens,new_tokens = footprint_tokens(gold),footprint_tokens(candidate)
assert set(old) == set(new)
for ref, f in old.items():
    g = new[ref]
    assert f.GetPosition() == g.GetPosition() and f.GetOrientationDegrees() == g.GetOrientationDegrees(), ref
    assert f.GetPath().AsString() == g.GetPath().AsString(), ref
    if ref != 'L2':
        assert old_tokens[ref] == new_tokens[ref], ref
    else:
        assert g.GetFPID().GetLibItemName() == 'Local__Coilank_APS0770'
        assert {q.GetNumber(): q.GetNetname() for q in g.Pads()} == {'1':'BUCK_SW','2':'LED_5V_RAW'}

def route_state(t):
    return {'type': t.GetClass(), 'net': t.GetNetname(), 'layer': t.GetLayerName(),
            'start': [t.GetStart().x,t.GetStart().y], 'end': [t.GetEnd().x,t.GetEnd().y],
            'width': t.GetWidth(p.F_Cu) if isinstance(t,p.PCB_VIA) else t.GetWidth(),
            'drill': t.GetDrillValue() if isinstance(t,p.PCB_VIA) else None,
            'filled': t.GetPrimaryDrillFilledFlag() if isinstance(t,p.PCB_VIA) else None,
            'capped': t.GetPrimaryDrillCappedFlag() if isinstance(t,p.PCB_VIA) else None,
            'locked': t.IsLocked()}

routes = lambda b: {t.m_Uuid.AsString(): route_state(t) for t in b.GetTracks()}
a, b = routes(before), routes(after)
assert set(a) <= set(b), 'An original routing object was removed'
changed = {k: {'before': a[k], 'after': b[k]} for k in a if a[k] != b[k]}
added = {k: b[k] for k in b.keys()-a.keys()}
for k, v in changed.items():
    s, t = v['before'], v['after']
    assert s['net'] in ['AGND','GND','LED_5V_RAW','+3V3'], (k,s)
    assert all(s[z] == t[z] for z in ['net','layer','width','drill','locked','type','filled','capped']), k
    assert all(70000000 <= v[0] <= 87000000 and 73000000 <= v[1] <= 84200000
               for v in [s['start'],s['end'],t['start'],t['end']]), (k,s,t)
assert len(added) == 1 and next(iter(added.values()))['net'] == 'GND'
report_path = candidate.with_suffix('.promotion-drc.json')
subprocess.run([str(root/'.tools/KiCad/10.0/bin/kicad-cli.exe'),'pcb','drc',
                '--severity-all','--exit-code-violations','--format','json',
                '-o',str(report_path),str(candidate)],check=True)
report = json.loads(report_path.read_text())
assert not report['violations'] and not report['unconnected_items']
backup = root/'.tools/v2-reference/before-L2R1-2026-11-07'
shutil.copytree(project/'kicad',backup/'kicad',dirs_exist_ok=False)
shutil.copy2(project/'design-data.json',backup/'design-data.json')
shutil.copy2(candidate,gold)
for dest in [project/'source-footprints/Coilank_APS0770.kicad_mod',
             project/'kicad/DragonV2.pretty/Local__Coilank_APS0770.kicad_mod']:
    shutil.copy2(root/'.tools/routing/l2-cost-review/library/Coilank_APS0770.kicad_mod',dest)
marker_path = project/'checks/routed-candidate-promoted.json'
marker = json.loads(marker_path.read_text())
marker['prior_pcb_sha256'] = baseline
marker['sha256'] = digest(gold)
marker['tracks_and_vias'] = len(b)
marker['post_promotion_changes'].append({'date':'2026-11-07','revision':'A0-12-L2R1',
    'change':'Coilank APS0770M3R3F exact lands, local NT1 fanout, raw-power via row moved outside paste, adjacent In2 3V3 clearance, one ground stitch',
    'candidate_sha256':digest(candidate),'backup':str(backup.relative_to(root)),
    'drc_violations':0,'unconnected':0})
marker_path.write_text(json.dumps(marker,indent=2)+'\n')
audit = {'prior_sha256':baseline,'pcb_sha256':digest(gold),'changed_routes':changed,
         'added_routes':added,'unchanged_route_count':len(a)-len(changed),
         'non_L2_footprints_identical':True,'positions_and_schematic_paths_preserved':True,
         'native_drc_violations':0,'native_unconnected':0,'physical_tests_performed':False}
(project/'checks/L2R1-promotion.json').write_text(json.dumps(audit,indent=2)+'\n')
print(json.dumps({k:v for k,v in audit.items() if k not in ['changed_routes','added_routes']},indent=2))
