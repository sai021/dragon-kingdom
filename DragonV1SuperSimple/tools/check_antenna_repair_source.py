"""Replay targeted repair on the preserved original, never the working board."""
from pathlib import Path
import json, zipfile
import pcbnew as pcb
import repair_antenna as repair
import route_board as router
from antenna_clearance import RECT, MARGIN

P = Path(__file__).resolve().parents[1]
LOCAL = P.parent/'output/local/antenna-repair-2026-11-11'

def main():
    destination = LOCAL/'source-replay'
    destination.mkdir(exist_ok=True)
    with zipfile.ZipFile(LOCAL/'original-project.zip') as archive:
        for entry in archive.infolist():
            # Extract only the saved PCB; no editor locks or settings restored.
            if entry.filename.replace('\\','/') == 'kicad/DragonV1SuperSimple.kicad_pcb':
                board_path = destination/'original.kicad_pcb'
                board_path.write_bytes(archive.read(entry))
                break
        else:
            raise ValueError('Original PCB not found in backup')
    (destination/'checks').mkdir(exist_ok=True)
    repair.P = destination
    repair.FILE = board_path
    repair.main()
    replay = pcb.LoadBoard(str(board_path))
    current = pcb.LoadBoard(str(P/'kicad/DragonV1SuperSimple.kicad_pcb'))
    a,b = repair.snapshot(replay),repair.snapshot(current)
    assert a['footprints']==b['footprints'] and a['outline']==b['outline']
    assert sorted(t[1:] for t in a['tracks']) == sorted(t[1:] for t in b['tracks'])
    def zones(board):
        return sorted((z.GetIsRuleArea(),tuple(z.GetLayerSet().Seq()),
                       z.GetDoNotAllowTracks(),z.GetDoNotAllowVias(),z.GetDoNotAllowZoneFills(),
                       tuple(tuple(repair.xy(z.Outline().COutline(0).CPoint(i))) for i in range(z.Outline().COutline(0).PointCount())),
                       tuple(tuple(repair.xy(z.Outline().CHole(0,j).CPoint(i))) for i in range(z.Outline().CHole(0,j).PointCount())) if z.Outline().HoleCount(0) else ())
                      for z in board.Zones() for j in [0])
    assert zones(replay)==zones(current)
    defects = [(108,87.3,94.9,87.3),(109.1,82.4,108,83.5),(108,83.5,108,87.3)]
    assert all(router.antenna_segment_blocked(*s,.22) for s in defects)
    # Clear centre, colliding copper: track half-width and via radius matter.
    assert not router.in_antenna_keepout(108.35,82,0)
    assert router.in_antenna_keepout(108.35,82,.30)
    assert not router.antenna_segment_blocked(108.2,80,108.2,85,0)
    assert router.antenna_segment_blocked(108.2,80,108.2,85,.22)
    assert router.antenna_segment_blocked(94,82,110,82,.22)
    assert not router.antenna_segment_blocked(108.3,83.2,108.3,87.6,.22)
    result = {'targeted_source_replay_matches_saved_pcb':True,
              'all_three_original_defects_rejected':True,
              'track_half_width_regression_passed':True,'via_radius_regression_passed':True,
              'outside_endpoints_crossing_rectangle_rejected':True,
              'no_full_board_reroute_performed':True}
    (P/'checks/antenna-repair-source.json').write_text(json.dumps(result,indent=2))
    print(json.dumps(result,indent=2))

if __name__=='__main__':
    main()
