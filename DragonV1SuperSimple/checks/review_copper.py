"""Read-only inspection of saved copper; run using KiCad's Python."""
from pathlib import Path
import json
import pcbnew as p
from PIL import Image, ImageDraw

root = Path(__file__).resolve().parents[1]
b = p.LoadBoard(str(root / 'kicad/DragonV1SuperSimple.kicad_pcb'))
scale = 16
im = Image.new('RGB', (1320, 710), '#17202a')
d = ImageDraw.Draw(im)
results = []
for panel, layer in enumerate((p.F_Cu, p.B_Cu)):
    def xy(x, y):
        return (20 + panel * 660 + (x - 85.05) * scale, 40 + (y - 60.55) * scale)
    def vec(v):
        return xy(p.ToMM(v.x), p.ToMM(v.y))
    name = b.GetLayerName(layer)
    d.text((20 + panel * 660, 12), name + ' saved copper; yellow = intended antenna clearance', fill='white')
    for z in b.Zones():
        if not z.IsOnLayer(layer):
            continue
        poly = z.GetFilledPolysList(layer)
        for i in range(poly.OutlineCount()):
            contour = poly.COutline(i)
            d.polygon([vec(contour.CPoint(j)) for j in range(contour.PointCount())], fill='#568b7b')
        results.append({'layer': name, 'holes': z.Outline().HoleCount(0),
                        'rule_area': z.GetIsRuleArea(),
                        'antenna_center_contains_copper': poly.Contains(p.VECTOR2I(p.FromMM(101.62), p.FromMM(82.8)))})
    for t in b.GetTracks():
        if isinstance(t, p.PCB_VIA):
            continue
        if t.GetLayer() == layer:
            d.line([vec(t.GetStart()), vec(t.GetEnd())], fill='#ed8c70', width=max(1, round(p.ToMM(t.GetWidth()) * scale)))
    for fp in b.GetFootprints():
        for pad in fp.Pads():
            if pad.IsOnLayer(layer):
                x, y = vec(pad.GetPosition())
                d.ellipse((x-3,y-3,x+3,y+3), fill='white')
    d.rectangle([xy(95.30,78.60), xy(107.94,87.20)], outline='#ffe15c', width=3)
    d.rectangle([xy(85.05,60.55), xy(123.55,100.55)], outline='white', width=1)
im.save(root / 'checks/review-2026-11-11-copper.png')
(root / 'checks/review-2026-11-11-copper.json').write_text(json.dumps(results, indent=2))
print(json.dumps(results, indent=2))
