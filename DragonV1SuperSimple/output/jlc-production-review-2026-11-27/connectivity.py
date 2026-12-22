import sys,json,re,math,collections
from pathlib import Path
P=Path(__file__).resolve().parents[2];D=Path(__file__).parent
sys.path.insert(0,str(P.parent/'output/local/antenna-repair-2026-11-11/python'))
import pcbnew as pcb
from shapely import wkb
from shapely.geometry import box,Point
from gerbonara import GerberFile
from gerbonara.utils import MM
b=pcb.LoadBoard(str(P/'kicad/DragonV1SuperSimple.kicad_pcb'))
layers=[wkb.loads((D/(s+'.wkb')).read_bytes()) for s in ['tl','bl']]
result=[]
for col in range(5):
 for row in range(2):
  polygons=[]
  for layer,g in enumerate(layers):
   v=g.intersection(box(col*38.5+.05,row*40+5.05,(col+1)*38.5-.05,row*40+44.95))
   polygons.append(list(v.geoms) if hasattr(v,'geoms') else [v])
  parent={}
  def find(a):
   parent.setdefault(a,a)
   if parent[a]!=a:parent[a]=find(parent[a])
   return parent[a]
  def join(a,bb):parent[find(a)]=find(bb)
  def hit(pos,layer):
   p=Point(pcb.ToMM(pos.x)-85.05+col*38.5,105.55-pcb.ToMM(pos.y)+row*40)
   return [(layer,i) for i,g in enumerate(polygons[layer]) if g.covers(p)]
  for t in b.GetTracks():
   if isinstance(t,pcb.PCB_VIA):
    h=hit(t.GetPosition(),0)+hit(t.GetPosition(),1)
    for v in h[1:]:join(h[0],v)
  pads=[];missing=[]
  for f in b.GetFootprints():
   for p in f.Pads():
    if not p.GetNetname() or p.GetAttribute()==pcb.PAD_ATTRIB_NPTH:continue
    h=[]
    for l,ki in [(0,pcb.F_Cu),(1,pcb.B_Cu)]:
     if p.IsOnLayer(ki):h+=hit(p.GetPosition(),l)
    if not h:missing.append(f.GetReference()+'.'+p.GetNumber())
    for v in h[1:]:join(h[0],v)
    if h:pads.append((p.GetNetname(),h[0],f.GetReference()+'.'+p.GetNumber()))
  islandnets=collections.defaultdict(set);netislands=collections.defaultdict(set)
  for net,h,ref in pads:islandnets[find(h)].add(net);netislands[net].add(find(h))
  result.append({'col':col+1,'row_bottom_up':row+1,'missing_pad_centres':missing,'shorted_net_groups':[sorted(x) for x in islandnets.values() if len(x)>1],'split_nets':{k:len(v) for k,v in netislands.items() if len(v)>1},'ground_pad_count':sum(n=='GND' for n,h,r in pads)})
print(json.dumps(result,indent=2));(D/'connectivity.json').write_text(json.dumps(result,indent=2))
# Compare original drill locations and slots with CAM drill primitives.
source=P/'manufacturing/assembly-reviewed-2026-11-12/gerbers/DragonV1SuperSimple.drl'
tools={};holes=[];tool=None
for line in source.read_text().splitlines():
 m=re.fullmatch(r'T(\d+)C([\d.]+)',line)
 if m:tools[m[1]]=float(m[2]);continue
 m=re.fullmatch(r'T(\d+)',line)
 if m:tool=m[1];continue
 m=re.fullmatch(r'X(-?[\d.]+)Y(-?[\d.]+)(?:G85X(-?[\d.]+)Y(-?[\d.]+))?',line)
 if m:
  a=list(m.groups());x,y=float(a[0])-85.05,float(a[1])+105.55
  holes.append((x,y,tools[tool],None if a[2] is None else (float(a[2])-85.05,float(a[3])+105.55)))
cam=[p for o in GerberFile.open(D/'extracted/3444939a_y11/ok/drl').objects for p in o.to_primitives(unit=MM)]
matches=[]
for x,y,d,end in holes:
 for i in range(5):
  for j in range(2):
   if end is None:
    near=[p for p in cam if hasattr(p,'r') and math.hypot(p.x-x-i*38.5,p.y-y-j*40)<.001]
    actual=near[0].r*2 if len(near)==1 else None
   else:
    near=[p for p in cam if type(p).__name__=='Line' and min(math.hypot(p.x1-x-i*38.5,p.y1-y-j*40)+math.hypot(p.x2-end[0]-i*38.5,p.y2-end[1]-j*40),math.hypot(p.x2-x-i*38.5,p.y2-y-j*40)+math.hypot(p.x1-end[0]-i*38.5,p.y1-end[1]-j*40))<.002]
    actual=near[0].width if len(near)==1 else None
   matches.append({'source_diameter':d,'cam_diameter':None if actual is None else round(actual,5),'slot':end is not None,'matches':len(near)})
summary={'source_holes_and_slots_per_board':len(holes),'matched_features':sum(m['matches']==1 for m in matches),'expected_features':len(matches),'diameter_map':list({(m['source_diameter'],m['cam_diameter'],m['slot']) for m in matches}),'unmatched':[m for m in matches if m['matches']!=1]}
(D/'drill-comparison.json').write_text(json.dumps(summary,indent=2));print(summary)
