"""Add ordinary ground stitching to routed candidates, using native shapes.

Only islands lacking a ground through-connection to In1 are considered.
No existing routing, pads, zones or placements are modified. Every new via
must fit the actual filled island, clear all foreign copper and all pad paste,
and avoid the manually defined high-current power polygons. Native DRC after
refill remains mandatory; this is candidate repair, not a release check.
"""
import argparse,json,math,shutil
from pathlib import Path
import pcbnew as pcb

ap=argparse.ArgumentParser();ap.add_argument('input',type=Path);ap.add_argument('output',type=Path)
ap.add_argument('--fine',action='store_true',help='Use 0.05mm search, retaining economy0.45/0.20mm via size')
a=ap.parse_args();b=pcb.LoadBoard(str(a.input));ground=b.FindNet('GND')
diameter=.45;foreign_margin=diameter/2+.2
layers=[pcb.F_Cu,pcb.In1_Cu,pcb.In2_Cu,pcb.B_Cu]
zones=[z for z in b.Zones() if not z.GetIsRuleArea() and z.GetNetname()=='GND']
gnd1=next(z.GetFilledPolysList(pcb.In1_Cu) for z in zones if z.IsOnLayer(pcb.In1_Cu))
through=[];obstacles=[];holes=[]
for f in b.GetFootprints():
    for p in f.Pads():
        if p.GetAttribute()==pcb.PAD_ATTRIB_PTH and p.GetNetname()=='GND':through.append(p.GetPosition())
        if p.GetDrillSize().x:holes.append(p.GetPosition())
        # Conservative pad exclusion keeps ordinary drills clear of ALL solder
        # lands, including same-net GND pads. No unfilled via-in-pad is added.
        margin=pcb.FromMM(.2 if p.GetNetname()=='GND' else foreign_margin)
        for layer in layers:
            if not p.IsOnLayer(layer):continue
            shape=p.GetEffectiveShape(layer);box=shape.BBox();box.Inflate(margin)
            obstacles.append((box,shape,margin))
for t in b.GetTracks():
    if isinstance(t,pcb.PCB_VIA):
        holes.append(t.GetPosition())
        if t.GetNetname()=='GND':through.append(t.GetPosition())
    if t.GetNetname()=='GND':continue
    for layer in layers:
        if not t.IsOnLayer(layer):continue
        shape=t.GetEffectiveShape(layer);box=shape.BBox();box.Inflate(pcb.FromMM(foreign_margin))
        obstacles.append((box,shape,pcb.FromMM(foreign_margin)))
power=[z for z in b.Zones() if not z.GetIsRuleArea() and z.GetNetname() not in ['GND','+3V3']]
keepouts=[z for z in b.Zones() if z.GetIsRuleArea() and z.GetDoNotAllowVias()]
ring=[(round(pcb.FromMM(diameter/2+.005)*math.cos(k*math.tau/24)),round(pcb.FromMM(diameter/2+.005)*math.sin(k*math.tau/24))) for k in range(24)]
def fits(poly,q,idx=-1):
    return poly.Contains(q,idx) and all(poly.Contains(pcb.VECTOR2I(q.x+x,q.y+y),idx) for x,y in ring)
def legal(q):
    if not fits(gnd1,q):return False
    if any((q.x-p.x)**2+(q.y-p.y)**2<pcb.FromMM(.55)**2 for p in holes):return False
    if any(box.Contains(q) and shape.Collide(q,margin) for box,shape,margin in obstacles):return False
    if any(z.Outline().Contains(q) for z in keepouts):return False
    if any(z.Outline().Contains(q) for z in power):return False
    return True
added=[];unresolved=[]
for z in zones:
    layer=z.GetLayer()
    if layer==pcb.In1_Cu:continue
    poly=z.GetFilledPolysList(layer)
    for i in range(poly.OutlineCount()):
        if any(poly.Contains(p,i) and gnd1.Contains(p) for p in through):continue
        box=poly.COutline(i).BBox();x0,y0=box.GetLeft(),box.GetTop();x1,y1=box.GetRight(),box.GetBottom()
        step=pcb.FromMM(.05 if a.fine else .25);cx=(x0+x1)//2;cy=(y0+y1)//2
        candidates=[pcb.VECTOR2I(x,y) for x in range(x0,x1+1,step) for y in range(y0,y1+1,step)]
        candidates.sort(key=lambda q:(q.x-cx)**2+(q.y-cy)**2)
        for q in candidates:
            if not fits(poly,q,i) or not legal(q):continue
            v=pcb.PCB_VIA(b);v.SetPosition(q);v.SetWidth(pcb.FromMM(diameter));v.SetDrill(pcb.FromMM(.2))
            v.SetViaType(pcb.VIATYPE_THROUGH);v.SetLayerPair(pcb.F_Cu,pcb.B_Cu);v.SetNet(ground);b.Add(v)
            through.append(q);holes.append(q);added.append([pcb.ToMM(q.x),pcb.ToMM(q.y),b.GetLayerName(layer)]);break
        else:unresolved.append([b.GetLayerName(layer),i,[pcb.ToMM(x) for x in [x0,y0,x1,y1]]])
pcb.ZONE_FILLER(b).Fill(b.Zones());pcb.SaveBoard(str(a.output),b)
for suffix in ['.kicad_pro','.kicad_dru']:
    src=a.input.with_suffix(suffix)
    if src.exists():shutil.copy2(src,a.output.with_suffix(suffix))
report={'added_ordinary_ground_vias':added,'islands_without_legal_site':unresolved,
        'requires_native_DRC':True,'existing_geometry_modified':False}
a.output.with_suffix('.stitch.json').write_text(json.dumps(report,indent=2))
print(json.dumps({'added':len(added),'islands_without_site':len(unresolved)}))
