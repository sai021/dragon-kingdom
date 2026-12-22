"""Review-bounded removal of obsolete routes for an isolated logic-island integration.
Never mutates input/common CAD. Requires original almost-routed board and candidate.
Native reports drive deletion; original main/USB/PD locked routes are protected.
"""
from pathlib import Path
import argparse,json,math,shutil,subprocess
import pcbnew as p
import wx
_FILL_LOG=wx.LogBuffer();wx.Log.SetActiveTarget(_FILL_LOG)
from propose_logic_island import POSITIONS,xy,sig

def main():
 ap=argparse.ArgumentParser();ap.add_argument('original',type=Path);ap.add_argument('input',type=Path);ap.add_argument('output',type=Path);a=ap.parse_args();assert a.input.resolve()!=a.output.resolve()
 orig=p.LoadBoard(str(a.original));old={x.m_Uuid.AsString():dict(signature=sig(x),net=x.GetNetname(),locked=x.IsLocked(),start=xy(x.GetStart()),end=xy(x.GetEnd()),kind=x.GetClass()) for x in orig.GetTracks()}
 manualpath=Path(__file__).resolve().parents[1]/'kicad/Dragon-V2.kicad_pcb';manual=p.LoadBoard(str(manualpath));manualids={x.m_Uuid.AsString() for x in manual.GetTracks()}
 b=p.LoadBoard(str(a.input));manifest=[];protected_conflicts=[];retained=[];a.output.parent.mkdir(parents=True,exist_ok=True)
 for ext in ['.kicad_pro','.kicad_dru']:
  if a.input.with_suffix(ext).exists():shutil.copy2(a.input.with_suffix(ext),a.output.with_suffix(ext))
 for name in ['fp-lib-table']:
  if (a.input.parent/name).exists() and a.input.parent.resolve()!=a.output.parent.resolve():shutil.copy2(a.input.parent/name,a.output.parent/name)
 if (a.input.parent/'DragonV2.pretty').exists() and a.input.parent.resolve()!=a.output.parent.resolve():shutil.copytree(a.input.parent/'DragonV2.pretty',a.output.parent/'DragonV2.pretty',dirs_exist_ok=True)
 cli=Path(p.__file__).parents[3]/'kicad-cli.exe'
 if not cli.exists():cli=Path(r'C:/Users/sai02/Downloads/dragon/.tools/KiCad/10.0/bin/kicad-cli.exe')
 def removable(k):
  if k not in old:return False
  q=old[k];net=q['net'];aa=q['start'];zz=q['end']
  supply=net in ['+3V3','VIN_PD'] and ((min(aa[0],zz[0])<64.9 and min(aa[1],zz[1])<66.7 and max(aa[0],zz[0])<65) or (net=='VIN_PD' and max(aa[1],zz[1])<63.5))
  if k in manualids and not supply:return False
  if q['locked'] and not supply:return False
  if net.startswith('USB_') or net in ['BUCK_SW','BUCK_BOOT','BUCK_FB','FB_MID','FB_SENSE','AGND','BUCK_MODE','BUCK_SS']:return False
  return True
 def capture(t,reason,iteration):
  q=old[t.m_Uuid.AsString()].copy();q['uuid']=t.m_Uuid.AsString();q['reason']=reason;q['iteration']=iteration;manifest.append(q)
 # Exact polygon/segment test using dense samples plus edge distance catches
 # old traces that silently clear/split the new switching or output zone.
 def pointseg(q,aa,zz):
  dx=zz[0]-aa[0];dy=zz[1]-aa[1];v=max(0,min(1,((q[0]-aa[0])*dx+(q[1]-aa[1])*dy)/(dx*dx+dy*dy or 1)));return math.dist(q,(aa[0]+v*dx,aa[1]+v*dy))
 for iteration in range(60):
  tracks={t.m_Uuid.AsString():t for t in b.GetTracks()};remove={}
  targetzones=[z for z in b.Zones() if not z.GetIsRuleArea() and z.GetLayer()==p.F_Cu and z.GetAssignedPriority()==20 and z.GetNetname() in ['LOGIC_SW','+3V3']]
  moved=[f for f in b.GetFootprints() if f.GetReference() in POSITIONS]
  for k,t in tracks.items():
   if k not in old or not removable(k):continue
   if t.GetNetname()!=old[k]['net']:
    remove[k]='Obsolete fragment reassigned net after contact with relocated net';continue
   if isinstance(t,p.PCB_VIA):
    x,y=xy(t.GetPosition());radius=p.ToMM(t.GetDrillValue())/2
    for f in moved:
     for pad in f.Pads():
      if not pad.IsOnLayer(p.F_Paste):continue
      r=pad.GetBoundingBox();dx=max(p.ToMM(r.GetLeft())-x,x-p.ToMM(r.GetRight()),0);dy=max(p.ToMM(r.GetTop())-y,y-p.ToMM(r.GetBottom()),0)
      if math.hypot(dx,dy)<radius+.001:remove[k]='Obsolete ordinary via overlaps relocated-component paste'
   for zone in targetzones:
    if t.GetNetname()==zone.GetNetname() or not t.IsOnLayer(p.F_Cu):continue
    aa=xy(t.GetStart());zz=xy(t.GetEnd());w=p.ToMM(t.GetWidth(p.F_Cu) if isinstance(t,p.PCB_VIA) else t.GetWidth())/2+.205
    poly=zone.Outline();edge=poly.COutline(0);pts=[xy(edge.CPoint(i)) for i in range(edge.PointCount())]
    count=max(1,int(math.dist(aa,zz)/.05)+1)
    for i in range(count+1):
     q=(aa[0]+(zz[0]-aa[0])*i/count,aa[1]+(zz[1]-aa[1])*i/count)
     if poly.Contains(p.VECTOR2I(p.FromMM(q[0]),p.FromMM(q[1]))) or min(pointseg(q,ee,ee2) for ee,ee2 in zip(pts,pts[1:]+pts[:1]))<w:
      remove[k]='Obsolete foreign route intrudes new '+zone.GetNetname()+' power polygon';break
  if not remove:
   p.SaveBoard(str(a.output),b)
   report=a.output.with_name(a.output.stem+f'-drc-{iteration}.json')
   subprocess.run([str(cli),'pcb','drc','--format','json','--output',str(report),str(a.output)],check=True,capture_output=True,text=True)
   drc=json.loads(report.read_text())
   for violation in drc['violations']:
    ids=[x['uuid'] for x in violation['items']];choices=[k for k in ids if k in tracks and removable(k)]
    if choices:
     for k in choices:remove[k]='Native '+violation['type']+': '+violation['description']
    else:protected_conflicts.append(violation)
   print('Iteration',iteration,'violations',len(drc['violations']),'opens',len(drc['unconnected_items']),'remove',len(remove),flush=True)
   if not remove:break
  else:print('Iteration',iteration,'proactive obsolete removals',len(remove),flush=True)
  pads_by_net={}
  for fp in b.GetFootprints():
   for pad in fp.Pads():
    pads_by_net.setdefault(pad.GetNetname(),[]).append((xy(pad.GetPosition()),max(p.ToMM(pad.GetSize().x),p.ToMM(pad.GetSize().y))/2+.05))
  while True:
   added_peel=0
   rem_tracks=[t for k,t in tracks.items() if k not in remove]
   removed_pts={pt for rk in remove if rk in tracks for pt in ([xy(tracks[rk].GetPosition())] if isinstance(tracks[rk],p.PCB_VIA) else [xy(tracks[rk].GetStart()),xy(tracks[rk].GetEnd())])}
   for k,t in tracks.items():
    if k in remove or k not in old or not removable(k):continue
    net=old[k]['net'];pts=[xy(t.GetPosition())] if isinstance(t,p.PCB_VIA) else [xy(t.GetStart()),xy(t.GetEnd())]
    if not any(math.dist(pt,rpt)<.005 for pt in pts for rpt in removed_pts):continue
    for pt in pts:
     if any(math.dist(pt,pp)<=r for pp,r in pads_by_net.get(net,[])):continue
     if isinstance(t,p.PCB_VIA) and net in ('+3V3','GND'):continue
     deg=sum(1 for u in rem_tracks if u is not t and (u.GetNetname()==net or (u.m_Uuid.AsString() in old and old[u.m_Uuid.AsString()]['net']==net)) and (math.dist(pt,xy(u.GetStart()))<.005 or math.dist(pt,xy(u.GetEnd()))<.005))
     if deg==0:
      remove[k]='Connected obsolete dangling chain';added_peel+=1;break
   if not added_peel:break
  for k,reason in remove.items():
   t=tracks[k];capture(t,reason,iteration);retained.append(t);b.Remove(t)
  stage=a.output.with_name(a.output.stem+'-cleanup-stage.kicad_pcb');p.SaveBoard(str(stage),b)
  previous_board=b;b=p.LoadBoard(str(stage))
  for z in b.Zones():z.UnFill()
  _FILL_LOG.Clear();p.ZONE_FILLER(b).Fill(b.Zones());fill_log=_FILL_LOG.GetBuffer()
  if fill_log:print(fill_log,flush=True)
 else:raise RuntimeError('Cleanup iteration limit; inspect intermediate')
 # The output contains all surviving original route geometry unchanged.
 survivors={t.m_Uuid.AsString():sig(t) for t in b.GetTracks() if t.m_Uuid.AsString() in old}
 assert all(s==old[k]['signature'] for k,s in survivors.items())
 p.SaveBoard(str(a.output),b)
 finalreport=a.output.with_name(a.output.stem+'-drc.json');subprocess.run([str(cli),'pcb','drc','--format','json','--output',str(finalreport),str(a.output)],check=True,capture_output=True,text=True);drc=json.loads(finalreport.read_text())
 a.output.with_suffix('.cleanup.json').write_text(json.dumps(dict(original=str(a.original.resolve()),input=str(a.input.resolve()),output=str(a.output.resolve()),removed_items=manifest,removed_count=len(manifest),original_surviving_routes_unchanged=True,violations=drc['violations'],native_violation_count=len(drc['violations']),native_unconnected_count=len(drc['unconnected_items']),unconnected_items=drc['unconnected_items'],native_fill_messages=_FILL_LOG.GetBuffer(),native_fill_converged='did not converge' not in _FILL_LOG.GetBuffer(),status='INTERMEDIATE_NOT_APPROVED'),indent=2))
 print('FINAL',len(drc['violations']),'violations',len(drc['unconnected_items']),'open',len(manifest),'obsolete items removed')
if __name__=='__main__':main()


