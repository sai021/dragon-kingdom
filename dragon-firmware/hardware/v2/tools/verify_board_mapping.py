"""Check PCB pad nets and package pads against the schematic design data."""
from pathlib import Path
import json
import pcbnew as pcb

p=Path(__file__).resolve().parents[1]
parts={x['ref']:x for x in json.loads((p/'design-data.json').read_text())}
board=pcb.LoadBoard(str(p/'kicad/Dragon-V2.kicad_pcb'))
seen=set(); checked=0
for fp in board.GetFootprints():
    ref=fp.GetReference()
    if ref not in parts:
        assert ref.startswith('H'),('unexpected footprint',ref)
        continue
    assert ref not in seen,('duplicate reference',ref)
    seen.add(ref)
    item=parts[ref]
    pad_numbers=set()
    for pad in fp.Pads():
        n=pad.GetNumber()
        if not n:
            assert pad.GetNetCode()==0,(ref,'mechanical pad has net')
            continue
        pad_numbers.add(n)
        assert n in item['nets'],(ref,'footprint pad absent from symbol',n)
        expected=item['nets'][n]
        actual=pad.GetNetname() if pad.GetNetCode() else None
        assert actual==expected,(ref,n,expected,actual)
        checked+=1
    assert {n for n,v in item['nets'].items() if v} <= pad_numbers,(ref,'missing connected pads')
assert seen==set(parts),(sorted(set(parts)-seen),sorted(seen-set(parts)))
assert parts['U9']['fp'].endswith('TI_YWP0012A_TPS25948')
assert parts['D1']['fp'].endswith('TI_DRV0006A_TVS1800')
assert parts['U14']['fp'].endswith('TI_RPW0010A_TPS25947')
edge=[x for x in board.GetDrawings() if x.GetLayer()==pcb.Edge_Cuts]
assert len(edge)==4, 'Rectangle must have four edge segments'
points=[pt for line in edge for pt in [line.GetStart(),line.GetEnd()]]
width=pcb.ToMM(max(pt.x for pt in points)-min(pt.x for pt in points))
height=pcb.ToMM(max(pt.y for pt in points)-min(pt.y for pt in points))
req=json.loads((p/'requirements.json').read_text())
assert width<=req['board']['maximum_width_mm'] and height<=req['board']['maximum_height_mm'],(width,height)
assert abs(width-60)<1e-6 and abs(height-50)<1e-6,(width,height)
print(f'PASS: native outline {width:g} mm wide along USB edge x {height:g} mm high.')
print(f'PASS: {len(seen)} design footprints and {checked} physical pads match intended PCB nets.')
print('This checks pad mapping, not package dimensions, assembly rotation, routing or electrical function.')
