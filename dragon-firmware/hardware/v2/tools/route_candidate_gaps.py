"""Route explicitly whitelisted candidate gaps without editing existing objects.

KiCad Python + Pillow are required. This imports the tested Raster engine;
it does not modify finish_supply_routes.py. GND belongs to the stitcher, while
USB, BOOT and switch-node/bootstrap nets are rejected as manual-critical.
Each proposal must decrease a selected-net open count and introduce no new
native DRC violation. Unrelated fill-island changes are recorded, not hidden.

Example (from the repository root):
  .tools/KiCad/10.0/bin/python.exe \
      dragon-firmware/hardware/v2/tools/route_candidate_gaps.py IN OUT \
      --nets MIC_SD,EFUSE_EN --grid .05 --signal-width .15
"""
import argparse
import collections
import hashlib
import json
from pathlib import Path
import re
import time

import pcbnew as pcb
import finish_supply_routes as lib


def whitelist(values):
    result=[]
    for value in values:
        for name in value.split(','):
            name=name.strip()
            if name and name not in result:result.append(name)
    if not result:raise ValueError('An explicit non-empty net whitelist is required')
    for name in result:
        if (name in ('GND','AGND','CC1','CC2','VBUS_RAW','LED_5V_RAW',
                     'BUCK_FB','FB_MID','FB_SENSE','BUCK_MODE','BUCK_SS') or
                'USB' in name.upper() or ('BOOT' in name.upper() and name!='BOOT_N') or
                re.search(r'(^|_)(SW|BST)($|_)',name.upper())):
            raise ValueError(f'{name} is reserved for manual routing or the ground stitcher')
    return result


def open_counts(report):
    result=collections.Counter()
    for issue in report.get('unconnected_items',[]):
        names=re.findall(r'\[([^\]]+)\]',issue['items'][0]['description'])
        result[names[0] if names else '<unknown>']+=1
    return result


def profiles(net,args):
    if net in ('+3V3','VIN_PD'):
        result=[(args.power_width,args.grid,.6,.3,0.0),
                (args.power_width,args.grid,.6,.3,0.04)]
        if not args.no_power_fallback and args.power_fallback<args.power_width:
            result.extend([(args.power_fallback,args.grid,.6,.3,0.0),
                           (args.power_fallback,args.grid,.6,.3,0.04),
                           (.25,args.grid,.45,.2,0.0),
                           (.25,args.grid,.45,.2,0.04)])
        return result
    return [(args.signal_width,args.grid,args.via_diameter,args.via_drill,extra)
            for extra in (0.0,0.035,0.065,-0.008)]


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('input',type=Path);ap.add_argument('output',type=Path)
    ap.add_argument('--nets',nargs='+',required=True,help='Explicit names; comma-separated and space-separated forms can be mixed')
    ap.add_argument('--signal-width',type=float,default=.15)
    ap.add_argument('--grid',type=float,default=.05)
    ap.add_argument('--via-diameter',type=float,default=.45)
    ap.add_argument('--via-drill',type=float,default=.2)
    ap.add_argument('--power-width',type=float,default=.5)
    ap.add_argument('--power-fallback',type=float,default=.3)
    ap.add_argument('--no-power-fallback',action='store_true')
    ap.add_argument('--max-rounds',type=int,default=12)
    ap.add_argument('--max-nodes',type=int,default=1800000)
    ap.add_argument('--cli',type=Path,default=lib.ROOT/'.tools/KiCad/10.0/bin/kicad-cli.exe')
    args=ap.parse_args();args.input=args.input.resolve();args.output=args.output.resolve()
    args.nets=whitelist(args.nets)
    if args.signal_width<.15 or args.power_width<.3 or args.power_fallback<.3:
        raise ValueError('Signals must be >=0.15mm; power profiles must be >=0.3mm')
    if not(.025<=args.grid<=.15):raise ValueError('Grid must be0.025..0.15mm')
    if args.via_diameter<.45 or args.via_drill<.2 or args.via_diameter-args.via_drill<.2:
        raise ValueError('Economy signal vias need >=0.45mm diameter, >=0.2mm drill and >=0.1mm annulus')
    if args.input==args.output:raise ValueError('Input and output must differ')
    if args.output==Path(__file__).resolve().parents[1]/'kicad/Dragon-V2.kicad_pcb':
        raise ValueError('Cannot overwrite authoritative PCB')
    # Only this process's imported module state changes. The shared source and
    # another running supply-router process are unaffected.
    lib.NETS=tuple(args.nets)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    lib.copy_support(args.input,args.output)
    board=pcb.LoadBoard(str(args.input))
    copper=lib.track_snapshot(board);placement=lib.placement_snapshot(board);zones=lib.zone_snapshot(board)
    absent=[name for name in args.nets if board.FindNet(name) is None]
    if absent:raise ValueError(f'Unknown nets: {absent}')
    pcb.SaveBoard(str(args.output),board)
    drc_path=args.output.with_suffix('.drc.json')
    baseline=report=lib.run_drc(args.cli,args.output,drc_path)
    history=[];retired=[];failed=set();started=time.time()
    manifest={'input':str(args.input),'input_sha256':hashlib.sha256(args.input.read_bytes()).hexdigest(),
              'output':str(args.output),'whitelist':args.nets,'initial_unconnected':dict(open_counts(baseline)),
              'history':history,'phase':'routing','requires_full_board_integration_check':True}
    manifest_path=args.output.with_suffix('.gaps.json')
    for _ in range(args.max_rounds):
        edges=[x for x in report.get('unconnected_items',[]) if lib.net_of_issue(x) in args.nets]
        edges.sort(key=lambda x:args.nets.index(lib.net_of_issue(x)))
        if not edges:break
        objects={lib.uid(t):t for t in board.GetTracks()}
        objects.update((lib.uid(q),q) for f in board.GetFootprints() for q in f.Pads())
        objects.update((lib.uid(z),z) for z in board.Zones())
        progress=False
        for edge in edges:
            net=lib.net_of_issue(edge);ids=tuple(i['uuid'] for i in edge['items'])
            if len(ids)!=2 or (net,ids) in failed or any(i not in objects for i in ids):continue
            board.BuildConnectivity()
            print('SEARCH',net,ids,flush=True)
            for width,step,diameter,drill,extra in profiles(net,args):
                raster=lib.Raster(board,net,width,step,diameter,clearance_extra=extra)
                for local_try in range(1,6):
                    path,search=raster.search(objects[ids[0]],objects[ids[1]],max_nodes=args.max_nodes)
                    print('PROFILE',net,width,extra,f'try={local_try}',search,flush=True)
                    event={'net':net,'width_mm':width,'grid_mm':step,'via_diameter_mm':diameter,
                           'via_drill_mm':drill,'clearance_extra_mm':extra,'local_try':local_try,
                           'power_width_fallback':net in ('+3V3','VIN_PD') and width<args.power_width,
                           'source_items':edge['items'],'search':search,'accepted':False}
                    if event['power_width_fallback']:print('POWER_WIDTH_FALLBACK',net,width,flush=True)
                    if path is None:
                        history.append(event);break
                    added=raster.add(path,drill)
                    pcb.ZONE_FILLER(board).Fill(board.Zones());pcb.SaveBoard(str(args.output),board)
                    candidate=lib.run_drc(args.cli,args.output,drc_path)
                    before,after=open_counts(report),open_counts(candidate)
                    new_violations=lib.violations(candidate)-lib.violations(report)
                    keep=after[net]<before[net] and not new_violations
                    event.update({'accepted':keep,'unconnected_before':dict(before),'unconnected_after':dict(after),
                                  'new_violations':list(new_violations),'added_uuids':[lib.uid(x) for x in added],
                                  'actual_track_length_mm':sum(lib.mm(t.GetLength()) for t in added if not isinstance(t,pcb.PCB_VIA)),
                                  'via_positions_mm':[[lib.mm(t.GetPosition().x),lib.mm(t.GetPosition().y)] for t in added if isinstance(t,pcb.PCB_VIA)]})
                    history.append(event)
                    if keep:
                        report=candidate;progress=True
                        print('ACCEPT',net,dict(after),flush=True)
                        manifest['latest_unconnected']=dict(after)
                        manifest_path.write_text(json.dumps(manifest,indent=2)+'\n')
                        break
                    for item in added:retired.append(item);board.Remove(item)
                    pcb.ZONE_FILLER(board).Fill(board.Zones());pcb.SaveBoard(str(args.output),board)
                    print('ROLLBACK',net,new_violations,flush=True)
                    colliders=[objects[u] for _,uuids in new_violations for u in uuids if u in objects and objects[u].GetNetname()!=net]
                    if not colliders:break
                    raster.inflate_obstacles(colliders,0.05*local_try)
                if progress:break
            if progress:break
            failed.add((net,ids))
        if not progress:break
    pcb.ZONE_FILLER(board).Fill(board.Zones());pcb.SaveBoard(str(args.output),board)
    final=lib.run_drc(args.cli,args.output,drc_path);now=lib.track_snapshot(board)
    assert all(now.get(k)==value for k,value in copper.items()),'Existing tracks/vias changed'
    assert lib.placement_snapshot(board)==placement,'Placements changed'
    assert lib.zone_snapshot(board)==zones,'Zone definitions changed'
    assert not(lib.violations(final)-lib.violations(baseline)),'New native DRC violation'
    added=[t for t in board.GetTracks() if lib.uid(t) not in copper]
    assert all(t.GetNetname() in args.nets for t in added),'Non-whitelisted addition'
    assert all(isinstance(t,pcb.PCB_VIA) or t.GetLayer()!=pcb.In1_Cu for t in added),'New In1 track'
    paste_hits=lib.ordinary_via_pad_conflicts(board,copper)
    power_hits=lib.protected_polygon_conflicts(board,copper)
    assert not paste_hits,('New ordinary via overlaps pad/paste',paste_hits)
    assert not power_hits,('Protected power polygon cut',power_hits)
    manifest.update({'phase':'finished','final_unconnected':dict(open_counts(final)),
                     'whitelisted_unconnected':{n:open_counts(final)[n] for n in args.nets if open_counts(final)[n]},
                     'added_objects':len(added),'original_copper_preserved':True,'placements_preserved':True,
                     'zone_definitions_preserved':True,'new_pad_paste_conflicts':paste_hits,
                     'protected_manual_polygon_intrusions':power_hits,
                     'native_geometry_errors':sum(x['severity']=='error' for x in final.get('violations',[])),
                     'native_warnings':sum(x['severity']=='warning' for x in final.get('violations',[])),
                     'elapsed_seconds':round(time.time()-started,2)})
    manifest_path.write_text(json.dumps(manifest,indent=2)+'\n')
    print(json.dumps({k:v for k,v in manifest.items() if k!='history'}),flush=True)


if __name__=='__main__':main()
