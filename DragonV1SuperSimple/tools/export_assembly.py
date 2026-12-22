"""Fresh assembly package with native placement convention and pad audit."""
from pathlib import Path
import csv,json,subprocess,sys,hashlib,zipfile,math
import pcbnew as pcb
from export_manufacturing import BOM_GROUPS,validate_bom,PCB_FILE,P

def export_assembly(dest):
    dest=dest.resolve()
    dest.mkdir(parents=True,exist_ok=False)
    board=pcb.LoadBoard(str(PCB_FILE))
    validate_bom(board)
    cli=Path(sys.executable).parent/'kicad-cli.exe'
    fps={f.GetReference():f for f in board.GetFootprints()}
    with (dest/'BOM-PCBWay.csv').open('w',newline='') as stream:
        w=csv.writer(stream)
        w.writerow(['Item','Designator','Quantity','Value','Footprint','Manufacturer','MPN','LCSC','Mount','Notes'])
        for i,(refs,value,qty,fp,mpn,mfr,lcsc,mount,notes) in enumerate(BOM_GROUPS,1):
            if refs in ('J2','J6'):
                continue  # Customer directly solders wires; no connector purchase.
            if refs=='U1':
                notes='First batch: customer hand-solders SuperMini with male pins on both rows. Do not purchase C492406 (7-pin). Check case clearance before soldering.'
                mpn='CUSTOMER SUPPLIED'
                lcsc=''
                mfr='' 
                qty=1
                mount='THT / manual'
            if refs=='J3':notes='Right-angle; pins project toward LEFT edge; pin 1 +3V3, pin 2 TOUCH_OUT, pin 3 GND. 2.54mm pitch, 1.0mm PCB holes.'
            if refs=='C1':notes='C311227 selected; negative stripe faces RIGHT (pad 2 GND); pad 1 LEFT +5V. C5246577 is a land-compatible alternate, not an automatic substitution.'
            w.writerow([i,refs,qty,value,fp,mfr,mpn,lcsc,mount,notes])
    native=dest/'CPL-KiCad-all.csv'
    subprocess.run([str(cli),'pcb','export','pos','--format','csv','--units','mm','--side','front','-o',str(native),str(PCB_FILE)],check=True)
    rows=list(csv.DictReader(native.open()))
    audit=[]
    for row in rows:
        f=fps[row['Ref']]
        pos=f.GetPosition()
        assert abs(float(row['PosX'])-pcb.ToMM(pos.x))<1e-5
        assert abs(float(row['PosY'])+pcb.ToMM(pos.y))<1e-5
        assert abs((float(row['Rot'])-f.GetOrientationDegrees()+180)%360-180)<1e-5
        assert row['Side']=='top' and f.GetLayer()==pcb.F_Cu
        pads=[{'number':pad.GetNumber(),'net':pad.GetNetname(),'x_mm':pcb.ToMM(pad.GetPosition().x),'y_mm':-pcb.ToMM(pad.GetPosition().y)} for pad in f.Pads()]
        audit.append({'ref':f.GetReference(),'x_mm':float(row['PosX']),'y_mm':float(row['PosY']),'rotation_deg':float(row['Rot']),'pads':pads})
    assert len(rows)==23
    # Standard machine placement list: SMD only. THT insertion anchors remain
    # in the all-components reference; they are not assumed to be body centres.
    with (dest/'CPL-PCBWay-SMD.csv').open('w',newline='') as stream:
        w=csv.writer(stream)
        w.writerow(['Designator','Val','Package','Mid X (mm)','Mid Y (mm)','Rotation','Layer'])
        for row in rows:
            if fps[row['Ref']].GetAttributes() & pcb.FP_SMD:
                w.writerow([row['Ref'],row['Val'],row['Package'],row['PosX'],row['PosY'],row['Rot'],'Top'])
    (dest/'placement-pad-audit.json').write_text(json.dumps(audit,indent=2))
    gerbers=dest/'gerbers';gerbers.mkdir()
    subprocess.run([str(cli),'pcb','export','gerbers','--layers','F.Cu,B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts','--subtract-soldermask','-o',str(gerbers),str(PCB_FILE)],check=True)
    subprocess.run([str(cli),'pcb','export','drill','--format','excellon','--excellon-units','mm','-o',str(gerbers),str(PCB_FILE)],check=True)
    subprocess.run([str(cli),'pcb','export','svg','--layers','F.SilkS,F.Fab,Edge.Cuts','--page-size-mode','2','-o',str(dest/'assembly-top.svg'),str(PCB_FILE)],check=True)
    notes='''Assembly review 2026-11-14. CAD placement verified; assembler library preview not yet reviewed.
J2/J6: customer directly solders wires; no connectors purchased or fitted. J2 pins 1=GND, 2=LED_DIN, 3=+5V. J6 pins 1=+5V, 2=GND. Pin 1 is the top pad in each group. Former J6 LCSC C157999 was incorrect and is not to be ordered.
Pictured C3: component face up, module USB toward TOP of carrier, antenna toward BOTTOM; match 5V/GND/3.3V labels. 2.54mm pitch and 15.24mm row spacing in CAD; photo estimates do not establish physical tolerances.
C1: ROQANG VT1A102M0810, C311227, 1000uF 10V. Existing 3.5x2.5mm lands / 3.0mm gap match manufacturer recommendation. Negative stripe RIGHT, +5V LEFT.
J3: XFCN PZ254R-11-03P, C492411. Mating pins toward LEFT edge. 1=3V3, 2=TOUCH_OUT, 3=GND. Supplier recommends 1.02 +/-0.05mm holes; current 1.00mm nominal is within that range. Confirm factory finished-hole tolerance for 0.64mm square pins.
U1: user confirmed module. 5V/GND/3.3V silk at pins 1/2/3. First batch: customer will hand-solder SuperMini using male pins on both rows; do not order C492406 (seven-pin). Both rows must be supported; case clearance remains to check.
Coordinates: mm, X right, Y up, absolute origin (same as Gerbers). Negative Y is intentional. Rotation is native KiCad; -90=270 degrees. No guessed assembly-house rotation offsets applied.
CPL-PCBWay-SMD.csv contains only SMD placements. CPL-KiCad-all.csv also includes THT reference anchors; THT origins can be pad 1, not body centre. J4/J5 native origins are connector library anchors; use pad audit and native KiCad source to resolve machine pickup offsets.
C1=0deg, J1=0deg, J4/J5=-90deg. C1 negative stripe RIGHT. USB opening toward BOTTOM edge. JST cable openings toward LEFT edge. Machine-library orientation must be checked in PCBWay preview against these directions and pad locations before assembly.
Previous 2026-11-11 candidate retained. This package supersedes its BOM/CPL. Power, LED-level and thermal validation limits remain; no hardware operated. Never connect laptop USB and external power simultaneously.
'''
    (dest/'ASSEMBLY-NOTES.txt').write_text(notes)
    manifest={'pcb_sha256':hashlib.sha256(PCB_FILE.read_bytes()).hexdigest(),'files':{f.relative_to(dest).as_posix():hashlib.sha256(f.read_bytes()).hexdigest() for f in dest.rglob('*') if f.is_file()}}
    (dest/'manifest.json').write_text(json.dumps(manifest,indent=2))
    print('Audited 23 native placement anchors; exported fresh assembly candidate',dest)
