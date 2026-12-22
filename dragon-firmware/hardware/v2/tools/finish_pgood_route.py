"""Finish U9 PGOOD and repair its two interfering unlocked signal escapes.

Run with KiCad's Python: finish_pgood_route.py INPUT OUTPUT. The constrained
grid search uses native copper shapes, 0.20 mm clearance, 0.15 mm tracks and
0.45/0.20 mm ordinary through vias, with two explicitly declared 0.40/0.20 mm
vias. Replaces only the enumerated unlocked POWER_ALERT_N/EFUSE_EN items;
preserves all locked/manual geometry. Native DRC remains authoritative.
"""
from pathlib import Path
import argparse, heapq, json, math, shutil
import pcbnew as p

ap=argparse.ArgumentParser()
ap.add_argument('input',type=Path);ap.add_argument('output',type=Path)
args=ap.parse_args();b=p.LoadBoard(str(args.input.resolve()))
fps={f.GetReference():f for f in b.GetFootprints()}
layers=[p.F_Cu,p.In2_Cu,p.B_Cu];step=.1;clear=p.FromMM(.201)
def v(q):return p.VECTOR2I(p.FromMM(q[0]),p.FromMM(q[1]))
def xy(q):return (p.ToMM(q.x),p.ToMM(q.y))
def pad(ref,n,net):
    q=next(x for x in fps[ref].Pads() if x.GetNumber()==str(n))
    assert q.GetNetname()==net,(ref,n,net,q.GetNetname())
    return xy(q.GetPosition())

before={x.m_Uuid.AsString():(x.GetStart().x,x.GetStart().y,x.GetEnd().x,x.GetEnd().y,x.GetLayer(),x.GetNetname(),x.GetWidth(p.F_Cu) if isinstance(x,p.PCB_VIA) else x.GetWidth()) for x in b.GetTracks()}
def fixed_geometry():
    fp={f.GetReference():(f.GetPosition().x,f.GetPosition().y,f.GetOrientationDegrees(),f.GetLayer())for f in b.GetFootprints()}
    zones=[]
    for z in b.Zones():
        outlines=[]
        for k in range(z.Outline().OutlineCount()):
            c=z.Outline().COutline(k);outlines.append([(c.CPoint(i).x,c.CPoint(i).y)for i in range(c.PointCount())])
        zones.append((z.m_Uuid.AsString(),z.GetNetname(),z.GetLayerSet().FmtBin(),outlines,z.GetIsRuleArea(),z.GetDoNotAllowTracks(),z.GetDoNotAllowVias(),z.GetDoNotAllowZoneFills()))
    return fp,zones
fixed_before=fixed_geometry()
added=[]
def track(net,a,z,layer):
    if math.dist(a,z)<1e-7:return
    t=p.PCB_TRACK(b);t.SetNet(b.FindNet(net));t.SetStart(v(a));t.SetEnd(v(z));t.SetWidth(p.FromMM(.15));t.SetLayer(layer);b.Add(t);added.append(t)
def via(net,q,diameter=.45):
    t=p.PCB_VIA(b);t.SetNet(b.FindNet(net));t.SetPosition(v(q));t.SetWidth(p.FromMM(diameter));t.SetDrill(p.FromMM(.2));t.SetViaType(p.VIATYPE_THROUGH);t.SetLayerPair(p.F_Cu,p.B_Cu);b.Add(t);added.append(t)

def obstacles(net):
    bins={l:{}for l in layers};allpads=[];via_permitted=set()
    def add(shape,layer):
        box=shape.BBox();lo=xy(box.GetOrigin());hi=xy(box.GetEnd())
        for ix in range(math.floor(lo[0]-.5),math.ceil(hi[0]+.5)+1):
            for iy in range(math.floor(lo[1]-.5),math.ceil(hi[1]+.5)+1):bins[layer].setdefault((ix,iy),[]).append(shape)
    for f in b.GetFootprints():
        for q in f.Pads():
            # Even same-net pads are excluded from ordinary via sites.
            allpads.append(q.GetEffectiveShape(p.F_Cu))
            if q.GetNetname()==net:continue
            for l in layers:
                if q.IsOnLayer(l):add(q.GetEffectiveShape(l),l)
    for t in b.GetTracks():
        if t.GetNetname()==net:continue
        for l in layers:
            if t.IsOnLayer(l):add(t.GetEffectiveShape(l),l)
    for z in b.Zones():
        # Ground planes clear added signals during refill; manual non-GND
        # power copper and every routing keepout remain obstacles.
        if not z.GetIsRuleArea() and (z.GetNetname() in ['',net,'GND','+3V3']):continue
        for l in layers:
            if not z.IsOnLayer(l):continue
            if z.GetIsRuleArea() and not(z.GetDoNotAllowTracks() or z.GetDoNotAllowVias()):continue
            shape=z.Outline();add(shape,l)
            if z.GetIsRuleArea() and not z.GetDoNotAllowVias():via_permitted.add(id(shape))
    return bins,allpads,via_permitted

def route(net,a,al,z,zl):
    bins,pads,via_permitted=obstacles(net);cache={};vcache={}
    def shapeok(shape,layer,a,z,isvia=False):
        candidates={id(s):s for ix in range(math.floor(min(a[0],z[0])-.5),math.ceil(max(a[0],z[0])+.5)+1)for iy in range(math.floor(min(a[1],z[1])-.5),math.ceil(max(a[1],z[1])+.5)+1)for s in bins[layer].get((ix,iy),[])}
        return not any(p.SHAPE.Collide(shape,s,clear)for s in candidates.values()if not(isvia and id(s)in via_permitted))
    def edge(q,r,l):return shapeok(p.SHAPE_SEGMENT(v(q),v(r),p.FromMM(.15)),l,q,r)
    def pos(n):return(n[0]*step,n[1]*step)
    def free(n):
        if n not in cache:
            q=pos(n);cache[n]=shapeok(p.SHAPE_CIRCLE(v(q),p.FromMM(.075)),layers[n[2]],q,q)
        return cache[n]
    def viaok(n):
        k=n[:2]
        if k not in vcache:
            q=pos(n);s=p.SHAPE_CIRCLE(v(q),p.FromMM(.225))
            # Via copper clears other-net copper on all signal layers. Drill
            # holes stay >=0.05mm outside lands/paste (same-net copper may join).
            vcache[k]=all(shapeok(s,l,q,q,True)for l in layers)and not any(p.SHAPE.Collide(p.SHAPE_CIRCLE(v(q),p.FromMM(.1)),sh,p.FromMM(.05))for sh in pads)
        return vcache[k]
    starts=[];goals={}
    for point,l,dest in [(a,al,starts),(z,zl,goals)]:
        ix,iy=round(point[0]/step),round(point[1]/step)
        for dx in range(-5,6):
            for dy in range(-5,6):
                n=(ix+dx,iy+dy,layers.index(l))
                if free(n)and edge(point,pos(n),l):
                    if isinstance(dest,list):dest.append(n)
                    else:dest[n]=True
    if not starts or not goals:raise RuntimeError((net,'no endpoint escape',len(starts),len(goals)))
    gx,gy=z
    def heur(n):return math.hypot(n[0]*step-gx,n[1]*step-gy)+(0 if layers[n[2]]==zl else .6)
    heap=[];cost={};parent={}
    for n in starts:cost[n]=math.dist(a,pos(n));heapq.heappush(heap,(cost[n]+1.8*heur(n),cost[n],n));parent[n]=None
    found=None;visits=0
    while heap:
        _,g,n=heapq.heappop(heap)
        if cost.get(n)!=g:continue
        if n in goals:found=n;break
        visits+=1
        if visits>600000:raise RuntimeError((net,'search limit'))
        for dx,dy in [(1,0),(-1,0),(0,1),(0,-1),(1,1),(1,-1),(-1,1),(-1,-1)]:
            nxt=(n[0]+dx,n[1]+dy,n[2]);q=pos(nxt)
            if not(40.7<q[0]<99.3 and 46.7<q[1]<89.3)or not free(nxt):continue
            if not edge(pos(n),q,layers[n[2]]):continue
            ng=g+step*math.hypot(dx,dy)
            if ng<cost.get(nxt,1e9):cost[nxt]=ng;parent[nxt]=n;heapq.heappush(heap,(ng+1.8*heur(nxt),ng,nxt))
        if viaok(n):
            for li in range(3):
                if li==n[2]:continue
                nxt=(n[0],n[1],li);ng=g+1.5
                if ng<cost.get(nxt,1e9):cost[nxt]=ng;parent[nxt]=n;heapq.heappush(heap,(ng+1.8*heur(nxt),ng,nxt))
    if found is None:
        print('Unresolved',net,'searched',visits,flush=True)
        return False
    nodes=[];n=found
    while n is not None:nodes.append(n);n=parent[n]
    nodes.reverse();track(net,a,pos(nodes[0]),al)
    # Coalesce collinear grid segments while preserving collision-checked path.
    run=nodes[0];prev=nodes[0];direction=None
    for cur in nodes[1:]:
        if cur[2]!=prev[2]:
            track(net,pos(run),pos(prev),layers[prev[2]]);via(net,pos(prev));run=cur;direction=None
        else:
            d=(cur[0]-prev[0],cur[1]-prev[1])
            if direction is not None and d!=direction:track(net,pos(run),pos(prev),layers[prev[2]]);run=prev
            direction=d
        prev=cur
    track(net,pos(run),pos(prev),layers[prev[2]]);track(net,pos(prev),z,zl)
    print(net,'search nodes',visits,'path nodes',len(nodes),flush=True)

removed_ids={'3b7c4259-b835-4b92-8b7e-ca6f328050b0','621fcb95-cf30-49d3-9c5b-0a165adb32f6','4bafd578-d622-459e-8618-903fc52cb0f2','852cbf33-7d9c-4cf8-a7a3-c68c5a6dd8fd','e2a50e57-01fe-41c4-86dd-4e6d96f81a01'}
removed_ids.add('2c7a5287-eaa3-4156-9e96-de367f50d9ab')
removed_ids.update(['46f98d56-2d87-4400-8d35-38261ab63eec','08219134-57f6-4f31-b2a5-8f34572333c2','c0a4dc71-cb27-4f79-8987-15c65e994be3'])
removed=[];retained_removed=[];removed_geometry=[]
for t in list(b.GetTracks()):
    if t.m_Uuid.AsString()not in removed_ids:continue
    assert t.GetNetname()in ['POWER_ALERT_N','EFUSE_EN'] and not t.IsLocked()
    removed.append(t.m_Uuid.AsString())
    removed_geometry.append({'uuid':t.m_Uuid.AsString(),'net':t.GetNetname(),'layer':t.GetLayerName(),'start':xy(t.GetStart()),'end':xy(t.GetEnd()),'is_via':isinstance(t,p.PCB_VIA),'locked':t.IsLocked()})
    retained_removed.append(t);b.Remove(t)
assert set(removed)==removed_ids
en=[(84.6,74.6),(85.2,74.6),(85.2,76.8),(84.9,77.1),(84.1,77.1),(84,77.2)]
for a,z in zip(en,en[1:]):track('EFUSE_EN',a,z,p.B_Cu)
via('EFUSE_EN',en[-1]);track('EFUSE_EN',en[-1],(83.9,77.8),p.F_Cu)
pg=[pad('U9',3,'EFUSE_PGOOD'),(86.275,75.525),(86.275,77.05),(84.7,77.05),(84.7,76.25)]
for a,z in zip(pg,pg[1:]):track('EFUSE_PGOOD',a,z,p.F_Cu)
via('EFUSE_PGOOD',pg[-1],.4)
route('EFUSE_PGOOD',pg[-1],p.B_Cu,(80.9763,76.9109),p.B_Cu)
pa=[pad('U9',4,'POWER_ALERT_N'),(87.15,76.25)]
track('POWER_ALERT_N',*pa,p.F_Cu);via('POWER_ALERT_N',pa[-1],.4)
route('POWER_ALERT_N',pa[-1],p.In2_Cu,(84.2882,75.45),p.F_Cu)
after={x.m_Uuid.AsString():(x.GetStart().x,x.GetStart().y,x.GetEnd().x,x.GetEnd().y,x.GetLayer(),x.GetNetname(),x.GetWidth(p.F_Cu) if isinstance(x,p.PCB_VIA) else x.GetWidth())for x in b.GetTracks()}
assert all(after[k]==q for k,q in before.items()if k not in removed_ids)
assert fixed_geometry()==fixed_before
paste_checks=[]
for t in added:
    if not isinstance(t,p.PCB_VIA):continue
    hole=p.SHAPE_CIRCLE(t.GetPosition(),t.GetDrillValue()//2)
    overlaps=[(f.GetReference(),q.GetNumber())for f in b.GetFootprints()for q in f.Pads()if q.IsOnLayer(p.F_Paste) and p.SHAPE.Collide(hole,q.GetEffectiveShape(p.F_Cu),p.FromMM(.05))]
    assert not overlaps,('Ordinary via drill near solder land',xy(t.GetPosition()),overlaps)
    paste_checks.append({'net':t.GetNetname(),'xy':xy(t.GetPosition()),'diameter_mm':p.ToMM(t.GetWidth(p.F_Cu)),'drill_mm':p.ToMM(t.GetDrillValue()),'outside_solder_lands_by_mm':.05})
p.ZONE_FILLER(b).Fill(b.Zones())
args.output.parent.mkdir(parents=True,exist_ok=True)
for suffix in ['.kicad_pro','.kicad_dru']:
    src=args.input.with_suffix(suffix);dst=args.output.with_suffix(suffix)
    if src.exists() and src.resolve()!=dst.resolve():shutil.copy2(src,dst)
p.SaveBoard(str(args.output),b)
args.output.with_suffix('.pgood-routes.json').write_text(json.dumps({'removed_unlocked_original_items':removed_geometry,'original_track_via_count':len(before),'added_track_via_count':len(added),'all_other_original_geometry_preserved':True,'all_original_locked_geometry_preserved':True,'placements_zones_rules_preserved':True,'ordinary_via_paste_checks':paste_checks,'added_item_uuids':[t.m_Uuid.AsString()for t in added],'input':str(args.input),'output':str(args.output)},indent=2))
print('Saved',args.output)

