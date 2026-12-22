"""Parse actual copper Gerbers with Gerbonara, evaluate polarities with GEOS.

Run with KiCad Python and the same local geometry runtime as verify_antenna.py.
"""
from pathlib import Path
import json, hashlib, math
from gerbonara import GerberFile
from gerbonara.utils import MM
from gerbonara import graphic_primitives as gp
from shapely.geometry import Polygon, LineString, Point, box
from shapely import make_valid
from shapely.ops import unary_union
from PIL import Image, ImageDraw

P = Path(__file__).resolve().parents[1]
CANDIDATE = P/'manufacturing/antenna-clearance-candidate-2026-11-11'
# Gerber Y coordinates are inverted relative to KiCad board coordinates.
RECT = box(95.30,-87.20,107.94,-78.60)

def shape(primitive):
    if isinstance(primitive,gp.Circle):
        return Point(primitive.x,primitive.y).buffer(primitive.r,quad_segs=256)
    if isinstance(primitive,gp.Line):
        return LineString([(primitive.x1,primitive.y1),(primitive.x2,primitive.y2)]).buffer(primitive.width/2,quad_segs=256)
    if isinstance(primitive,gp.Arc):
        # Native Gerber export currently has no stroked arc near this rectangle.
        # Fail explicitly if one appears rather than silently omitting copper.
        raise ValueError('Stroked arc requires explicit geometry support')
    poly = primitive.to_arc_poly()
    if any(c is not None for c in poly.arc_centers):
        # Sub-micron arc chord error; conservative contact check below expands
        # the full rectangle by 1 um, greater than this approximation error.
        points = []
        for a,b,(clockwise,centre) in poly.segments:
            points.append(a)
            if clockwise is None:
                continue
            cx,cy = centre
            start = math.atan2(a[1]-cy,a[0]-cx)
            end = math.atan2(b[1]-cy,b[0]-cx)
            sweep = (end-start)%(2*math.pi)
            if clockwise:
                sweep = -((start-end)%(2*math.pi))
            if abs(sweep)<1e-12:
                sweep = -2*math.pi if clockwise else 2*math.pi
            radius = math.dist(a,centre)
            step = 2*math.acos(max(-1,min(1,1-.0001/max(radius,.0001))))
            count = max(2,math.ceil(abs(sweep)/step))
            points.extend((cx+radius*math.cos(start+sweep*i/count),cy+radius*math.sin(start+sweep*i/count)) for i in range(1,count))
        return make_valid(Polygon(points))
    return make_valid(Polygon(poly.outline))

def render(copper,layer):
    im = Image.new('RGB',(1160,1220),'#142029')
    d = ImageDraw.Draw(im)
    def coords(ring):
        return [(40+(x-85.05)*28,65+(-y-60.55)*28) for x,y in ring.coords]
    def paint(g):
        if g.geom_type=='Polygon':
            d.polygon(coords(g.exterior),fill='#ed886e' if layer=='F_Cu' else '#699be6')
            for ring in g.interiors:
                d.polygon(coords(ring),fill='#142029')
        elif hasattr(g,'geoms'):
            for item in g.geoms:
                paint(item)
    paint(copper)
    d.line(coords(RECT.exterior),fill='#ffe15c',width=2)
    d.text((40,15),layer+' parsed manufacturing Gerber (top-view coordinates)',fill='white')
    d.text((40,35),'Yellow: exact antenna rectangle; CAD evidence only',fill='#ffe15c')
    im.save(P/'checks'/('antenna-gerber-'+layer+'.png'))

def main():
    results = []
    for layer in ('F_Cu','B_Cu'):
        path = CANDIDATE/'gerbers'/('DragonV1SuperSimple-'+layer+('.gtl' if layer=='F_Cu' else '.gbl'))
        gerber = GerberFile.open(path)
        copper = Polygon()
        pending = []
        polarity = True
        primitive_count = 0
        # Evaluate in source order; clear objects must subtract from prior dark
        # copper, including aperture-macro clear primitives.
        for obj in gerber.objects:
            for primitive in obj.to_primitives(unit=MM):
                primitive_count += 1
                if primitive.polarity_dark != polarity:
                    batch = unary_union(pending)
                    copper = copper.union(batch) if polarity else copper.difference(batch)
                    pending = []
                    polarity = primitive.polarity_dark
                pending.append(shape(primitive))
        if pending:
            batch = unary_union(pending)
            copper = copper.union(batch) if polarity else copper.difference(batch)
        intersection = copper.intersection(RECT)
        assert intersection.is_empty, (path,intersection.area)
        assert not copper.intersects(RECT.buffer(.001,join_style='mitre')), 'Less than 1 um robust Gerber clearance'
        render(copper,layer)
        results.append({'file':str(path.relative_to(P)), 'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
                        'parsed_objects':len(gerber.objects),'parsed_primitives':primitive_count,
                        'intersection_empty':True,'intersection_area_mm2':intersection.area,
                        'minimum_copper_gap_mm':copper.distance(RECT),'passes_1um_conservative_contact_check':True})
    (P/'checks/antenna-repair-gerbers.json').write_text(json.dumps(results,indent=2))
    print(json.dumps(results,indent=2))

if __name__=='__main__':
    main()
