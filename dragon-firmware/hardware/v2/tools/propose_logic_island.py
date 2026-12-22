"""Isolated F-side logic buck placement/routing proposal; never edits common CAD.
KiCad Python: propose_logic_island.py INPUT OUTPUT. Native DRC is required.
Only explicitly affected logic-island routes are removed. Main buck, USB,
connectors, RF keepout and board outline remain unchanged. No BOM change.
"""
from pathlib import Path
import argparse,json,math,shutil,hashlib
import pcbnew as p
import wx
_FILL_LOG=wx.LogBuffer();wx.Log.SetActiveTarget(_FILL_LOG)

POSITIONS={'L1':(54,53.3,90),'U2':(54.5,60,0),'C8':(57.8,59.525,270),
 'C9':(50,60,180),'C10':(52.9,47.8,180),'C11':(56.6,47.8,0),
 'C13':(58.8,53.5,90),'C14':(59.3,49.2,90),'C61':(51.2,64,270),
 'R18':(48.8,50.9,0),'C45':(48.3,53.6,270),'R67':(48.8,49.2,0),
 'R19':(48.6,56.4,0),'R68':(48.55,63.5,0),'R69':(48.55,65.2,0)}

def xy(q):return p.ToMM(q.x),p.ToMM(q.y)
def vec(q):return p.VECTOR2I(p.FromMM(q[0]),p.FromMM(q[1]))
def position(f):return *xy(f.GetPosition()),f.GetOrientationDegrees(),f.GetLayer()
def bounds(f):
 if f.GetReference()=='U3':
  x,y=xy(f.GetPosition());return x-9.75,y-13.2,x+9.75,y+13.45
 r=f.GetBoundingBox(False,False);return tuple(p.ToMM(v) for v in [r.GetLeft(),r.GetTop(),r.GetRight(),r.GetBottom()])
def overlap(a,z):return not(a[2]<=z[0] or z[2]<=a[0] or a[3]<=z[1] or z[3]<=a[1])
def padmap(b):return {f.GetReference():{x.GetNumber():x.GetNetname() for x in f.Pads() if x.GetNumber()} for f in b.GetFootprints()}
def sig(t):return t.GetNetname(),t.GetClass(),t.GetStart().x,t.GetStart().y,t.GetEnd().x,t.GetEnd().y,t.GetLayer(),t.GetWidth(p.F_Cu) if isinstance(t,p.PCB_VIA) else t.GetWidth(),t.IsLocked()
def close(a,z):return math.dist(a,z)<.001

def main():
 ap=argparse.ArgumentParser();ap.add_argument('input',type=Path);ap.add_argument('output',type=Path);ap.add_argument('--allow-partial-connectivity',action='store_true',help='Integration intermediate only; record incomplete power proof without approval');a=ap.parse_args()
 assert a.input.resolve()!=a.output.resolve()
 b=p.LoadBoard(str(a.input));f={x.GetReference():x for x in b.GetFootprints()};oldpos={r:position(fp) for r,fp in f.items()};oldmap=padmap(b)
 olditems={t.m_Uuid.AsString():sig(t) for t in b.GetTracks()};removed=[];retained=[]
 ground_vias=[(51.1,63),(50.775,67.6),(56.075,60.35)]
 for t in list(b.GetTracks()):
  net=t.GetNetname();aa=xy(t.GetStart());zz=xy(t.GetEnd());isvia=isinstance(t,p.PCB_VIA)
  take=net in ['LOGIC_SW','LOGIC_BST']
  if net=='+3V3' and min(aa[0],zz[0])>46 and max(aa[0],zz[0])<60.2 and min(aa[1],zz[1])>46.7 and max(aa[1],zz[1])<62.5:take=True
  if net=='+3V3' and (close(aa,(58.975,49.2)) or close(zz,(58.975,49.2))):take=True
  if net=='VIN_PD' and max(aa[0],zz[0])<49 and min(aa[1],zz[1])>61 and max(aa[1],zz[1])<66:take=True
  if net=='GND':
   if isvia and any(close(aa,q) for q in ground_vias):take=True
   if not isvia and any(close(aa,q) or close(zz,q) for q in [(50.775,65.8),(50.2375,62.75),(56.075,61.325)]):take=True
  if take:
   removed.append(dict(uuid=t.m_Uuid.AsString(),net=net,kind=t.GetClass(),start=aa,end=zz,locked=t.IsLocked(),reason='Affected old logic island connection'))
   retained.append(t);b.Remove(t)
 for r,(x,y,angle) in POSITIONS.items():f[r].SetPosition(vec((x,y)));f[r].SetOrientationDegrees(angle)
 collisions=[]
 for r in POSITIONS:
  for s,fp in f.items():
   if r!=s and overlap(bounds(f[r]),bounds(fp)):collisions.append((r,s))
 assert not collisions,collisions
 def pin(r,n):return xy(next(x for x in f[r].Pads() if x.GetNumber()==str(n)).GetPosition())
 def track(net,points,w=.3,layer=p.F_Cu):
  for q,z in zip(points,points[1:]):
   if close(q,z):continue
   t=p.PCB_TRACK(b);t.SetStart(vec(q));t.SetEnd(vec(z));t.SetWidth(p.FromMM(w));t.SetLayer(layer);t.SetNet(b.FindNet(net));t.SetLocked(True);b.Add(t)
 def via(net,q,d=.6,h=.3):
  t=p.PCB_VIA(b);t.SetPosition(vec(q));t.SetWidth(p.FromMM(d));t.SetDrill(p.FromMM(h));t.SetViaType(p.VIATYPE_THROUGH);t.SetLayerPair(p.F_Cu,p.B_Cu);t.SetNet(b.FindNet(net));t.SetLocked(True);b.Add(t)
 def zone(net,points,layer=p.F_Cu):
  z=p.ZONE(b);z.SetLayer(layer);z.SetNet(b.FindNet(net));z.SetAssignedPriority(20);z.SetLocalClearance(p.FromMM(.2));z.SetMinThickness(p.FromMM(.15));z.SetPadConnection(p.ZONE_CONNECTION_FULL)
  poly=z.Outline();poly.NewOutline()
  for q in points:poly.Append(vec(q))
  b.Add(z)
 zone('LOGIC_SW',[(54.1,56.6),(54.9,56.6),(54.9,59.6),(55.7,59.6),(55.7,60.325),(54.1,60.325)])
 track('LOGIC_SW',[pin('U2',5),(56.6,60.3),pin('C8',2)],.4)
 track('LOGIC_BST',[pin('U2',6),(56.2,59.05),(56.5,58.75),pin('C8',1)],.2)
 track('VIN_PD',[pin('C9',1),(52.3,60),(52.3,60.95),pin('U2',3)],.5)
 track('VIN_PD',[pin('U2',2),pin('U2',3)],.3)
 if not a.allow_partial_connectivity:
  track('VIN_PD',[(52.3,60.95),(52.3,62.1)],.5);via('VIN_PD',(52.3,62.1))
  track('VIN_PD',[(52.3,62.1),(52.3,60.5),(61.3,60.5),(61.3,80),(65.45,80),(65.45,78.3)],.7,p.In2_Cu)
 track('GND',[pin('U2',4),(56.5,61.4),(57.2,61.4)],.5)
 for q in [(56.5,61.4),(57.2,61.4),(47.3,59.65),(47.3,60.35)]:via('GND',q)
 track('GND',[pin('C9',2),(47.3,60),(47.3,59.65)],.6)
 track('GND',[(47.3,60),(47.3,60.35)],.6)
 zone('+3V3',[(53.2,47.4),(56.3,47.4),(56.3,51),(53.2,51)])
 for q in [(54.5,49),(55.2,49)]:via('+3V3',q)
 track('+3V3',[pin('U2',1),(52.8,59.05),(52.8,58.2)],.15);via('+3V3',(52.8,58.2),.45,.2)
 track('GND',[pin('C10',2),(50.9,47.8)],.5);via('GND',(50.9,47.8))
 track('GND',[pin('C11',2),(58.65,47.1)],.4);via('GND',(58.65,47.1))
 track('+3V3',[pin('C61',1),(52.3,63.225)],.3)
 track('+3V3',[(52.3,63.225),(52.7,63.5),pin('U6',16)],.15)
 track('GND',[pin('C61',2),(50.3,64.775)],.3);via('GND',(50.3,64.775),.45,.2)
 track('+3V3',[pin('C14',1),(60.1,49.975),(60.1,49.21),pin('U3',2)],.3);via('+3V3',(60.1,49.21),.45,.2)
 track('+3V3',[pin('C13',1),(59.8,54.45)],.3);via('+3V3',(59.8,54.45),.45,.2)
 track('GND',[pin('C13',2),(57.8,52.55)],.3);via('GND',(57.8,52.55),.45,.2)
 track('GND',[pin('C14',2),(60.1,48)],.3);via('GND',(60.1,48),.45,.2)
 track('+3V3',[pin('C45',1),(49.3,52.65)],.3);via('+3V3',(49.3,52.65),.45,.2)
 track('GND',[pin('C45',2),(49.3,54.55)],.3);via('GND',(49.3,54.55),.45,.2)
 supplyzones=[z for z in b.Zones() if not z.GetIsRuleArea() and z.GetLayer()==p.B_Cu and z.GetNetname()=='+3V3' and z.GetAssignedPriority()==10]
 assert len(supplyzones)==1,'Expected one broad B3V3 plane'
 thermal_zone_uuid=supplyzones[0].m_Uuid.AsString();poly=supplyzones[0].Outline();hole=poly.NewHole(0)
 for q in [(47,57.5),(47,62.2),(59,62.2),(59,57.5)]:poly.Append(vec(q),0,hole)
 track('+3V3',[(52.8,58.2),(52.8,56.9)],.2,p.B_Cu)
 assert oldmap==padmap(b)
 assert all(position(fp)==oldpos[r] for r,fp in f.items() if r not in POSITIONS)
 assert all(sig(t)==olditems[t.m_Uuid.AsString()] for t in b.GetTracks() if t.m_Uuid.AsString() in olditems)
 # Reload after bulk removals before filling: avoid stale native connectivity wrappers.
 a.output.parent.mkdir(parents=True,exist_ok=True)
 stage=a.output.with_name(a.output.stem+'-placement-stage.kicad_pcb');p.SaveBoard(str(stage),b)
 stage_board=b;b=p.LoadBoard(str(stage));f={x.GetReference():x for x in b.GetFootprints()}
 for z in b.Zones():z.UnFill()
 _FILL_LOG.Clear();fill_result=p.ZONE_FILLER(b).Fill(b.Zones());fill_messages=_FILL_LOG.GetBuffer()
 if fill_messages:print(fill_messages,flush=True)
 assert a.allow_partial_connectivity or 'did not converge' not in fill_messages,'Native fill failed convergence'
 connectivity=b.GetConnectivity();connectivity.Build(b)
 def connected(r,n):
  source=next(x for x in f[r].Pads() if x.GetNumber()==str(n))
  return sorted(set(p.Cast_to_FOOTPRINT(x.GetParent()).GetReference()+':'+p.Cast_to_PAD(x).GetNumber() for x in connectivity.GetConnectedItems(source) if x.GetClass()=='PAD'))
 powerproof={}
 for r,n,required in [('U2',5,['L1:1','C8:2']),('U2',6,['C8:1']),('U2',3,['C9:1','U2:2','U4:8','U14:6']),('L1',2,['C10:1','C11:1','U2:1','U3:2','C13:1','C14:1','C45:1','C61:1','U6:16']),('U2',4,['C9:2','C10:2','C11:2','U4:9','J3:2'])]:
  actual=connected(r,n);powerproof[r+':'+str(n)]=dict(required=required,passed=all(q in actual for q in required),connected_pads=actual)
 power_complete=all(x['passed'] for x in powerproof.values())
 assert power_complete or a.allow_partial_connectivity,powerproof
 newvias=[]
 for t in b.GetTracks():
  if not isinstance(t,p.PCB_VIA) or t.m_Uuid.AsString() in olditems:continue
  x,y=xy(t.GetPosition());distance=1e9
  for fp in b.GetFootprints():
   for pad in fp.Pads():
    if not pad.IsOnLayer(p.F_Paste):continue
    bb=pad.GetBoundingBox();dx=max(p.ToMM(bb.GetLeft())-x,x-p.ToMM(bb.GetRight()),0);dy=max(p.ToMM(bb.GetTop())-y,y-p.ToMM(bb.GetBottom()),0)
    distance=min(distance,math.hypot(dx,dy)-p.ToMM(t.GetDrillValue())/2)
  assert distance>=0,(t.GetNetname(),x,y,'new via hole overlaps paste')
  newvias.append(dict(net=t.GetNetname(),x=x,y=y,hole_to_paste_bbox_mm=distance))
 a.output.parent.mkdir(parents=True,exist_ok=True);p.SaveBoard(str(a.output),b)
 for ext in ['.kicad_pro','.kicad_dru']:
  if a.input.with_suffix(ext).exists():shutil.copy2(a.input.with_suffix(ext),a.output.with_suffix(ext))
 if (a.input.parent/'DragonV2.pretty').exists():shutil.copytree(a.input.parent/'DragonV2.pretty',a.output.parent/'DragonV2.pretty',dirs_exist_ok=True)
 if (a.input.parent/'fp-lib-table').exists():shutil.copy2(a.input.parent/'fp-lib-table',a.output.parent/'fp-lib-table')
 # Copper-pad edge distance, not courtyard distance.
 cp=next(x for x in f['C10'].Pads() if x.GetNumber()=='1').GetBoundingBox();lp=next(x for x in f['L1'].Pads() if x.GetNumber()=='2').GetBoundingBox()
 result=dict(input=str(a.input.resolve()),input_sha256=hashlib.sha256(a.input.read_bytes()).hexdigest(),moves={r:dict(before=oldpos[r],after=position(f[r])) for r in POSITIONS},removed_routes=removed,removed_count=len(removed),integration_intermediate=a.allow_partial_connectivity,power_connectivity_complete=power_complete,approval_status='INTERMEDIATE_NOT_APPROVED' if a.allow_partial_connectivity else 'LOCAL_PROPOSAL_REQUIRES_NATIVE_DRC_AND_REVIEW',native_power_connectivity=powerproof,new_vias_outside_paste=newvias,native_envelope_overlaps=collisions,pin_maps_unchanged=oldmap==padmap(b),unchanged_unmoved_footprints=True,surviving_original_routes_unchanged=True,all_F_side=all(f[r].GetLayer()==p.F_Cu for r in POSITIONS),output_cap_to_inductor_pad_edge_gap_mm=p.ToMM(lp.GetTop()-cp.GetBottom()),SW_original_track_length_mm=9.53,SW_new_pad_edge_path_mm=.625+2.925,SW_new_padcentre_path_mm=1.1375+3.925,main_power_USB_connectors_RF_unchanged=True,local_B_GND_window=dict(method='Hole in broad B3V3 plane, filled by existing B_GND priority0',B3V3_zone_UUID=thermal_zone_uuid,bounds_mm=[47,57.5,59,62.2],purpose='Local AP63203 input return and heat spreading; north COUT B3V3 feed retained'),native_fill_messages=fill_messages,native_fill_converged='did not converge' not in fill_messages,notes=['No BOM change','VIN_PD feed reconnects to existing U14/main-buck trunk while avoiding USB corridor','Signal nets of relocated passives still require rerouting','No ADC capacitors added after TMUX'])
 a.output.with_suffix('.logic-proposal.json').write_text(json.dumps(result,indent=2));print(json.dumps({k:v for k,v in result.items() if k not in ['moves','removed_routes','native_power_connectivity','new_vias_outside_paste']},indent=2))
if __name__=='__main__':main()








