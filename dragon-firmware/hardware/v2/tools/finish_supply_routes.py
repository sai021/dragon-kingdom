"""Candidate-only, collision-aware completion of three A0-12 supply branches.

Run with KiCad's Python. Requires Pillow, not numpy. Existing objects are never
edited or removed. Native KiCad DRC decides acceptance of each added route;
the raster search is only a conservative path proposal, not a DRC substitute.
"""
from pathlib import Path
from array import array
import argparse, collections, heapq, itertools, json, math, shutil, subprocess, time
import pcbnew as p
from PIL import Image, ImageDraw

NETS = ('+3V3', 'VBUS_FUSED', 'VIN_PD')
LAYERS = (p.F_Cu, p.In2_Cu, p.B_Cu)
ALL_CU = (p.F_Cu, p.In1_Cu, p.In2_Cu, p.B_Cu)
ROOT = Path(__file__).resolve().parents[4]


def mm(n): return p.ToMM(n)
def v(x, y): return p.VECTOR2I(p.FromMM(x), p.FromMM(y))
def uid(o): return o.m_Uuid.AsString()


def track_snapshot(board):
    return {uid(t): (t.GetClass(), t.GetNetname(), t.GetStart().x, t.GetStart().y,
                    t.GetEnd().x, t.GetEnd().y, t.GetLayer(),
                    t.GetWidth(p.F_Cu) if isinstance(t, p.PCB_VIA) else t.GetWidth(),
                    t.GetDrillValue() if isinstance(t, p.PCB_VIA) else None,
                    t.IsLocked(),
                    (t.GetPrimaryDrillFilledFlag(),t.GetPrimaryDrillCappedFlag(),
                     t.IsTented(p.F_Mask),t.IsTented(p.B_Mask))
                    if isinstance(t,p.PCB_VIA) else None) for t in board.GetTracks()}


def placement_snapshot(board):
    return {uid(f): (f.GetReference(), f.GetPosition().x, f.GetPosition().y,
                    f.GetOrientationDegrees(), f.GetLayer()) for f in board.GetFootprints()}


def zone_snapshot(board):
    result={}
    for z in board.Zones():
        poly=z.Outline()
        polygons=[]
        for i in range(poly.OutlineCount()):
            ring=poly.COutline(i)
            outer=tuple((ring.CPoint(j).x,ring.CPoint(j).y) for j in range(ring.PointCount()))
            holes=[]
            for k in range(poly.HoleCount(i)):
                ring=poly.CHole(i,k)
                holes.append(tuple((ring.CPoint(j).x,ring.CPoint(j).y) for j in range(ring.PointCount())))
            polygons.append((outer,tuple(holes)))
        result[uid(z)]=(z.GetNetname(),z.GetLayerSet().FmtBin(),tuple(polygons),
                        z.GetIsRuleArea(),z.GetDoNotAllowTracks(),z.GetDoNotAllowVias(),
                        z.GetDoNotAllowZoneFills(),z.GetAssignedPriority(),z.GetMinThickness(),
                        z.GetThermalReliefGap(),z.GetThermalReliefSpokeWidth())
    return result


def ordinary_via_pad_conflicts(board, original_ids):
    hits=[]
    pads=[q for f in board.GetFootprints() for q in f.Pads()]
    for via in board.GetTracks():
        if not isinstance(via,p.PCB_VIA) or uid(via) in original_ids:continue
        radius=via.GetWidth(p.F_Cu)//2
        for pad in pads:
            for layer in ALL_CU+(p.F_Paste,p.B_Paste):
                if pad.IsOnLayer(layer) and pad.GetEffectiveShape(layer).Collide(via.GetPosition(),radius):
                    hits.append([uid(via),pad.GetParentFootprint().GetReference(),pad.GetNumber(),board.GetLayerName(layer)])
    return hits


def protected_polygon_conflicts(board, original_ids):
    hits=[]
    for item in board.GetTracks():
        if uid(item) in original_ids:continue
        for zone in board.Zones():
            if zone.GetIsRuleArea() or zone.GetNetname() in ('GND','+3V3',item.GetNetname()):continue
            for layer in ALL_CU:
                if item.IsOnLayer(layer) and zone.IsOnLayer(layer):
                    # Raster polygons use5um ERROR_OUTSIDE chord tolerance.
                    # This verifies a conservative195um native separation.
                    if item.GetEffectiveShape(layer).Collide(zone.Outline(),p.FromMM(.195)):
                        hits.append([uid(item),item.GetNetname(),zone.GetNetname(),board.GetLayerName(layer)])
    return hits


def copy_support(src, dst):
    for suffix in ('.kicad_pro', '.kicad_dru'):
        q = src.with_suffix(suffix)
        if q.exists(): shutil.copy2(q, dst.with_suffix(suffix))
    table = src.parent / 'fp-lib-table'
    if table.exists() and src.parent != dst.parent:
        (dst.parent / 'fp-lib-table').write_text(
            table.read_text().replace('${KIPRJMOD}', src.parent.as_posix()), encoding='utf-8')


def run_drc(cli, board_path, report):
    proc = subprocess.run([str(cli), 'pcb', 'drc', '--format', 'json',
                           '--output', str(report), str(board_path)],
                          capture_output=True, text=True, timeout=90)
    if not report.exists(): raise RuntimeError(proc.stdout + proc.stderr)
    return json.loads(report.read_text())


def net_of_issue(issue):
    desc = ' '.join(i['description'] for i in issue.get('items', []))
    return next((n for n in NETS if '[' + n + ']' in desc), None)


def supply_counts(report):
    return collections.Counter(net_of_issue(i) for i in report.get('unconnected_items', [])
                               if net_of_issue(i))


def violations(report):
    return {(x['type'], tuple(sorted(i['uuid'] for i in x.get('items', []))))
            for x in report.get('violations', [])}


class Raster:
    """Inflated copper obstacles, ordinary-via sites, and exact endpoint tests."""
    def __init__(self, board, net, width, step, via_diameter, clearance_extra=0.0):
        self.board, self.net, self.width, self.step = board, net, width, step
        self.via_diameter = via_diameter
        self.clearance_extra = clearance_extra
        box = board.GetBoardEdgesBoundingBox()
        # Edge.Cuts stroke includes 0.075mm; use an additional conservative inset.
        self.x0, self.y0 = mm(box.GetLeft()), mm(box.GetTop())
        self.w = int(math.ceil(mm(box.GetWidth()) / step)) + 1
        self.h = int(math.ceil(mm(box.GetHeight()) / step)) + 1
        self.size = self.w * self.h
        self.block = [Image.new('1', (self.w, self.h)) for _ in LAYERS]
        self.via = Image.new('1', (self.w, self.h))
        self.existing_columns = Image.new('1', (self.w, self.h))
        self.exact_obstacles = [[] for _ in LAYERS]
        self.objects = {uid(t): t for t in board.GetTracks()}
        self.pads = [q for f in board.GetFootprints() for q in f.Pads()]
        self.objects.update((uid(q), q) for q in self.pads)
        self.objects.update((uid(z), z) for z in board.Zones())
        # ERROR_OUTSIDE polygonisation plus raster coverage already guards
        # the boundary. A second near-cell margin blocks physically legal
        # narrow corridors; native DRC remains the final collision authority.
        margin = width / 2 + .2 + step * .1 + clearance_extra
        vmargin = via_diameter / 2 + .2 + step * .1 + clearance_extra
        for q in self.pads:
            for k, layer in enumerate(LAYERS):
                if q.IsOnLayer(layer) and q.GetNetname() != net:
                    self.paint_item(self.block[k], q, layer, margin)
                    self.exact_obstacles[k].append(q)
                    if q.GetParentFootprint().GetReference() == 'J1' and q.GetNetname() == 'GND':
                        # The USB shield's existing two-spoke ground thermal
                        # needs more room than the bare electrical clearance.
                        self.paint_item(self.block[k],q,layer,width/2 + (1.2 if layer==p.F_Cu else .6) + step)
            # Ordinary vias are excluded from ALL pad lands, including same-net
            # pads. This is stricter than merely avoiding the paste aperture.
            for layer in ALL_CU:
                if q.IsOnLayer(layer):
                    m = via_diameter / 2 + (.025 if q.GetNetname() == net else .2) + step * .1
                    self.paint_item(self.via, q, layer, m)
            for layer in (p.F_Paste, p.B_Paste):
                if q.IsOnLayer(layer):
                    self.paint_item(self.via,q,layer,via_diameter/2 + .025 + step*.1)
            drill = q.GetDrillSize()
            if drill.x:
                radius = max(mm(drill.x), mm(drill.y)) / 2
                # KiCad treats NPTH boundaries as board edges. The JAE local
                # exception applies to its own pads, not new foreign tracks.
                edge = .5 if q.GetAttribute()==p.PAD_ATTRIB_NPTH else .25
                vr = via_diameter/2 if q.GetAttribute()==p.PAD_ATTRIB_NPTH else .15
                self.disc(self.via, q.GetPosition(), radius + edge + vr + step)
                for image in self.block:
                    self.disc(image, q.GetPosition(), radius + edge + width / 2 + step)
            if q.GetNetname() == net and q.GetAttribute() == p.PAD_ATTRIB_PTH:
                self.paint_item(self.existing_columns, q, p.F_Cu, -step * .5)
        for t in board.GetTracks():
            if t.GetNetname() == net:
                if isinstance(t, p.PCB_VIA):
                    self.disc(self.existing_columns, t.GetPosition(), mm(t.GetWidth(p.F_Cu)) / 2 - step)
            else:
                for k, layer in enumerate(LAYERS):
                    if t.IsOnLayer(layer):
                        self.paint_item(self.block[k], t, layer, margin)
                        self.exact_obstacles[k].append(t)
                for layer in ALL_CU:
                    if t.IsOnLayer(layer): self.paint_item(self.via, t, layer, vmargin)
            if isinstance(t, p.PCB_VIA):
                radius = mm(t.GetDrillValue()) / 2
                self.disc(self.via, t.GetPosition(), radius + .15 + .25 + step)
        for z in board.Zones():
            if z.GetIsRuleArea():
                # Preserve RF and USB reference areas, even if a particular
                # rule area only encodes a subset of the prohibition flags.
                for k, layer in enumerate(LAYERS):
                    if z.IsOnLayer(layer): self.paint_poly(self.block[k], z.Outline(), margin)
                if any(z.IsOnLayer(layer) for layer in ALL_CU):
                    self.paint_poly(self.via, z.Outline(), vmargin)
            elif z.GetNetname() not in ('GND', '+3V3', net):
                # Preserve manual RAW/LED/SW/VBUS power polygons, including
                # present thermal windows. GND and broad3V3 distribution fills
                # may clear/refill; their new islands are reported separately.
                for k, layer in enumerate(LAYERS):
                    if z.IsOnLayer(layer): self.paint_poly(self.block[k], z.Outline(), margin)
                self.paint_poly(self.via,z.Outline(),vmargin)
        # All layers get the same board-edge guard.
        for image, radius in [(x, width / 2 + .5 + step) for x in self.block] + [(self.via, via_diameter / 2 + .5 + step)]:
            d = ImageDraw.Draw(image); n = int(math.ceil(radius / step))
            d.rectangle((0, 0, self.w - 1, n), fill=1)
            d.rectangle((0, self.h - n - 1, self.w - 1, self.h - 1), fill=1)
            d.rectangle((0, 0, n, self.h - 1), fill=1)
            d.rectangle((self.w - n - 1, 0, self.w - 1, self.h - 1), fill=1)
        # Re-open fine-pitch same-net pad landings and immediate exit corridors
        # where polygon rasterisation inflated adjacent pads across legal 0.2mm gaps.
        edge_n = int(math.ceil((width / 2 + .5 + step) / step))
        clr = p.FromMM(width / 2 + .2)
        r_px = int(math.ceil(.55 / step))
        for q in self.pads:
            if q.GetNetname() != net: continue
            cx, cy = self.xy(q.GetPosition())
            for k, layer in enumerate(LAYERS):
                if not q.IsOnLayer(layer): continue
                local = [o.GetEffectiveShape(layer) for o in self.exact_obstacles[k]
                         if o.GetEffectiveShape(layer).Collide(q.GetPosition(), p.FromMM(1.8))]
                local.extend(z.Outline() for z in board.Zones()
                             if z.IsOnLayer(layer) and (z.GetIsRuleArea() or z.GetNetname() not in ('GND', '+3V3', net))
                             and z.Outline().Collide(q.GetPosition(), p.FromMM(1.8)))
                px = self.block[k].load()
                for y in range(max(edge_n + 1, int(cy) - r_px), min(self.h - edge_n - 1, int(cy) + r_px + 1)):
                    for x in range(max(edge_n + 1, int(cx) - r_px), min(self.w - edge_n - 1, int(cx) + r_px + 1)):
                        if px[x, y] and not any(s.Collide(self.world(x, y), clr) for s in local):
                            px[x, y] = 0
        # Image mode1 stores packed bytes; modeL gives a simple byte per cell.
        self.maps = [im.convert('L').tobytes() for im in self.block]
        self.vmap = self.via.convert('L').tobytes()
        self.cmap = self.existing_columns.convert('L').tobytes()

    def inflate_obstacles(self, items, extra_mm=0.06):
        margin = self.width / 2 + .2 + self.step * .1 + self.clearance_extra + extra_mm
        vmargin = self.via_diameter / 2 + .2 + self.step * .1 + self.clearance_extra + extra_mm
        for item in items:
            if isinstance(item, p.ZONE):
                for k, layer in enumerate(LAYERS):
                    if item.IsOnLayer(layer): self.paint_poly(self.block[k], item.Outline(), margin)
                self.paint_poly(self.via, item.Outline(), vmargin)
            else:
                for k, layer in enumerate(LAYERS):
                    if item.IsOnLayer(layer): self.paint_item(self.block[k], item, layer, margin)
                for layer in ALL_CU:
                    if item.IsOnLayer(layer): self.paint_item(self.via, item, layer, vmargin)
        self.maps = [im.convert('L').tobytes() for im in self.block]
        self.vmap = self.via.convert('L').tobytes()

    def xy(self, point): return ((mm(point.x) - self.x0) / self.step, (mm(point.y) - self.y0) / self.step)
    def world(self, x, y):
        # Integer grid avoids one-nanometre float truncation differences that
        # otherwise prevent merging straight steps into one native track.
        return p.VECTOR2I(p.FromMM(self.x0)+x*p.FromMM(self.step),
                         p.FromMM(self.y0)+y*p.FromMM(self.step))
    def disc(self, image, point, radius):
        if radius <= 0: return
        x, y = self.xy(point); r = radius / self.step
        ImageDraw.Draw(image).ellipse((x-r, y-r, x+r, y+r), fill=1)

    def paint_poly(self, image, poly, margin=0):
        q = p.SHAPE_POLY_SET(poly)
        if margin: q.Inflate(p.FromMM(margin), p.CORNER_STRATEGY_ROUND_ALL_CORNERS, p.FromMM(.005))
        d = ImageDraw.Draw(image)
        # Obstacles' holes are intentionally not reopened: conservative for
        # small pad apertures and explicitly protected power-zone windows.
        for i in range(q.OutlineCount()):
            c = q.COutline(i)
            points = [self.xy(c.CPoint(j)) for j in range(c.PointCount())]
            if len(points) >= 3: d.polygon(points, fill=1)

    def paint_item(self, image, item, layer, margin=0):
        poly = p.SHAPE_POLY_SET()
        item.TransformShapeToPolygon(poly, layer, p.FromMM(margin), p.FromMM(.005), p.ERROR_OUTSIDE)
        self.paint_poly(image, poly)

    def endpoints(self, item):
        # DRC identifies only the nearest pair of items, not every useful
        # landing site in those electrical components. Traverse native direct
        # pad/track connections, deliberately excluding ZONE objects because
        # one zone can have several disconnected filled islands.
        connection=self.board.GetConnectivity();pending=[item];component={uid(item):item}
        while pending:
            current=pending.pop()
            for other in list(connection.GetConnectedTracks(current))+list(connection.GetConnectedPads(current)):
                if other.GetNetname()==self.net and uid(other) not in component:
                    component[uid(other)]=other;pending.append(other)
        images = []
        for k, layer in enumerate(LAYERS):
            im = Image.new('1', (self.w, self.h))
            for member in component.values():
                if member.IsOnLayer(layer):
                    if isinstance(member, p.ZONE):self.paint_poly(im,member.GetFilledPolysList(layer))
                    else:self.paint_item(im,member,layer)
            images.append(im)
        result = []
        for k, im in enumerate(images):
            bounds = im.getbbox()
            if not bounds: continue
            pixels = im.load()
            for y in range(bounds[1], bounds[3]):
                for x in range(bounds[0], bounds[2]):
                    ix = y * self.w + x
                    if not pixels[x, y] or self.maps[k][ix]: continue
                    point = self.world(x, y)
                    inside=any((member.GetFilledPolysList(LAYERS[k]).Contains(point) if isinstance(member,p.ZONE)
                                else member.GetEffectiveShape(LAYERS[k]).Collide(point,0))
                               for member in component.values() if member.IsOnLayer(LAYERS[k]))
                    if inside: result.append(k*self.size+ix)
        return result

    def search(self, source, target, max_nodes=1800000):
        starts, goals = self.endpoints(source), self.endpoints(target)
        if not starts or not goals: return None, {'reason':'blocked endpoint', 'starts':len(starts), 'goals':len(goals)}
        swapped = len(starts) > len(goals)
        if swapped: starts, goals = goals, starts
        goal_set = set(goals)
        gx = [g % self.size % self.w for g in goals]; gy = [g % self.size // self.w for g in goals]
        xlo, xhi, ylo, yhi = min(gx), max(gx), min(gy), max(gy)
        # Admissible 2-D Chebyshev distance to the actual target copper, rather
        # than its often enormous bounding box. No numpy dependency.
        distance=array('H',[65535])*self.size
        for g in goals:distance[g%self.size]=0
        for y in range(self.h):
            for x in range(self.w):
                i=y*self.w+x;d=distance[i]
                if x:d=min(d,distance[i-1]+1)
                if y:
                    d=min(d,distance[i-self.w]+1)
                    if x:d=min(d,distance[i-self.w-1]+1)
                    if x+1<self.w:d=min(d,distance[i-self.w+1]+1)
                distance[i]=d
        for y in range(self.h-1,-1,-1):
            for x in range(self.w-1,-1,-1):
                i=y*self.w+x;d=distance[i]
                if x+1<self.w:d=min(d,distance[i+1]+1)
                if y+1<self.h:
                    d=min(d,distance[i+self.w]+1)
                    if x:d=min(d,distance[i+self.w-1]+1)
                    if x+1<self.w:d=min(d,distance[i+self.w+1]+1)
                distance[i]=d
        def heuristic(node):
            ix = node % self.size; x,y = ix % self.w, ix // self.w
            return max(distance[ix],math.hypot(max(xlo-x, 0, x-xhi), max(ylo-y, 0, y-yhi)))
        heap=[]; costs={}; parent={}; serial=itertools.count()
        for node in starts:
            costs[node]=0; heapq.heappush(heap,(heuristic(node),0,next(serial),node))
        closed=set(); directions=[(1,0,1),(-1,0,1),(0,1,1),(0,-1,1),(1,1,math.sqrt(2)),(1,-1,math.sqrt(2)),(-1,1,math.sqrt(2)),(-1,-1,math.sqrt(2))]
        while heap and len(closed)<max_nodes:
            _,cost,_,node=heapq.heappop(heap)
            if node in closed:continue
            if node in goal_set:
                path=[node]
                while node in parent:node=parent[node];path.append(node)
                return (path if swapped else path[::-1]),{'expanded':len(closed),'cost_mm':cost*self.step}
            closed.add(node);layer,ix=divmod(node,self.size);x,y=ix%self.w,ix//self.w
            neighbors=[]
            for dx,dy,d in directions:
                nx,ny=x+dx,y+dy
                if not(0<=nx<self.w and 0<=ny<self.h):continue
                j=ny*self.w+nx
                if self.maps[layer][j]:continue
                if dx and dy and (self.maps[layer][y*self.w+nx] or self.maps[layer][ny*self.w+x]):continue
                neighbors.append((layer*self.size+j,d*(1 if layer==0 else 1.04)))
            if self.cmap[ix] or not self.vmap[ix]:
                for k in range(len(LAYERS)):
                    if k!=layer and not self.maps[k][ix]:
                        neighbors.append((k*self.size+ix,.1 if self.cmap[ix] else 4/self.step))
            for nxt,extra in neighbors:
                nc=cost+extra
                if nc<costs.get(nxt,float('inf')):
                    costs[nxt]=nc;parent[nxt]=node
                    heapq.heappush(heap,(nc+heuristic(nxt),nc,next(serial),nxt))
        return None,{'reason':'no path or search limit','expanded':len(closed)}

    def add(self, path, via_drill):
        objects=[];vias=set();segments=[]
        for a,c in zip(path,path[1:]):
            la,ia=divmod(a,self.size);lc,ic=divmod(c,self.size)
            if la!=lc:
                if not self.cmap[ia]:vias.add(ia)
                continue
            start=self.world(ia%self.w,ia//self.w);end=self.world(ic%self.w,ic//self.w)
            delta=(end.x-start.x,end.y-start.y)
            # Merge only collinear steps on one layer.
            if segments and segments[-1][0]==la and segments[-1][2]==start and segments[-1][3]==delta:
                segments[-1]=(la,segments[-1][1],end,delta)
            else:segments.append((la,start,end,delta))
        for layer,start,end,_ in segments:
            t=p.PCB_TRACK(self.board);t.SetStart(start);t.SetEnd(end);t.SetWidth(p.FromMM(self.width));t.SetLayer(LAYERS[layer]);t.SetNet(self.board.FindNet(self.net));t.SetLocked(True);self.board.Add(t);objects.append(t)
        for ix in sorted(vias):
            t=p.PCB_VIA(self.board);t.SetPosition(self.world(ix%self.w,ix//self.w));t.SetWidth(p.FromMM(self.via_diameter));t.SetDrill(p.FromMM(via_drill));t.SetViaType(p.VIATYPE_THROUGH);t.SetLayerPair(p.F_Cu,p.B_Cu);t.SetNet(self.board.FindNet(self.net));t.SetLocked(True);self.board.Add(t);objects.append(t)
        return objects


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('input',type=Path);ap.add_argument('output',type=Path)
    ap.add_argument('--nets',nargs='+',choices=NETS,default=list(NETS))
    ap.add_argument('--cli',type=Path,default=ROOT/'.tools/KiCad/10.0/bin/kicad-cli.exe')
    ap.add_argument('--max-rounds',type=int,default=16)
    ap.add_argument('--minimum-supply-width',type=float,default=.5,
                    help='Minimum new VIN_PD/+3V3 width in mm (default0.5); VBUS divider branches may be narrower')
    a=ap.parse_args();a.input=a.input.resolve();a.output=a.output.resolve()
    if a.input==a.output:raise ValueError('Input and candidate output must differ')
    if a.output==Path(__file__).resolve().parents[1]/'kicad/Dragon-V2.kicad_pcb':
        raise ValueError('Candidate helper cannot overwrite the authoritative PCB')
    a.output.parent.mkdir(parents=True,exist_ok=True);copy_support(a.input,a.output)
    b=p.LoadBoard(str(a.input));original_tracks=track_snapshot(b);original_placements=placement_snapshot(b);original_zones=zone_snapshot(b)
    p.SaveBoard(str(a.output),b)
    report_path=a.output.with_suffix('.drc.json');report=run_drc(a.cli,a.output,report_path)
    baseline=report;history=[];failures=set();start_time=time.time()
    for round_no in range(a.max_rounds):
        edges=[x for x in report.get('unconnected_items',[]) if net_of_issue(x) in a.nets]
        edges.sort(key=lambda x:a.nets.index(net_of_issue(x)))
        if not edges:break
        objects={uid(t):t for t in b.GetTracks()}
        objects.update((uid(q),q) for f in b.GetFootprints() for q in f.Pads())
        objects.update((uid(z),z) for z in b.Zones())
        accepted=False
        for edge in edges:
            net=net_of_issue(edge);ids=tuple(x['uuid'] for x in edge['items'])
            if len(ids)!=2 or (net,ids) in failures:continue
            if any(i not in objects for i in ids):continue
            source,target=(objects[i] for i in ids)
            b.BuildConnectivity()
            print('SEARCH',net,ids,flush=True)
            for width,step,vd,drill in [(.5,.1,.6,.3),(.5,.05,.6,.3),(.3,.1,.6,.3),(.3,.05,.6,.3),(.2,.05,.45,.2),(.15,.05,.45,.2)]:
                if net in ('VIN_PD','+3V3') and width<a.minimum_supply_width:continue
                raster=Raster(b,net,width,step,vd);path,search=raster.search(source,target)
                print('ATTEMPT',net,width,search,flush=True)
                if path is None:continue
                added=raster.add(path,drill)
                p.ZONE_FILLER(b).Fill(b.Zones());p.SaveBoard(str(a.output),b)
                candidate=run_drc(a.cli,a.output,report_path)
                before,after=supply_counts(report),supply_counts(candidate)
                new_violations=violations(candidate)-violations(report)
                # New ordinary vias must not become dangling. Connectivity
                # changes in unrelated fill islands are recorded separately.
                foreign_before=collections.Counter(net_of_issue(x) or '|'.join(y['description'].split('[')[-1].split(']')[0] for y in x['items']) for x in report.get('unconnected_items',[]) if net_of_issue(x)!=net)
                foreign_after=collections.Counter(net_of_issue(x) or '|'.join(y['description'].split('[')[-1].split(']')[0] for y in x['items']) for x in candidate.get('unconnected_items',[]) if net_of_issue(x)!=net)
                # Integration owner repairs newly split ground fill islands.
                # Keep supply progress with unchanged geometric DRC and record
                # every unrelated connectivity change for that later pass.
                keep=after[net]<before[net] and not new_violations
                segment_data=[{'layer':b.GetLayerName(t.GetLayer()),'start':[mm(t.GetStart().x),mm(t.GetStart().y)],'end':[mm(t.GetEnd().x),mm(t.GetEnd().y)],'length_mm':mm(t.GetLength())} for t in added if not isinstance(t,p.PCB_VIA)]
                via_data=[[mm(t.GetPosition().x),mm(t.GetPosition().y)] for t in added if isinstance(t,p.PCB_VIA)]
                event={'net':net,'width':width,'via_diameter':vd,'via_drill':drill,'search':search,'accepted':keep,'source_items':edge['items'],'segments':segment_data,'actual_track_length_mm':sum(x['length_mm'] for x in segment_data),'via_positions':via_data,'before':dict(before),'after':dict(after),'new_violations':list(new_violations),'other_unconnected_before':dict(foreign_before),'other_unconnected_after':dict(foreign_after),'added_uuids':[uid(x) for x in added]}
                history.append(event)
                if keep:
                    report=candidate;accepted=True;print('ACCEPT',net,dict(after),flush=True);break
                for item in added:b.Remove(item)
                p.ZONE_FILLER(b).Fill(b.Zones());p.SaveBoard(str(a.output),b)
                print('ROLLBACK',net,'violations',new_violations,'counts',dict(after),flush=True)
            if accepted:break
            failures.add((net,ids))
        if not accepted:break
    p.ZONE_FILLER(b).Fill(b.Zones());p.SaveBoard(str(a.output),b)
    final=run_drc(a.cli,a.output,report_path)
    now=track_snapshot(b)
    assert all(now.get(k)==v for k,v in original_tracks.items()),'Existing copper was modified'
    assert placement_snapshot(b)==original_placements,'Placement was modified'
    assert zone_snapshot(b)==original_zones,'Zone definitions were modified'
    assert not(violations(final)-violations(baseline)),'New native DRC violation'
    conflicts=ordinary_via_pad_conflicts(b,original_tracks)
    assert not conflicts,('Ordinary via overlaps pad/paste',conflicts)
    protected_conflicts=protected_polygon_conflicts(b,original_tracks)
    assert not protected_conflicts,('Route cuts protected power polygon',protected_conflicts)
    assert all(t.GetNetname() in a.nets for t in b.GetTracks() if uid(t) not in original_tracks)
    assert all(isinstance(t,p.PCB_VIA) or t.GetLayer()!=p.In1_Cu for t in b.GetTracks() if uid(t) not in original_tracks)
    result={'input':str(a.input),'output':str(a.output),'allowed_nets':a.nets,'minimum_supply_width_mm':a.minimum_supply_width,'initial_supply_unconnected':dict(supply_counts(baseline)),'final_supply_unconnected':dict(supply_counts(final)),'original_copper_preserved':True,'placements_preserved':True,'zone_definitions_preserved':True,'new_via_pad_paste_conflicts':conflicts,'protected_manual_polygon_intrusions':protected_conflicts,'added_objects':len(now)-len(original_tracks),'history':history,'elapsed_seconds':round(time.time()-start_time,2)}
    a.output.with_suffix('.supply.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k!='history'}),flush=True)


if __name__=='__main__':main()
