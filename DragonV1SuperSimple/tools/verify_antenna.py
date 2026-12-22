"""Independent Shapely geometry check of complete saved KiCad copper contours.

Run with KiCad Python; add the ignored local shapely/Pillow runtime to sys.path
before running this file (KiCad's isolated Python ignores PYTHONPATH).
No centre-point sampling is used.
"""
from pathlib import Path
import json, math
import pcbnew as pcb
from shapely.geometry import Polygon, LineString, Point, box
from shapely import make_valid
from shapely.ops import unary_union
from PIL import Image, ImageDraw

P = Path(__file__).resolve().parents[1]
FILE = P/'kicad/DragonV1SuperSimple.kicad_pcb'
RECT = box(95.30,78.60,107.94,87.20)

def xy(v):
    return (pcb.ToMM(v.x), pcb.ToMM(v.y))

def chain(c):
    return [xy(c.CPoint(j)) for j in range(c.PointCount())]

def polygons(poly):
    result = []
    for i in range(poly.OutlineCount()):
        g = Polygon(chain(poly.COutline(i)), [chain(poly.CHole(i,j)) for j in range(poly.HoleCount(i))])
        # KiCad fractures filled holes into contours with doubled slit edges.
        # GEOS make_valid resolves these zero-area bridges into polygon rings.
        if not g.is_valid:
            g = make_valid(g)
        def collect(shape):
            if shape.geom_type == 'Polygon':
                result.append(shape)
            elif hasattr(shape, 'geoms'):
                for item in shape.geoms:
                    collect(item)
        collect(g)
    return result

def inspect(b, label, render=False):
    rules = [z for z in b.Zones() if z.GetIsRuleArea()]
    assert len(rules) == 1
    rule = rules[0]
    assert set(rule.GetLayerSet().Seq()) == {pcb.F_Cu, pcb.B_Cu}
    assert rule.GetDoNotAllowTracks() and rule.GetDoNotAllowVias() and rule.GetDoNotAllowZoneFills()
    assert polygons(rule.Outline())[0].equals(RECT)
    result = {'state':label,'rule_area_exact_rectangle_both_layers':True,'layers':[]}
    for layer in (pcb.F_Cu,pcb.B_Cu):
        fills, tracks, pads = [], [], []
        edge_gaps = []
        for z in b.Zones():
            if z.GetIsRuleArea() or not z.IsOnLayer(layer):
                continue
            assert z.GetNetname() == 'GND'
            assert Polygon(chain(z.Outline().COutline(0))).equals(box(85.05,60.55,123.55,100.55))
            assert z.Outline().HoleCount(0) == 1
            fills.extend(polygons(z.GetFilledPolysList(layer)))
        for t in b.GetTracks():
            if not t.IsOnLayer(layer):
                continue
            if isinstance(t,pcb.PCB_VIA):
                centre = Point(xy(t.GetPosition()))
                radius = pcb.ToMM(t.GetWidth(layer))/2
            else:
                centre = LineString([xy(t.GetStart()),xy(t.GetEnd())])
                radius = pcb.ToMM(t.GetWidth())/2
            # Exact Euclidean distance test for circular vias / capsule tracks,
            # including tangent contact with all rectangle edges and corners.
            gap = centre.distance(RECT) - radius
            assert gap > 1e-8, (t.m_Uuid.AsString(),gap)
            edge_gaps.append(gap)
            tracks.append(centre.buffer(radius,quad_segs=48))
        for f in b.GetFootprints():
            for pad in f.Pads():
                if pad.IsOnLayer(layer) and pad.GetAttribute() != pcb.PAD_ATTRIB_NPTH:
                    poly = pcb.SHAPE_POLY_SET()
                    pad.TransformShapeToPolygon(poly,layer,0,pcb.FromMM(.001),pcb.ERROR_OUTSIDE)
                    pads.extend(polygons(poly))
        assert all(g.is_valid for g in fills + pads)
        assert not any(g.intersects(RECT) for g in fills + pads)
        row = {'layer':b.GetLayerName(layer),'filled_polygons':len(fills),
               'fill_intersection_area_mm2':sum(g.intersection(RECT).area for g in fills),
               'fill_edge_contact':any(g.intersects(RECT) for g in fills),
               'track_via_min_edge_gap_mm':min(edge_gaps),'pad_intersections':0}
        result['layers'].append(row)
        if render:
            render_copper(fills, tracks, pads, b.GetLayerName(layer))
    return result

def render_copper(fills, tracks, pads, name):
    scale = 28
    im = Image.new('RGB',(1160,1220),'#142029')
    draw = ImageDraw.Draw(im)
    def coords(ring):
        return [(40+(x-85.05)*scale,65+(y-60.55)*scale) for x,y in ring.coords]
    def paint(g,color):
        if g.geom_type == 'Polygon':
            draw.polygon(coords(g.exterior),fill=color)
            for h in g.interiors:
                draw.polygon(coords(h),fill='#142029')
        elif hasattr(g,'geoms'):
            for s in g.geoms:
                paint(s,color)
    # Union first so holes cannot erase copper belonging to another island.
    paint(unary_union(fills),'#558d7c')
    paint(unary_union(tracks),'#ed886e' if name=='F.Cu' else '#699be6')
    paint(unary_union(pads),'#e6cf89')
    draw.line(coords(RECT.exterior),fill='#ffe15c',width=2)
    draw.line(coords(box(85.05,60.55,123.55,100.55).exterior),fill='white',width=2)
    draw.text((40,15),name+' complete saved copper (top-view coordinates)',fill='white')
    draw.text((40,35),'Yellow: exact antenna rectangle; CAD evidence only',fill='#ffe15c')
    im.save(P/'checks'/('antenna-repair-'+name.replace('.','')+'.png'))

def ground_connectivity(b):
    """Independent planar copper graph, bridged only by plated GND pads/vias."""
    shapes = {layer:[] for layer in (pcb.F_Cu,pcb.B_Cu)}
    bridges = []
    ground_pads = []
    for layer in shapes:
        for z in b.Zones():
            if not z.GetIsRuleArea() and z.IsOnLayer(layer) and z.GetNetname() == 'GND':
                shapes[layer].extend(polygons(z.GetFilledPolysList(layer)))
        for t in b.GetTracks():
            if t.GetNetname() != 'GND' or not t.IsOnLayer(layer):
                continue
            if isinstance(t,pcb.PCB_VIA):
                shapes[layer].append(Point(xy(t.GetPosition())).buffer(pcb.ToMM(t.GetWidth(layer))/2,quad_segs=48))
            else:
                shapes[layer].append(LineString([xy(t.GetStart()),xy(t.GetEnd())]).buffer(pcb.ToMM(t.GetWidth())/2,quad_segs=48))
        for f in b.GetFootprints():
            for pad in f.Pads():
                if pad.GetNetname() != 'GND' or not pad.IsOnLayer(layer):
                    continue
                poly = pcb.SHAPE_POLY_SET()
                pad.TransformShapeToPolygon(poly,layer,0,pcb.FromMM(.001),pcb.ERROR_OUTSIDE)
                shapes[layer].extend(polygons(poly))
    for t in b.GetTracks():
        if isinstance(t,pcb.PCB_VIA) and t.GetNetname() == 'GND':
            bridges.append(Point(xy(t.GetPosition())))
    for f in b.GetFootprints():
        for pad in f.Pads():
            if pad.GetNetname() != 'GND':
                continue
            ground_pads.append((f.GetReference()+'.'+pad.GetNumber(),Point(xy(pad.GetPosition())),pad))
            if pad.GetAttribute() == pcb.PAD_ATTRIB_PTH:
                bridges.append(Point(xy(pad.GetPosition())))
    nodes = []
    for layer, geometry in shapes.items():
        union = unary_union(geometry)
        nodes.extend((layer,g) for g in ([union] if union.geom_type=='Polygon' else union.geoms))
    parent = list(range(len(nodes)))
    def root(i):
        while parent[i] != i:
            i = parent[i]
        return i
    for bridge in bridges:
        touching = [i for i,(_,g) in enumerate(nodes) if g.distance(bridge)<1e-7]
        for i in touching[1:]:
            parent[root(i)] = root(touching[0])
    roots = set()
    for name, point, pad in ground_pads:
        touching = [i for i,(layer,g) in enumerate(nodes) if pad.IsOnLayer(layer) and g.distance(point)<1e-7]
        assert touching, name
        roots.update(root(i) for i in touching)
    assert len(roots) == 1, roots
    return {'ground_pad_count':len(ground_pads),'all_ground_pads_connected':True,
            'method':'Shapely copper union per layer; plated GND pads and vias bridge layers',
            'ground_pads':[name for name,_,_ in ground_pads]}

def main():
    b = pcb.LoadBoard(str(FILE))
    reports = [inspect(b,'saved/reopened',True)]
    pcb.ZONE_FILLER(b).Fill(b.Zones())
    reports.append(inspect(b,'reopened then refilled'))
    # Save/reopen in a separate directory so verification never replaces source.
    tmp = P.parent/'output/local/antenna-repair-2026-11-11/refill-roundtrip.kicad_pcb'
    pcb.SaveBoard(str(tmp),b)
    reports.append(inspect(pcb.LoadBoard(str(tmp)),'saved after refill and reopened'))
    result = {'geometry':reports,'ground_connectivity':ground_connectivity(b)}
    (P/'checks/antenna-repair-geometry.json').write_text(json.dumps(result,indent=2))
    print(json.dumps(result,indent=2))

if __name__ == '__main__':
    main()
