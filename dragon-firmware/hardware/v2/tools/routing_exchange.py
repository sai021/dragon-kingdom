"""Local routing exchange with immutable source and preservation assertions.

Run export into an ignored job directory, run the pinned Java router, then
import into a candidate board. This never overwrites the authoritative PCB.
Native DRC and engineering review are required before promoting a candidate.
"""
from pathlib import Path
import argparse,json,re,shutil
import pcbnew as pcb

P=Path(__file__).resolve().parents[1]
ap=argparse.ArgumentParser();ap.add_argument('mode',choices=['export','import'])
ap.add_argument('--job',type=Path,required=True);args=ap.parse_args()
job=args.job.resolve();job.mkdir(parents=True,exist_ok=True)
source=P/'kicad/Dragon-V2.kicad_pcb'
manual={'BUCK_SW','BUCK_BOOT','BUCK_FB','FB_MID','FB_SENSE','BUCK_SS','BUCK_MODE','AGND',
        'LOGIC_SW','LOGIC_BST','USB_DP','USB_DM','USB_DP_CONN','USB_DM_CONN'}
power={'LED_5V_RAW','LED_5V','VIN_PD','VBUS_RAW','VBUS_FUSED','+3V3'}

def geometry(b):
    tracks={}
    for t in b.GetTracks():
        if not t.IsLocked():continue
        via=isinstance(t,pcb.PCB_VIA)
        tracks[t.m_Uuid.AsString()]=(t.GetClass(),t.GetNetname(),t.GetStart().x,t.GetStart().y,
            t.GetEnd().x,t.GetEnd().y,t.GetLayer(),t.GetWidth(pcb.F_Cu) if via else t.GetWidth(),
            t.IsLocked(),t.GetDrillValue() if via else None,
            t.GetPrimaryDrillFilledFlag() if via else None,t.GetPrimaryDrillCappedFlag() if via else None)
    fps={f.GetReference():(f.GetPosition().x,f.GetPosition().y,f.GetOrientationDegrees(),f.GetLayer()) for f in b.GetFootprints()}
    zones=[]
    for z in b.Zones():
        outlines=[]
        for k in range(z.Outline().OutlineCount()):
            q=z.Outline().COutline(k)
            outlines.append(tuple((q.CPoint(i).x,q.CPoint(i).y) for i in range(q.PointCount())))
        zones.append((z.m_Uuid.AsString(),z.GetNetname(),z.GetIsRuleArea(),z.GetLayerSet().FmtBin(),
            tuple(outlines),z.GetDoNotAllowTracks(),z.GetDoNotAllowVias(),z.GetDoNotAllowZoneFills(),
            z.GetAssignedPriority(),z.GetLocalClearance(),z.GetThermalReliefGap(),z.GetThermalReliefSpokeWidth()))
    return tracks,fps,zones

if args.mode=='export':
    assert not (job/'source.kicad_pcb').exists(),'Use a new job directory; snapshot must not be replaced.'
    shutil.copy2(source,job/'source.kicad_pcb')
    shutil.copy2(source.with_suffix('.kicad_pro'),job/'source.kicad_pro')
    b=pcb.LoadBoard(str(source));settings=b.GetDesignSettings().m_NetSettings
    members={k:[] for k in ['MANUAL_ONLY','POWER_BRANCHES','SIGNALS','GROUND']}
    for net in b.GetNetsByNetcode().values():
        name=net.GetNetname()
        if not name:continue
        group='GROUND' if name=='GND' else 'MANUAL_ONLY' if name in manual else 'POWER_BRANCHES' if name in power else 'SIGNALS'
        members[group].append(name)
    widths={'MANUAL_ONLY':.2,'POWER_BRANCHES':.5,'SIGNALS':.15,'GROUND':.3}
    for group,names in members.items():
        nc=pcb.NETCLASS(group);nc.SetTrackWidth(pcb.FromMM(widths[group]));nc.SetClearance(pcb.FromMM(.2))
        nc.SetViaDiameter(pcb.FromMM(.6 if group in ['POWER_BRANCHES','GROUND'] else .45))
        nc.SetViaDrill(pcb.FromMM(.3 if group in ['POWER_BRANCHES','GROUND'] else .2))
        settings.SetNetclass(group,nc)
        for name in names:
            settings.SetNetclassPatternAssignment(name,group);b.FindNet(name).SetNetClass(nc)
    for f in b.GetFootprints():f.SetLocked(True)
    assert pcb.ExportSpecctraDSN(b,str(job/'input.dsn'))
    dsn=(job/'input.dsn').read_text()
    # Classes alone are rewritten. Keep package/plane/keepout/wiring syntax
    # from KiCad intact, including its special unpaired string_quote token.
    starts=list(re.finditer(r'\n    \(class\s',dsn));spans=[]
    for m in starts:
        start=m.start()+5;depth=0;quoted=False;escape=False
        for i in range(start,len(dsn)):
            ch=dsn[i]
            if escape:escape=False;continue
            if ch=='\\' and quoted:escape=True;continue
            if ch=='"':quoted=not quoted
            if quoted:continue
            if ch=='(':depth+=1
            elif ch==')':
                depth-=1
                if depth==0:spans.append((m.start(),i+1));break
    assert spans,'No DSN net classes found'
    blocks=[]
    for group,names in members.items():
        via='Via[0-3]_600:300_um' if group in ['POWER_BRANCHES','GROUND'] else 'Via[0-3]_450:200_um'
        assert via in dsn,(group,'Missing exported via padstack')
        layers='' if group=='GROUND' else '(use_layer F.Cu In2.Cu B.Cu)'
        blocks.append('\n    (class '+group+' '+' '.join(json.dumps(n) for n in sorted(names))+
            '\n      (circuit '+layers+' (use_via '+json.dumps(via)+'))'+
            '\n      (rule (width '+str(round(widths[group]*1000))+') (clearance 200)))')
    for start,end in reversed(spans):dsn=dsn[:start]+(''.join(blocks) if start==spans[0][0] else '')+dsn[end:]
    (job/'input.dsn').write_text(dsn)
    (job/'exchange.json').write_text(json.dumps({'classes':members,'source':str(source),
        'policy':'In1 GND only; preserve all locked power/USB and zones; power autorouting only adds branches'},indent=2))
    print('Exported',job/'input.dsn')
else:
    b=pcb.LoadBoard(str(job/'source.kicad_pcb'));before=geometry(b)
    assert pcb.ImportSpecctraSES(b,str(job/'output.ses'))
    # DSN decimal export can round a native floating conversion by 1 nm.
    # Restore only <=2 nm translation quantization, never real placement
    # changes, angle changes or side flips. Compare exact geometry afterwards.
    restored=[]
    for f in b.GetFootprints():
        ref=f.GetReference();x,y,angle,layer=before[1][ref];q=f.GetPosition()
        if (q.x,q.y)==(x,y):continue
        assert abs(q.x-x)<=2 and abs(q.y-y)<=2 and f.GetOrientationDegrees()==angle and f.GetLayer()==layer,(ref,'Real placement change')
        f.SetPosition(pcb.VECTOR2I(x,y));restored.append(ref)
    assert geometry(b)==before,'Locked routes, placements or zones changed; reject candidate'
    assert not any(t.GetLayer()==pcb.In1_Cu for t in b.GetTracks() if not isinstance(t,pcb.PCB_VIA)),'In1 contains signal/power tracks'
    pcb.ZONE_FILLER(b).Fill(b.Zones());pcb.SaveBoard(str(job/'candidate.kicad_pcb'),b)
    shutil.copy2(job/'source.kicad_pro',job/'candidate.kicad_pro')
    shutil.copy2(source.with_suffix('.kicad_dru'),job/'candidate.kicad_dru')
    shutil.copy2(P/'kicad/fp-lib-table',job/'fp-lib-table')
    shutil.copytree(P/'kicad/DragonV2.pretty',job/'DragonV2.pretty',dirs_exist_ok=True)
    (job/'preservation.json').write_text(json.dumps({'locked_items_preserved':len(before[0]),
        'placements_preserved':len(before[1]),'zones_preserved':len(before[2]),'In1_signal_tracks':0,
        'restored_at_most_2nm_export_quantization':restored},indent=2))
    print('Imported candidate with preserved geometry:',job/'candidate.kicad_pcb')
