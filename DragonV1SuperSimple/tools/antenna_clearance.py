"""Shared exact antenna rule area; dimensions are not an RF qualification."""
import pcbnew as pcb

RECT = (95.30, 78.60, 107.94, 87.20)
OUTER = [(85.05, 60.55), (123.55, 60.55), (123.55, 100.55), (85.05, 100.55)]
MARGIN = 0.20  # Additional routing margin, not an enlarged antenna specification.


def set_rectangle(zone, points):
    poly = zone.Outline()
    poly.RemoveAllContours()
    poly.NewOutline()
    for x, y in points:
        poly.Append(pcb.FromMM(x), pcb.FromMM(y))


def add_rule_area(board):
    zone = pcb.ZONE(board)
    zone.SetIsRuleArea(True)
    zone.SetZoneName("Antenna clearance 95.30-107.94 x 78.60-87.20 mm")
    layers = pcb.LSET()
    layers.AddLayer(pcb.F_Cu)
    layers.AddLayer(pcb.B_Cu)
    zone.SetLayerSet(layers)
    zone.SetDoNotAllowTracks(True)
    zone.SetDoNotAllowVias(True)
    zone.SetDoNotAllowZoneFills(True)
    zone.SetDoNotAllowPads(True)
    zone.SetDoNotAllowFootprints(False)
    x1, y1, x2, y2 = RECT
    set_rectangle(zone, [(x1, y1), (x2, y1), (x2, y2), (x1, y2)])
    board.Add(zone)
    return zone


def set_ground_boundary(zone):
    """Rectangular outer boundary, plus a pour setback around the exact rule area."""
    set_rectangle(zone, OUTER)
    x1, y1, x2, y2 = RECT
    hole = zone.Outline().NewHole()
    for x, y in [(x1-MARGIN,y1-MARGIN),(x2+MARGIN,y1-MARGIN),
                 (x2+MARGIN,y2+MARGIN),(x1-MARGIN,y2+MARGIN)]:
        # Append defaults to the outer boundary unless aHole is explicit.
        zone.Outline().Append(pcb.FromMM(x),pcb.FromMM(y),0,hole)
