"""Package reviewed JLC export and shared native fabrication outputs together.

Run after export_pcbway.py (shared fabrication exporter) and export_jlcpcb.py.
Native position output from the shared exporter is never used as the JLC CPL.
"""
from pathlib import Path
import csv, hashlib, json, shutil, zipfile, argparse

p = Path(__file__).resolve().parents[1]
root = p.parents[2]
parser=argparse.ArgumentParser();parser.add_argument('--revision',default='A0-12-ECO1');args=parser.parse_args()
revision = args.revision
stem = 'Dragon-V2-'+revision
out = root/'output/local/jlcpcb'/stem
source = out.with_name(stem+'-source-exports')
digest = lambda x: hashlib.sha256(x.read_bytes()).hexdigest()
marker = json.loads((p/'checks/routed-candidate-promoted.json').read_text())
assert digest(p/'kicad/Dragon-V2.kicad_pcb') == marker['sha256']
for q in [out/'export-checks.json',source/'review/export-checks.json']:
    assert json.loads(q.read_text())['pcb_sha256'] == marker['sha256']
for q in ['board-drc.json','schematic-erc.json']:
    report=json.loads((source/'review'/q).read_text())
    assert not report.get('violations',[])
    assert all(not sheet['violations'] for sheet in report.get('sheets',[]))
    assert not report.get('unconnected_items',[])
with (out/f'{stem}-JLCPCB-BOM.csv').open(encoding='utf-8-sig') as s:
    bom=list(csv.DictReader(s))
with (out/f'{stem}-JLCPCB-CPL.csv').open(encoding='utf-8-sig') as s:
    cpl=list(csv.DictReader(s))
assert len(cpl)==116 and sum(int(x['Quantity']) for x in bom)==116
assert {x['Designator'] for x in cpl} == {r for row in bom for r in row['Designator'].split(',')}
assert next(x for x in bom if x['Designator']=='L2')['LCSC Part #']=='C49261228'

fab_notes=f'''Dragon V2 {revision} fabrication reference
Finished board: 60 mm wide along USB edge x 50 mm high, nominal 1.6 mm.
Four layers, from top: F.Cu, In1.Cu, In2.Cu, B.Cu.
In1 is the ground reference. In2 has mixed power and ground-reference copper.
Retain the supplied routed NPTH slot information, including J1 0.60 mm locators.
Prefer OSP surface finish for this pilot, subject to exact assembly acceptance.
Minimum routing-via drill0.20mm / copper-land0.45mm. JLC's published multilayer
pricing guidance treats this combination without the fine-via surcharge.
U4 uses two ordinary external PGND vias at native KiCad (77.65,68.4),
(78.25,68.5), drill0.30mm / land0.60mm. Filled/capped U4 processing is removed.
Review U3's separate original module ground/paste/tenting pattern.
Review actual stackup, copper weights and USB controlled-impedance geometry.
Reference target: 35 um outer, approximately 17 um inner copper, USB 90 ohm.
Exact factory stackup/geometry acceptance remains pending.
Gerbers and drills use the absolute origin. See the separate manufacturing
notes for WCSP, stencil and U3 ground pad requirements. Factory engineering
review and physical pilot qualification are required.
L2 is Coilank APS0770M3R3F / C49261228 with revised copper/paste lands.
Use only this revision's matching BOM and JLCPCB CPL.
'''
with zipfile.ZipFile(out/f'{stem}-Gerbers.zip','w',zipfile.ZIP_DEFLATED) as z:
    for f in sorted((source/'fabrication').iterdir()):
        if f.is_file() and f.name!='Fabrication-notes.txt':z.write(f,f.name)
    z.writestr('Fabrication-notes.txt',fab_notes)

shutil.copytree(source/'review',out/'review',dirs_exist_ok=True)
for name in ['Assembly-top.svg','Assembly-bottom.svg']:
    shutil.copy2(source/('Dragon-V2-A0-12-'+name),out/name)
for name in ['MANUFACTURING-NOTES-A0-12.md','L2-COST-REVIEW-A0-12.md','JLCPCB-PLACEMENT-REVIEW-L2R1.md','ECONOMY-MANUFACTURING-REVIEW.md']:
    shutil.copy2(p/name,out/name)
for name in ['ECO1-promotion.json','compact-buck-screen.json','pre-route-results.json','assembly-identity-L2R1-2026-11-07.json']:
    shutil.copy2(p/'checks'/name,out/'review'/name)
instructions=f'''Dragon V2 {revision} JLCPCB pilot files

Replace all three previous uploads together:
GERBERS: {stem}-Gerbers.zip
BOM:     {stem}-JLCPCB-BOM.csv
CPL:     {stem}-JLCPCB-CPL.csv
SUPPORT: {stem}-Support.zip (other files / factory engineering reference)

The outer Upload.zip is a download bundle. Extract it first; upload the
individual Gerber ZIP, BOM CSV and CPL CSV in their respective fields.
Do not upload Assembly-pad-coordinates.csv or a native KiCad position CSV as CPL.

Pilot intent: 5 fabricated boards, 2 assembled. BOM quantities are per board.
All 113 SMT components are on the top. J3/J5/LDR1 are additional THT assembly.
Finished outline remains 60 x 50 mm. If Standard assembly needs 70 x 70 mm
processing size, use removable rails/panelization and confirm the panel drawing.
Preserve finished dimensions and the USB/connector edge access.
Paid depaneling is not requested for this pilot. Rails can remain for testing.
Prefer OSP instead of ENIG. Ordinary tented/soldermask-plugged vias are the
quote target; U4 no longer requires an epoxy-filled/copper-capped process.
Minimum routing via is0.20mm drill /0.45mm copper diameter. If the UI still
adds a fine-via surcharge, obtain repricing against the Gerbers. Do not claim
a false0.30mm minimum drill. Revised live cart total has not been verified.

Layer order top to bottom: F.Cu, In1.Cu, In2.Cu, B.Cu.

L2 changed to Coilank APS0770M3R3F / C49261228. The larger recommended land
requires these revised Gerbers. Previous Coilcraft Gerbers are superseded.
Public small-quantity component benchmark: US$1.0893 each versus US$10.7254,
excluding procurement allowances, assembly, fees, shipping and taxes.
Stock has not been reserved. Confirm all exact part matches in checkout.

Placement conventions corrected for U1/U2/U7/U12 and J5/J6/J7/J8, with
pad-centre corrections for U3/J3/J5/LDR1. All 116 fitted parts have an audit.
Custom footprints retain native rotation pending exact vendor model comparison.
Assembly-pad-reference.svg/png shows actual native copper pads and package
drawings; red dots identify pad 1/A1. A pad-1 dot alone is not a polarity label.
Assembly-pad-coordinates.csv gives every numbered pad's absolute coordinates
and net, with positive Y upwards, matching Gerber/CPL coordinates.

After re-upload, inspect the new preview for EVERY fitted reference: position,
lead alignment, pin 1, diode polarity, connector opening direction and antenna
position. Give particular attention to custom packages D1/D3/U4/U6/U9/U14.
Review the final factory DFM image against the pad reference before approval.
The revised vendor preview and final DFM have not been verified locally.

Native ERC 0, geometry DRC 0, unconnected 0. Independent intended pad-net
mapping passes. Separate schematic parity retains 163 documented warnings.
Five native ignored categories are listed in the DRC report. These CAD results
do not establish physical pilot performance or factory process acceptance.
See manufacturing notes for U4 external ground vias, U9 WCSP / proposed75um
stencil, U3 ground-pad processing and J1 locator-slot requirements.
V2 firmware and STUSB4500 NVM programming/test procedures remain unfinished.
Existing shipped-lamp firmware does not implement the V2 pinmap/power policy.

PCB SHA256: {marker['sha256']}
No order, payment or factory approval was submitted by this export process.
'''
(out/'UPLOAD-INSTRUCTIONS.txt').write_text(instructions,encoding='utf-8')
support=out/f'{stem}-Support.zip'
with zipfile.ZipFile(support,'w',zipfile.ZIP_DEFLATED) as z:
    for f in sorted(out.rglob('*')):
        if f.is_file() and f!=support and f.suffix!='.zip' and not f.name.endswith(('-BOM.csv','-CPL.csv')):
            z.write(f,f.relative_to(out))
hashes={str(f.relative_to(out)):digest(f) for f in sorted(out.rglob('*')) if f.is_file() and f.name!='SHA256.json'}
(out/'SHA256.json').write_text(json.dumps(hashes,indent=2)+'\n')
bundle=out.with_name(stem+'-JLCPCB-Upload.zip')
with zipfile.ZipFile(bundle,'w',zipfile.ZIP_DEFLATED) as z:
    for f in [out/f'{stem}-Gerbers.zip',out/f'{stem}-JLCPCB-BOM.csv',out/f'{stem}-JLCPCB-CPL.csv',support,out/'UPLOAD-INSTRUCTIONS.txt',out/'SHA256.json']:
        z.write(f,f.name)
print(json.dumps({'bundle':str(bundle),'pcb_sha256':marker['sha256'],'CPL_references':len(cpl),'BOM_rows':len(bom),'native_DRC':0,'native_unconnected':0,'factory_model_alignment_verified':False},indent=2))
