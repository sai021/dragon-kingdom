import sys,json,hashlib,collections,math
from pathlib import Path
P=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(P.parent/'output/local/antenna-repair-2026-11-11/python'))
sys.path.insert(0,str(P/'tools'))
from verify_antenna_gerbers import shape as base_shape
from gerbonara import GerberFile,ExcellonFile
from gerbonara.utils import MM
from shapely.geometry import box,Polygon,Point,LineString
from shapely.ops import unary_union
from shapely.affinity import translate
from shapely import wkb
from PIL import Image,ImageDraw
D=Path(__file__).parent; S=P/'manufacturing/assembly-reviewed-2026-11-12/gerbers';F=D/'extracted/3444939a_y11';report={}
def shape(p):
 if type(p).__name__!='Arc':return base_shape(p)
 a=math.atan2(p.y1-p.cy,p.x1-p.cx);b=math.atan2(p.y2-p.cy,p.x2-p.cx);s=(b-a)%(2*math.pi)
 if p.clockwise:s=-((a-b)%(2*math.pi))
 radius=math.hypot(p.x1-p.cx,p.y1-p.cy);n=max(8,math.ceil(abs(s)/.005))
 return LineString([(p.cx+radius*math.cos(a+s*i/n),p.cy+radius*math.sin(a+s*i/n)) for i in range(n+1)]).buffer(p.width/2,quad_segs=64)
report['source_hash_comparison']={p.name:hashlib.sha256(p.read_bytes()).hexdigest()==hashlib.sha256((F/'yg'/p.name).read_bytes()).hexdigest() for p in S.iterdir()}
def geom(path):
 cache=D/(path.name+'.wkb')
 if cache.exists():return wkb.loads(cache.read_bytes())
 g=GerberFile.open(path); result=Polygon();pending=[];pol=True
 for o in g.objects:
  for p in o.to_primitives(unit=MM):
   if p.polarity_dark!=pol:
    u=unary_union(pending);result=result.union(u) if pol else result.difference(u);pending=[];pol=p.polarity_dark
   pending.append(shape(p))
 if pending:
  u=unary_union(pending);result=result.union(u) if pol else result.difference(u)
 cache.write_bytes(wkb.dumps(result));return result
def paint(g,name,bounds,rects=[]):
 x0,y0,x1,y1=bounds;scale=min(2200/(x1-x0),1300/(y1-y0));im=Image.new('RGB',(int((x1-x0)*scale)+60,int((y1-y0)*scale)+60),'#172530');d=ImageDraw.Draw(im)
 def coords(r):return [(30+(x-x0)*scale,30+(y1-y)*scale) for x,y in r.coords]
 def draw(a):
  if a.geom_type=='Polygon':
   d.polygon(coords(a.exterior),fill='#d6a05c')
   for r in a.interiors:d.polygon(coords(r),fill='#172530')
  elif hasattr(a,'geoms'):
   for a1 in a.geoms:draw(a1)
 draw(g)
 for r in rects:d.line(coords(r.exterior),fill='#ffee00',width=2)
 d.text((15,8),name+' | yellow = antenna boundary',fill='white');im.save(D/(name+'.png'))
rects=[box(10.25+38.5*i,18.35+40*j,22.89+38.5*i,26.95+40*j) for i in range(5) for j in range(2)]
for dst,src in [('tl','DragonV1SuperSimple-F_Cu.gtl'),('bl','DragonV1SuperSimple-B_Cu.gbl'),('ts','DragonV1SuperSimple-F_Mask.gts'),('bs','DragonV1SuperSimple-B_Mask.gbs')]:
 print('Parsing',dst,flush=True); prod=geom(F/'ok'/dst);original=geom(S/src);cases=[]
 for i in range(5):
  for j in range(2):
   b=box(38.5*i+.05,5+40*j+.05,38.5*(i+1)-.05,45+40*j-.05)
   expected=translate(original,xoff=-85.05+38.5*i,yoff=105.55+40*j).intersection(b);actual=prod.intersection(b)
   cases.append({'col':i+1,'row_bottom_up':j+1,'symmetric_difference_mm2':expected.symmetric_difference(actual).area,'missing_beyond_2um_mm2':expected.difference(actual.buffer(.002)).area,'added_beyond_2um_mm2':actual.difference(expected.buffer(.002)).area,'missing_beyond_25um_mm2':expected.difference(actual.buffer(.025)).area,'added_beyond_25um_mm2':actual.difference(expected.buffer(.025)).area})
 report[dst]={'bounds':prod.bounds,'boards':cases}
 if dst in ['tl','bl']:
  report[dst]['antenna']=[{'intersects':prod.intersects(r),'area_mm2':prod.intersection(r).area,'clearance_mm':prod.distance(r)} for r in rects]
  paint(prod,dst+'-panel',(-1,-1,194,91),rects)
  paint(prod.intersection(box(0,5,38.5,45)),dst+'-board',(0,5,38.5,45),[rects[0]])
 (D/'results.json').write_text(json.dumps(report,indent=2))
 print(dst, cases[0],flush=True)
dr=GerberFile.open(F/'ok/drl')
drills=[]
for o in dr.objects:
 for p in o.to_primitives(unit=MM):
  if hasattr(p,'r'):drills.append((p.x,p.y,p.r*2))
report['production_drill_diameters']=dict(collections.Counter(round(d,4) for x,y,d in drills))
report['production_first_board_drills']=[(x,y,d) for x,y,d in drills if 0<x<38.5 and 5<y<45]
(D/'results.json').write_text(json.dumps(report,indent=2))
print('DONE',report['production_drill_diameters'],flush=True)
