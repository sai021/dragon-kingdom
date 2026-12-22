"""Add six signal repairs to an isolated candidate; never overwrite input.
Run with KiCad Python3.11 + NumPy2.4.6. In1 remains GND only. Native DRC is mandatory.\n--local-rework replaces three explicitly authorized unlocked ESP_EN segments\nand one LED_VOLT_SENSE segment to permit the fifth IMON repair. EFUSE_PGOOD\nis intentionally left to a separate helper. Input is never overwritten.
"""
from pathlib import Path
import argparse,heapq,math,json,shutil,hashlib
try:
 import numpy as np
except ImportError as exc:
 raise RuntimeError('Requires NumPy for KiCad Python3.11; tested2.4.6 in KiCad/bin/Lib/site-packages') from exc
import pcbnew as p

STEP=.1; X0=40.;Y0=40.; NX=601;NY=501
LAYERS=[p.F_Cu,p.In2_Cu,p.B_Cu]

def mm(v):return p.ToMM(v)
def vec(x,y):return p.VECTOR2I(p.FromMM(x),p.FromMM(y))
def xy(q):return mm(q.x),mm(q.y)
def node(x,y,l):return (round((x-X0)/STEP),round((y-Y0)/STEP),l)
def point(n):return X0+n[0]*STEP,Y0+n[1]*STEP

def rect(mask,l,x1,y1,x2,y2,margin):
 i=max(0,int((x1-margin-X0)/STEP));j=max(0,int((y1-margin-Y0)/STEP));k=min(NX,int((x2+margin-X0)/STEP)+2);m=min(NY,int((y2+margin-Y0)/STEP)+2)
 if i>=k or j>=m:return
 xx=X0+np.arange(i,k)*STEP;yy=Y0+np.arange(j,m)*STEP
 d=np.maximum(np.maximum(x1-xx,xx-x2),0)[None,:]**2+np.maximum(np.maximum(y1-yy,yy-y2),0)[:,None]**2
 mask[l,j:m,i:k]|=d<=margin**2

def seg(mask,l,a,z,r):
 x1,y1=a;x2,y2=z;i=max(0,int((min(x1,x2)-r-X0)/STEP));j=max(0,int((min(y1,y2)-r-Y0)/STEP));k=min(NX,int((max(x1,x2)+r-X0)/STEP)+2);m=min(NY,int((max(y1,y2)+r-Y0)/STEP)+2)
 if i>=k or j>=m:return
 xx=X0+np.arange(i,k)*STEP;yy=Y0+np.arange(j,m)*STEP;dx=x2-x1;dy=y2-y1
 t=np.clip(((xx[None,:]-x1)*dx+(yy[:,None]-y1)*dy)/(dx*dx+dy*dy or 1),0,1)
 mask[l,j:m,i:k]|=(xx[None,:]-x1-t*dx)**2+(yy[:,None]-y1-t*dy)**2<=r*r

def polygon(mask,l,poly,margin):
 pts=[xy(poly.CPoint(i)) for i in range(poly.PointCount())];xx=X0+np.arange(NX)*STEP;yy=Y0+np.arange(NY)*STEP;inside=np.zeros((NY,NX),bool)
 for a,z in zip(pts,pts[1:]+pts[:1]):
  x1,y1=a;x2,y2=z
  inside^=((y1>yy[:,None])!=(y2>yy[:,None])) & (xx[None,:] < (x2-x1)*(yy[:,None]-y1)/(y2-y1+1e-30)+x1)
  seg(mask,l,a,z,margin)
 mask[l]|=inside

def masks(b,net):
 blocked=np.zeros((3,NY,NX),bool); vb=np.zeros_like(blocked)
 for mask in [blocked,vb]:mask[:,:6,:]=True;mask[:,-6:,:]=True;mask[:,:,:6]=True;mask[:,:,-6:]=True
 for t in b.GetTracks():
  same=t.GetNetname()==net
  layers=range(3) if isinstance(t,p.PCB_VIA) else [LAYERS.index(t.GetLayer())] if t.GetLayer() in LAYERS else []
  if not same:
   w=mm(t.GetWidth(p.F_Cu) if isinstance(t,p.PCB_VIA) else t.GetWidth())/2
   for l in layers:
    seg(blocked,l,xy(t.GetStart()),xy(t.GetEnd()),w+.075+.205)
    seg(vb,l,xy(t.GetStart()),xy(t.GetEnd()),w+.225+.205)
  if isinstance(t,p.PCB_VIA):
   for l in range(3):seg(vb,l,xy(t.GetPosition()),xy(t.GetPosition()),mm(t.GetDrillValue())/2+.1+.255)
 for f in b.GetFootprints():
  for pad in f.Pads():
   r=pad.GetBoundingBox();bounds=[mm(v) for v in [r.GetLeft(),r.GetTop(),r.GetRight(),r.GetBottom()]]
   for l,layer in enumerate(LAYERS):
    if pad.IsOnLayer(layer):
     if pad.GetNetname()!=net:rect(blocked,l,*bounds,.075+.205)
     # Every pad is a no-via area, including our own: no accidental VIP.
     rect(vb,l,*bounds,.225+.205 if pad.GetNetname()!=net else .23)
 for z in b.Zones():
  if z.GetIsRuleArea():
   for l,layer in enumerate(LAYERS):
    if z.IsOnLayer(layer):
     if z.GetDoNotAllowTracks():polygon(blocked,l,z.Outline().COutline(0),.08)
     if z.GetDoNotAllowVias():polygon(vb,l,z.Outline().COutline(0),.23)
  elif z.GetNetname() not in ['GND','+3V3',net] and z.GetAssignedPriority()>0:
   for l,layer in enumerate(LAYERS):
    if z.IsOnLayer(layer):
     polygon(blocked,l,z.Outline().COutline(0),.28);polygon(vb,l,z.Outline().COutline(0),.43)
 return blocked,np.any(vb,axis=0)

def astar(blocked,vb,start,end):
 sx,sy,sl=start;ex,ey,el=end
 blocked[sl,sy,sx]=False;blocked[el,ey,ex]=False
 def h(n):
  dx=abs(n[0]-ex);dy=abs(n[1]-ey)
  return max(dx,dy)+.41421356*min(dx,dy)+(0 if n[2]==el else 12)
 heap=[(h(start),0,start)];best={start:0};prev={};steps=0
 dirs=[(1,0,1),(-1,0,1),(0,1,1),(0,-1,1),(1,1,1.41421356),(-1,1,1.41421356),(1,-1,1.41421356),(-1,-1,1.41421356)]
 while heap:
  _,g,n=heapq.heappop(heap)
  if g!=best.get(n):continue
  if n==end:
   out=[n]
   while n in prev:n=prev[n];out.append(n)
   return out[::-1],steps
  steps+=1
  if steps>1800000:break
  x,y,l=n
  for dx,dy,c in dirs:
   xx=x+dx;yy=y+dy
   if not(0<=xx<NX and 0<=yy<NY) or blocked[l,yy,xx]:continue
   if dx and dy and (blocked[l,y,xx] or blocked[l,yy,x]):continue
   q=(xx,yy,l);gg=g+c*(2.5 if l==2 and Y0+y*STEP<66.5 else 1)
   if gg<best.get(q,1e20):best[q]=gg;prev[q]=n;heapq.heappush(heap,(gg+h(q),gg,q))
  if not vb[y,x]:
   for ll in range(3):
    if ll==l or blocked[ll,y,x]:continue
    q=(x,y,ll);gg=g+35
    if gg<best.get(q,1e20):best[q]=gg;prev[q]=n;heapq.heappush(heap,(gg+h(q),gg,q))
 raise RuntimeError('No route after '+str(steps))

def addtrack(b,net,a,z,layer):
 if math.dist(a,z)<1e-7:return
 t=p.PCB_TRACK(b);t.SetStart(vec(*a));t.SetEnd(vec(*z));t.SetWidth(p.FromMM(.15));t.SetLayer(layer);t.SetNet(b.FindNet(net));b.Add(t)
def addvia(b,net,q):
 v=p.PCB_VIA(b);v.SetPosition(vec(*q));v.SetWidth(p.FromMM(.45));v.SetDrill(p.FromMM(.2));v.SetViaType(p.VIATYPE_THROUGH);v.SetLayerPair(p.F_Cu,p.B_Cu);v.SetNet(b.FindNet(net));b.Add(v)

def main():
 global STEP,X0,Y0,NX,NY
 ap=argparse.ArgumentParser();ap.add_argument('input',type=Path);ap.add_argument('output',type=Path);ap.add_argument('--only',default='');ap.add_argument('--local-rework',action='store_true');args=ap.parse_args()
 assert args.input.resolve()!=args.output.resolve(),'Input must remain immutable'
 assert not(args.local_rework and args.only),'Local rework requires its complete repair sequence'
 b=p.LoadBoard(str(args.input));original_ids={t.m_Uuid.AsString() for t in b.GetTracks()};original_fps={f.GetReference():(f.GetPosition().x,f.GetPosition().y,f.GetOrientationDegrees(),f.GetLayer()) for f in b.GetFootprints()};locked_geometry={t.m_Uuid.AsString():(t.GetStart().x,t.GetStart().y,t.GetEnd().x,t.GetEnd().y,t.GetLayer(),t.GetWidth(p.F_Cu) if isinstance(t,p.PCB_VIA) else t.GetWidth()) for t in b.GetTracks() if t.IsLocked()};locked={t.m_Uuid.AsString() for t in b.GetTracks() if t.IsLocked()};before=len(list(b.GetTracks()));removed=[]
 for t in list(b.GetTracks()):
  if isinstance(t,p.PCB_VIA) and t.GetNetname()=='NFC_CS_N' and not t.IsLocked() and math.dist(xy(t.GetPosition()),(75.2363,48.6916))<.0002:
   # This via sits in a continuous F.Cu route; no other layer uses it.
   q=xy(t.GetPosition());touch=[x for x in b.GetTracks() if not isinstance(x,p.PCB_VIA) and x.GetNetname()=='NFC_CS_N' and (math.dist(xy(x.GetStart()),q)<.001 or math.dist(xy(x.GetEnd()),q)<.001)]
   assert len(touch)==2 and all(x.GetLayer()==p.F_Cu for x in touch)
   removed.append(t.m_Uuid.AsString());b.Remove(t);break
 retained_removed=[]
 if args.local_rework:
  pairs=[('ESP_EN',(53.,65.3),(53.3878,65.3)),('ESP_EN',(53.3878,65.3),(53.8576,64.8302)),('ESP_EN',(53.8576,64.8302),(53.8576,64.5)),('LED_VOLT_SENSE',(55.0298,64.1343),(52.3087,66.8554))]
  for net,a,z in pairs:
   found=[t for t in b.GetTracks() if not isinstance(t,p.PCB_VIA) and t.GetNetname()==net and not t.IsLocked() and ((math.dist(xy(t.GetStart()),a)<.0002 and math.dist(xy(t.GetEnd()),z)<.0002) or (math.dist(xy(t.GetStart()),z)<.0002 and math.dist(xy(t.GetEnd()),a)<.0002))]
   assert len(found)==1,(net,a,z)
   retained_removed.append(found[0]);removed.append(found[0].m_Uuid.AsString());b.Remove(found[0])
  addtrack(b,'INPUT_IMON_FILTERED',(54.6,64.9),(54.1,64.9),p.F_Cu)
  addtrack(b,'INPUT_IMON_FILTERED',(54.1,64.9),(53.975,65.025),p.F_Cu)
  addtrack(b,'INPUT_IMON_FILTERED',(53.975,65.025),(53.8,65.025),p.F_Cu)
  addvia(b,'INPUT_IMON_FILTERED',(53.8,65.025))
 jobs=[('MIC_SD',(44.2127,68.792,1),(76.8312,58.5359,1)),('MIC_LR',(45.55,74.125,0),(83.925,51.5,0)),('BOOT_N',(54.075,68.925,0),(63.4091,73.0,2)),('EFUSE_EN',(87.24,74.625,0),(83.875,77.85,0)),('INPUT_IMON_FILTERED',(54.6,64.9,0),(69.325,74.4,0))]
 if args.local_rework:
  jobs=[('LED_VOLT_SENSE',(55.0298,64.1343,2),(52.3087,66.8554,2)),('ESP_EN',(51.807,66.6477,0),(56.4631,62.2101,0))]+[j if j[0]!='INPUT_IMON_FILTERED' else ('INPUT_IMON_FILTERED',(53.8,65.025,1),j[2]) for j in jobs]
 results=[]
 for net,a,z in jobs:
  if args.only and net not in args.only.split(','):continue
  STEP,X0,Y0,NX,NY=(.025,52.,63.,801,521) if net=='INPUT_IMON_FILTERED' else (.1,40.,40.,601,501)
  print('Routing',net,flush=True);blocked,vb=masks(b,net);start=node(*a);end=node(*z)
  try:path,steps=astar(blocked,vb,start,end)
  except RuntimeError as exc:
   results.append(dict(net=net,failed=str(exc)));print(results[-1],flush=True);continue
  # Simplify grid steps into straight runs; vias only at permitted outside-pad nodes.
  anchors=[path[0]]
  for i in range(1,len(path)-1):
   d1=tuple(path[i][j]-path[i-1][j] for j in range(3));d2=tuple(path[i+1][j]-path[i][j] for j in range(3))
   if d1!=d2:anchors.append(path[i])
  anchors.append(path[-1]);addtrack(b,net,a[:2],point(anchors[0]),LAYERS[a[2]])
  for aa,zz in zip(anchors,anchors[1:]):
   if aa[2]!=zz[2]:addvia(b,net,point(aa))
   else:addtrack(b,net,point(aa),point(zz),LAYERS[aa[2]])
  addtrack(b,net,point(anchors[-1]),z[:2],LAYERS[z[2]])
  results.append(dict(net=net,nodes=len(path),search=steps,runs=len(anchors),vias=sum(aa[2]!=zz[2] for aa,zz in zip(anchors,anchors[1:]))));print(results[-1],flush=True)
 assert locked<={t.m_Uuid.AsString() for t in b.GetTracks() if t.IsLocked()}
 assert locked_geometry=={t.m_Uuid.AsString():(t.GetStart().x,t.GetStart().y,t.GetEnd().x,t.GetEnd().y,t.GetLayer(),t.GetWidth(p.F_Cu) if isinstance(t,p.PCB_VIA) else t.GetWidth()) for t in b.GetTracks() if t.IsLocked()}
 assert original_fps=={f.GetReference():(f.GetPosition().x,f.GetPosition().y,f.GetOrientationDegrees(),f.GetLayer()) for f in b.GetFootprints()}
 assert not any('failed' in result for result in results),'A route failed: no candidate saved'
 newvias=[]
 for t in b.GetTracks():
  if not isinstance(t,p.PCB_VIA) or t.m_Uuid.AsString() in original_ids:continue
  x,y=xy(t.GetPosition());closest=1e9
  for f in b.GetFootprints():
   for pad in f.Pads():
    if not pad.IsOnLayer(p.F_Paste):continue
    r=pad.GetBoundingBox();dx=max(mm(r.GetLeft())-x,x-mm(r.GetRight()),0);dy=max(mm(r.GetTop())-y,y-mm(r.GetBottom()),0)
    closest=min(closest,math.hypot(dx,dy)-mm(t.GetDrillValue())/2)
  assert closest>=0,(t.GetNetname(),x,y,'new hole overlaps paste')
  newvias.append(dict(net=t.GetNetname(),x=x,y=y,hole_to_paste_bbox_mm=closest))
 p.ZONE_FILLER(b).Fill(b.Zones());args.output.parent.mkdir(parents=True,exist_ok=True);p.SaveBoard(str(args.output),b)
 if (args.input.parent/'DragonV2.pretty').exists():
  shutil.copytree(args.input.parent/'DragonV2.pretty',args.output.parent/'DragonV2.pretty',dirs_exist_ok=True)
  shutil.copy2(args.input.parent/'fp-lib-table',args.output.parent/'fp-lib-table')
 for ext in ['.kicad_pro','.kicad_dru']:
  if args.input.with_suffix(ext).exists():shutil.copy2(args.input.with_suffix(ext),args.output.with_suffix(ext))
 args.output.with_suffix('.signal-finish.json').write_text(json.dumps(dict(routes=results,removed_item_UUIDs=removed,local_rework=args.local_rework,numpy_version=np.__version__,locked_preserved=len(locked),tracks_before=before,tracks_after=len(list(b.GetTracks())),new_vias_outside_paste=newvias,input_sha256=hashlib.sha256(args.input.read_bytes()).hexdigest(),unhandled=['EFUSE_PGOOD']),indent=2))
if __name__=='__main__':main()











