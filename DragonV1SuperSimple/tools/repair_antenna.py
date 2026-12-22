"""Targeted repair of the reviewed PCB, refusing unexpected geometry.

Run with KiCad Python. This does not run the full-board router.
"""
from pathlib import Path
import json
import pcbnew as pcb
from antenna_clearance import OUTER, add_rule_area, set_ground_boundary

P = Path(__file__).resolve().parents[1]
FILE = P / 'kicad/DragonV1SuperSimple.kicad_pcb'

def xy(v):
    return [round(pcb.ToMM(v.x), 6), round(pcb.ToMM(v.y), 6)]

def snapshot(b):
    return {
        'footprints': sorted([
            [f.GetReference(), xy(f.GetPosition()), f.GetOrientationDegrees(),
             f.GetFPID().GetUniStringLibItemName(),
             sorted([[p.GetNumber(), p.GetNetname(), xy(p.GetPosition()), xy(p.GetSize()), xy(p.GetDrillSize())] for p in f.Pads()])]
            for f in b.GetFootprints()]),
        'tracks': sorted([[str(t.m_Uuid.AsString()), t.GetNetname(), list(t.GetLayerSet().Seq()), xy(t.GetStart()), xy(t.GetEnd()), round(pcb.ToMM(t.GetWidth(pcb.F_Cu) if isinstance(t, pcb.PCB_VIA) else t.GetWidth()), 6)] for t in b.GetTracks()]),
        'outline': sorted([[d.GetShape(), xy(d.GetStart()), xy(d.GetEnd()), d.GetWidth()] for d in b.GetDrawings() if d.GetLayer() == pcb.Edge_Cuts]),
    }

def main():
    b = pcb.LoadBoard(str(FILE))
    before = snapshot(b)
    zones = list(b.Zones())
    assert len(zones) == 2 and not any(z.GetIsRuleArea() for z in zones)
    ant = [(95.30,78.60),(107.94,78.60),(107.94,87.20),(95.30,87.20)]
    assert {tuple(z.GetLayerSet().Seq()) for z in zones} == {(pcb.F_Cu,), (pcb.B_Cu,)}
    for z in zones:
        o = z.Outline()
        assert z.GetNetname() == 'GND' and o.OutlineCount() == 1 and o.HoleCount(0) == 0
        assert [xy(o.COutline(0).CPoint(i)) for i in range(o.COutline(0).PointCount())] == [list(pt) for pt in OUTER + ant]
    # Keep the 94.90,87.30 junction fixed to preserve the unrelated diagonal.
    replacements = {
        ((109.1,82.4),(108.0,83.5)): ((109.1,82.4),(108.3,83.2)),
        ((108.0,83.5),(108.0,87.3)): ((108.3,83.2),(108.3,87.6)),
        ((108.0,87.3),(94.9,87.3)): ((108.3,87.6),(95.2,87.6)),
    }
    changed = []
    for t in b.GetTracks():
        key = (tuple(xy(t.GetStart())), tuple(xy(t.GetEnd())))
        if key not in replacements:
            continue
        assert t.GetNetname() == 'LIGHT_ADC' and t.GetLayer() == pcb.F_Cu and t.GetWidth() == pcb.FromMM(.22)
        start, end = replacements[key]
        t.SetStart(pcb.VECTOR2I(*[pcb.FromMM(v) for v in start]))
        t.SetEnd(pcb.VECTOR2I(*[pcb.FromMM(v) for v in end]))
        changed.append(t.m_Uuid.AsString())
    assert len(changed) == 3
    t = pcb.PCB_TRACK(b)
    t.SetStart(pcb.VECTOR2I(pcb.FromMM(95.2),pcb.FromMM(87.6)))
    t.SetEnd(pcb.VECTOR2I(pcb.FromMM(94.9),pcb.FromMM(87.3)))
    t.SetWidth(pcb.FromMM(.22))
    t.SetLayer(pcb.F_Cu)
    t.SetNet(b.FindNet('LIGHT_ADC'))
    b.Add(t)
    for z in zones:
        set_ground_boundary(z)
    rule = add_rule_area(b)
    pcb.ZONE_FILLER(b).Fill(b.Zones())
    pcb.SaveBoard(str(FILE), b)
    after = snapshot(pcb.LoadBoard(str(FILE)))
    assert before['footprints'] == after['footprints']
    assert before['outline'] == after['outline']
    assert len(after['tracks']) == len(before['tracks']) + 1
    assert [t for t in before['tracks'] if t[0] not in changed] == [t for t in after['tracks'] if t[0] not in changed and t[0] in {v[0] for v in before['tracks']}]
    (P/'checks/antenna-repair-preservation.json').write_text(json.dumps({'before':before,'after':after,'changed_track_uuids':changed,'added_track_uuid':t.m_Uuid.AsString()},indent=2))
    print('Repaired exactly three tracks, added one connector segment and one both-layer rule area; placements/pads/outline/unrelated tracks preserved.')

if __name__ == '__main__':
    main()

