"""Export a traceable pilot quotation package from the promoted KiCad PCB.

Run with KiCad's Python. This exporter does not save or regenerate the PCB.
"""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import zipfile

import pcbnew as pcb


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_csv(path, fields, rows):
    with path.open('w', newline='', encoding='utf-8-sig') as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    project = Path(__file__).resolve().parents[1]
    root = project.parents[2]
    board_path = project / 'kicad/Dragon-V2.kicad_pcb'
    cli = root / '.tools/KiCad/10.0/bin/kicad-cli.exe'
    marker = json.loads((project / 'checks/routed-candidate-promoted.json').read_text())
    source_hash = digest(board_path)
    assert source_hash == marker['sha256'], 'PCB changed since promotion; review before exporting'
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=False)
    fab = out / 'fabrication'
    fab.mkdir()
    review = out / 'review'
    review.mkdir()
    logs = []

    def run(*arguments, allowed_codes=(0,)):
        result = subprocess.run([str(cli), *map(str, arguments)], cwd=root,
                                capture_output=True, text=True)
        logs.append({'arguments': list(map(str, arguments)), 'exit_code': result.returncode,
                     'output': result.stdout + result.stderr})
        assert result.returncode in allowed_codes, logs[-1]

    run('pcb', 'drc', '--severity-all', '--exit-code-violations', '--format', 'json',
        '-o', review / 'board-drc.json', board_path)
    drc = json.loads((review / 'board-drc.json').read_text())
    assert not drc['violations'] and not drc['unconnected_items']
    run('pcb', 'drc', '--schematic-parity', '--severity-all', '--exit-code-violations',
        '--format', 'json', '-o', review / 'schematic-board-comparison.json', board_path,
        allowed_codes=(0, 5))
    comparison = json.loads((review / 'schematic-board-comparison.json').read_text())
    assert not comparison['violations'] and not comparison['unconnected_items']
    run('sch', 'erc', '--severity-all', '--exit-code-violations', '--format', 'json',
        '-o', review / 'schematic-erc.json', project / 'kicad/Dragon-V2.kicad_sch')
    run('pcb', 'export', 'gerbers', '--layers',
        'F.Cu,In1.Cu,In2.Cu,B.Cu,F.Mask,B.Mask,F.SilkS,B.SilkS,F.Paste,B.Paste,Edge.Cuts',
        '--subtract-soldermask', '-o', str(fab) + '/', board_path)
    run('pcb', 'export', 'drill', '--excellon-units', 'mm', '--drill-origin', 'absolute',
        '--excellon-separate-th', '--excellon-oval-format', 'route', '--generate-report',
        '--report-path', review / 'drill-report.txt', '-o', str(fab) + '/', board_path)
    run('pcb', 'export', 'pos', '--format', 'csv', '--units', 'mm', '--side', 'both',
        '--smd-only', '--exclude-dnp', '-o', out / 'Dragon-V2-A0-12-Placement.csv', board_path)
    run('pcb', 'export', 'pos', '--format', 'csv', '--units', 'mm', '--side', 'both',
        '--exclude-dnp', '-o', review / 'All-fitted-positions-including-THT.csv', board_path)
    # Hide values and duplicate ${REFERENCE} text on a drawing-only copy so the
    # assembly reference labels remain legible on the small passive bodies.
    drawing_board = pcb.LoadBoard(str(board_path))
    removed_text = []
    for fp in drawing_board.GetFootprints():
        fp.Value().SetVisible(False)
        fp.Reference().SetVisible(True)
        text_size = 0.45 if fp.GetReference().startswith(('R', 'C')) else 0.65
        fp.Reference().SetTextSize(pcb.VECTOR2I(pcb.FromMM(text_size), pcb.FromMM(text_size)))
        fp.Reference().SetTextThickness(pcb.FromMM(0.08))
        # Move these drawing labels clear of filled body/polarity graphics.
        label_positions = {'LDR1': (97, 61.3), 'J5': (95.2, 68.5),
                           'D4': (59.5, 80.5), 'H1': (43, 83.8)}
        if fp.GetReference() in label_positions:
            x, y = label_positions[fp.GetReference()]
            fp.Reference().SetPosition(pcb.VECTOR2I(pcb.FromMM(x), pcb.FromMM(y)))
            fp.Reference().SetTextAngle(pcb.EDA_ANGLE(0, pcb.DEGREES_T))
        for graphic in list(fp.GraphicalItems()):
            if isinstance(graphic, pcb.PCB_TEXT) and graphic.GetText() == '${REFERENCE}':
                removed_text.append(graphic)
                fp.Remove(graphic)
    with tempfile.TemporaryDirectory(dir=root / '.tools', prefix='assembly-export-') as work:
        drawing_path = Path(work) / 'assembly.kicad_pcb'
        pcb.SaveBoard(str(drawing_path), drawing_board)
        for side, layers in [('top', 'F.Fab,F.SilkS,Edge.Cuts'),
                             ('bottom', 'B.Fab,B.SilkS,Edge.Cuts')]:
            mirror = ['--mirror'] if side == 'bottom' else []
            run('pcb', 'export', 'svg', '--layers', layers, '--mode-single',
                '--fit-page-to-board', '--exclude-drawing-sheet', '--black-and-white',
                '--crossout-DNP-footprints-on-fab-layers', *mirror,
                '-o', out / f'Dragon-V2-A0-12-Assembly-{side}.svg', drawing_path)

    board = pcb.LoadBoard(str(board_path))
    parts = json.loads((project / 'design-data.json').read_text())
    inventory = json.loads((project / 'checks/assembly-inventory-2026-11-05.json').read_text())
    identities = {x['componentCode']: x for x in inventory['parts']}
    # Preserve the dated original inventory and overlay explicitly reviewed changes.
    for path in sorted((project/'checks').glob('assembly-identity-*.json')):
        identities.update({x['componentCode']:x for x in json.loads(path.read_text())['parts']})
    footprints = {fp.GetReference(): fp for fp in board.GetFootprints()}
    groups = {}
    excluded = []
    purchased = set()
    smd = set()
    for part in parts:
        ref = part['ref']
        fp = footprints[ref]
        assert fp.IsDNP() == part['dnp'], ref
        if fp.IsDNP() or fp.IsExcludedFromBOM():
            excluded.append({'Reference': ref, 'Reason': 'DNP' if fp.IsDNP() else 'PCB feature; no purchased part'})
            continue
        assert part['mpn'] and part['lcsc'], ref
        identity = identities[part['lcsc']]
        assert identity['exact_MPN_match'] and identity['expected_MPN'] == part['mpn'], ref
        assembly = 'THT' if fp.GetAttributes() & pcb.FP_THROUGH_HOLE else 'SMD'
        key = (part['mpn'], part['lcsc'], part['source_fp'], assembly)
        entry = groups.setdefault(key, {
            'Designator': [], 'Quantity per PCB': 0, 'Value': part['value'],
            'Manufacturer': identity['componentBrandEn'], 'Manufacturer Part Number': part['mpn'],
            'LCSC Part Number': part['lcsc'], 'Package': part['source_fp'],
            'Assembly Type': assembly, 'Notes': []})
        entry['Designator'].append(ref)
        entry['Quantity per PCB'] += 1
        if part['note'] and part['note'] not in entry['Notes']:
            entry['Notes'].append(part['note'])
        purchased.add(ref)
        if assembly == 'SMD':
            smd.add(ref)
    rows = []
    for entry in groups.values():
        entry['Designator'] = ', '.join(entry['Designator'])
        entry['Notes'] = ' '.join(entry['Notes'])
        rows.append(entry)
    write_csv(out / 'Dragon-V2-A0-12-BOM.csv', list(rows[0]), rows)
    write_csv(review / 'Excluded-PCB-features.csv', ['Reference', 'Reason'], excluded)
    with (out / 'Dragon-V2-A0-12-Placement.csv').open(encoding='utf-8-sig') as stream:
        placements = list(csv.DictReader(stream))
    assert {x['Ref'] for x in placements} == smd
    assert len(placements) == len(smd)
    for position in placements:
        fp = footprints[position['Ref']]
        assert abs(float(position['PosX']) - pcb.ToMM(fp.GetPosition().x)) < 0.00001
        assert abs(float(position['PosY']) + pcb.ToMM(fp.GetPosition().y)) < 0.00001
        assert abs((float(position['Rot']) - fp.GetOrientationDegrees() + 180) % 360 - 180) < 0.00001
        assert position['Side'] == ('bottom' if fp.IsFlipped() else 'top')

    shutil.copyfile(project / 'MANUFACTURING-NOTES-A0-12.md', out / 'Manufacturing-notes.md')
    notes = '''Dragon V2 A0-12 pilot quotation package

Upload Dragon-V2-A0-12-Gerbers.zip in the Gerber field.
Upload Dragon-V2-A0-12-BOM.csv in the BOM field.
Upload Dragon-V2-A0-12-Placement.csv in the centroid / pick-and-place field.
Upload Dragon-V2-A0-12-Support.zip in the other-files field.

Quote main controller PCB fabrication and assembly. BOM quantities are per board.
Pilot quantity is to be entered by the customer. Exact MPNs and LCSC identities
are specified. Obtain customer review for substitutions. Procurement is pending.
Current factory procurement/allocation needs confirmation; dated public stock
snapshots do not establish reserved assembly inventory.

Four copper layers, 60 mm along USB edge x 50 mm. Nominal board thickness 1.6 mm.
Quote 35 um outer / approximately 17 um inner copper; propose actual stackup
and USB pair geometry for engineering review before fabrication. Prefer OSP
for the ECO1 pilot; obtain WCSP process acceptance. In1 is GND;
In2 has mixed power and the bottom USB ground reference. Refer to attached
Manufacturing-notes.md for ECO1 ordinary U4 ground vias outside paste at
(77.65,68.4), (78.25,68.5), drill0.30mm / land0.60mm. No U4 filled/capped
process is specified. Review U3 ground-pad tenting/paste, U9 WCSP and proposed
75 um stencil, and J1 slots. Minimum routing-via drill0.20 / land0.45mm.
Confirm finish compatible with these lands and controlled impedance process.
J1 has 0.60 mm non-plated locator slots. Retain all routed slot information.

Gerbers and drills use the absolute KiCad origin. Centroid CSV uses that origin
with positive X to the right and positive Y upwards (native KiCad Y negated).
Rotation is the native KiCad footprint rotation in degrees. Board side is explicit.
Assembly-top.svg is viewed from above. Assembly-bottom.svg is mirrored to view
from the underside. Rotations and polarity require first-article review against
the drawings and exact component datasheets. All-fitted-positions-including-THT.csv
is a reference for manual placement. Excluded-PCB-features.csv lists the unfitted
J2 programming pads and board-only net tie / test points. H1/H2 are mounting holes.
Supply and fit J3, J5 and LDR1 as THT items. LDR lead forming awaits physical fit.

Scope is the controller PCBA. Off-board modules, matrix, harness assemblies and
enclosure need separately agreed specifications. Factory firmware programming,
STUSB4500 NVM configuration and functional test procedures require a separate
released procedure. Existing lamp firmware has a different hardware pin map.

This package is for pilot quotation and engineering review. Factory acceptance,
procurement, final CAM review and pilot electrical qualification remain open.
The separate schematic-board comparison records 163 warnings from missing MPN
properties, BOM exclusion flags, two mechanical mounting footprints and unused
symbol pins without PCB nets. Independent electrical pad mapping matches design
intent. The native board DRC has five configured ignored check categories, listed
in board-drc.json. These reports accompany the quotation for transparency.
'''
    (out / 'UPLOAD-INSTRUCTIONS.txt').write_text(notes, encoding='utf-8')
    (fab / 'Fabrication-notes.txt').write_text(notes[notes.index('Four copper layers'):], encoding='utf-8')
    with zipfile.ZipFile(out / 'Dragon-V2-A0-12-Gerbers.zip', 'w', zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(fab.iterdir()):
            archive.write(path, path.name)
    assert digest(board_path) == source_hash, 'Exporter altered PCB'
    report = {'purpose': 'Pilot quotation and factory engineering review',
              'pcb_sha256': source_hash, 'fitted_parts_per_board': len(purchased),
              'BOM_lines': len(rows), 'SMD_placements': len(smd),
              'THT_references': sorted(purchased - smd),
              'excluded_references': excluded, 'native_geometry_violations': 0,
              'native_unconnected': 0, 'placement_matches_native_board': True,
              'schematic_board_comparison_warnings': len(comparison['schematic_parity']),
              'commands': logs}
    (review / 'export-checks.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    with zipfile.ZipFile(out / 'Dragon-V2-A0-12-Support.zip', 'w', zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(out.rglob('*')):
            if path.is_file() and (path.suffix == '.svg' or path.name in
                                  ('UPLOAD-INSTRUCTIONS.txt', 'Manufacturing-notes.md') or
                                  review in path.parents):
                archive.write(path, path.relative_to(out))
    hashes = {str(path.relative_to(out)): digest(path) for path in sorted(out.rglob('*'))
              if path.is_file()}
    (out / 'SHA256.json').write_text(json.dumps(hashes, indent=2), encoding='utf-8')
    print(json.dumps({k: v for k, v in report.items() if k != 'commands'}, indent=2))


if __name__ == '__main__':
    main()
