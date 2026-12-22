"""Export JLCPCB BOM and CPL CSVs from the promoted board using KiCad Python."""
import argparse
import csv
import hashlib
import json
import re
from pathlib import Path
import subprocess
import tempfile

import pcbnew as pcb


def write_csv(path, fields, rows):
    with path.open('w', encoding='utf-8', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--output', type=Path, required=True)
parser.add_argument('--revision', default='A0-12-ECO1')
args = parser.parse_args()
project = Path(__file__).resolve().parents[1]
root = project.parents[2]
board_path = project / 'kicad/Dragon-V2.kicad_pcb'
source_hash = hashlib.sha256(board_path.read_bytes()).hexdigest()
assert source_hash == json.loads((project / 'checks/routed-candidate-promoted.json').read_text())['sha256']
board = pcb.LoadBoard(str(board_path))
footprints = {fp.GetReference(): fp for fp in board.GetFootprints()}
parts = json.loads((project / 'design-data.json').read_text())
purchased = {part['ref']: part for part in parts
             if not part['dnp'] and not footprints[part['ref']].IsExcludedFromBOM()}
out = args.output.resolve()
out.mkdir(parents=True, exist_ok=False)

with tempfile.TemporaryDirectory(dir=root / '.tools', prefix='jlcpcb-export-') as work:
    positions_path = Path(work) / 'native-positions.csv'
    subprocess.run([str(root / '.tools/KiCad/10.0/bin/kicad-cli.exe'), 'pcb', 'export',
                    'pos', '--format', 'csv', '--units', 'mm', '--side', 'both',
                    '--exclude-dnp', '-o', str(positions_path), str(board_path)], check=True)
    with positions_path.open(encoding='utf-8-sig') as stream:
        native_positions = list(csv.DictReader(stream))

assert {row['Ref'] for row in native_positions} == set(purchased)
assert len(native_positions) == len(purchased)
cpl = []
audit = []
# Package conventions from the Fabrication Toolkit recommended by JLCPCB.
# Match original library names, not our flattened DragonV2 library aliases.
rotation_rules = [('^QFN-', 90), ('^TSOT-23', 180), ('^SOT-23', 180),
                  ('^JST_GH_SM', 180), ('^JST_PH_S', 180)]
for row in native_positions:
    fp = footprints[row['Ref']]
    x, y, rotation = float(row['PosX']), float(row['PosY']), float(row['Rot'])
    assert abs(x - pcb.ToMM(fp.GetPosition().x)) < 0.00001
    assert abs(y + pcb.ToMM(fp.GetPosition().y)) < 0.00001
    assert abs((rotation - fp.GetOrientationDegrees() + 180) % 360 - 180) < 0.00001
    assert row['Side'] == ('bottom' if fp.IsFlipped() else 'top')
    ref = row['Ref']
    source_name = purchased[ref]['source_fp'].split(':', 1)[1]
    reasons = []
    # THT pad-centre convention used by Fabrication Toolkit. U3 is an explicit
    # override: this module's KiCad anchor is 3.77 mm above its solder-pad centre.
    if fp.GetAttributes() & pcb.FP_THROUGH_HOLE or ref == 'U3':
        pads = list(fp.Pads())
        bbox = pads[0].GetBoundingBox()
        for pad in pads[1:]:
            bbox.Merge(pad.GetBoundingBox())
        centre = bbox.GetCenter()
        x, y = pcb.ToMM(centre.x), -pcb.ToMM(centre.y)
        reasons.append('solder-pad bounding-box centre')
    for pattern, correction in rotation_rules:
        if re.search(pattern, source_name):
            rotation += correction
            reasons.append(f'Fabrication Toolkit {pattern}: +{correction} degrees')
            break
    audit.append({'reference': ref, 'MPN': purchased[ref]['mpn'],
                  'LCSC': purchased[ref]['lcsc'], 'source_footprint': purchased[ref]['source_fp'],
                  'native_X_mm': float(row['PosX']), 'native_Y_mm': float(row['PosY']),
                  'native_rotation_deg': float(row['Rot']) % 360,
                  'CPL_X_mm': x, 'CPL_Y_mm': y, 'CPL_rotation_deg': rotation % 360,
                  'corrections': reasons,
                  'pads': [{'number': pad.GetNumber(), 'net': pad.GetNetname(),
                            'X_mm': pcb.ToMM(pad.GetPosition().x),
                            'Y_mm': -pcb.ToMM(pad.GetPosition().y)}
                           for pad in fp.Pads() if pad.GetNumber()],
                  'factory_model_alignment_verified': False})
    cpl.append({'Designator': row['Ref'], 'Mid X': f'{x:.6f}mm',
                'Mid Y': f'{y:.6f}mm', 'Layer': row['Side'].capitalize(),
                'Rotation': f'{rotation % 360:.6f}'})
stem = f'Dragon-V2-{args.revision}-JLCPCB'
write_csv(out / f'{stem}-CPL.csv',
          ['Designator', 'Mid X', 'Mid Y', 'Layer', 'Rotation'], cpl)

groups = {}
for ref, part in purchased.items():
    assert part['lcsc'] and part['mpn'], ref
    key = (part['mpn'], part['lcsc'], part['source_fp'])
    group = groups.setdefault(key, {'Comment': part['value'], 'Designator': [],
                                   'Footprint': part['source_fp'], 'LCSC Part #': part['lcsc'],
                                   'Quantity': 0})
    group['Designator'].append(ref)
    group['Quantity'] += 1
bom = []
for group in groups.values():
    group['Designator'] = ','.join(group['Designator'])
    bom.append(group)
write_csv(out / f'{stem}-BOM.csv',
          ['Comment', 'Designator', 'Footprint', 'LCSC Part #', 'Quantity'], bom)
assert set(ref for row in bom for ref in row['Designator'].split(',')) == set(purchased)
assert sum(row['Quantity'] for row in bom) == len(cpl)
assert hashlib.sha256(board_path.read_bytes()).hexdigest() == source_hash
by_ref = {r['reference']: r for r in audit}
assert by_ref['U1']['CPL_rotation_deg'] == 90
assert by_ref['U2']['CPL_rotation_deg'] == by_ref['U7']['CPL_rotation_deg'] == 180
assert abs(by_ref['U3']['CPL_Y_mm'] + 56.97) < .00001
assert abs(by_ref['LDR1']['CPL_Y_mm'] + 61.3) < .00001
assert abs(by_ref['J3']['CPL_X_mm'] - 94.98) < .00001
assert abs(by_ref['J5']['CPL_Y_mm'] + 68.5) < .00001
assert by_ref['J5']['CPL_rotation_deg'] == 270
(out / 'placement-pad-audit.json').write_text(json.dumps(audit, indent=2), encoding='utf-8')
pin_rows = [{'Designator': a['reference'], 'MPN': a['MPN'], 'Pad': pad['number'],
             'Net': pad['net'], 'Gerber X mm': pad['X_mm'], 'Gerber Y mm': pad['Y_mm']}
            for a in audit for pad in a['pads']]
write_csv(out / 'Assembly-pad-coordinates.csv', list(pin_rows[0]), pin_rows)
report = {'pcb_sha256': source_hash, 'BOM_rows': len(bom), 'CPL_rows': len(cpl),
          'position_units': 'mm', 'origin': 'Same absolute origin as exported Gerbers; positive Y upwards',
          'native_export_input_comparison_passed': True,
          'corrected_references': [a['reference'] for a in audit if a['corrections']],
          'THT_references': [ref for ref in purchased
                             if footprints[ref].GetAttributes() & pcb.FP_THROUGH_HOLE],
          'site_import_verified': False,
          'note': 'Package convention corrections and pad-centre offsets are documented per reference. '
                  'Custom footprints retain native rotation. JLC-specific model alignment remains unverified '
                  'until the revised preview and final factory DFM are checked against the pad reference.',
          'rotation_convention_source': 'https://github.com/bennymeg/Fabrication-Toolkit/blob/master/plugins/transformations.csv',
          'format_sources': ['https://jlcpcb.com/help/article/pick-place-file-for-pcb-assembly',
                             'https://jlcpcb.com/help/article/how-to-generate-the-bom-and-centroid-file-from-kicad']}
(out / 'export-checks.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
print(json.dumps(report, indent=2))
