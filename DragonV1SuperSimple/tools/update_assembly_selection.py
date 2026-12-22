"""Apply the 2026-11-12 selected parts without moving copper or components."""
from pathlib import Path
import pcbnew as pcb

P=Path(__file__).resolve().parents[1]
def main():
    for path in [P/'tools/build_dragon_v1_super_simple.py',P/'tools/export_manufacturing.py']:
        text=path.read_text(encoding='utf-8')
        text=text.replace('RVT1A102M0810','VT1A102M0810').replace('C72498','C311227').replace('Honor Elec','ROQANG').replace('Honor VT1A','ROQANG VT1A')
        text=text.replace('PZ254V-11-03P','PZ254R-11-03P').replace('C492401','C492411')
        text=text.replace('Conn_1x03_P2.54mm_Vertical','Conn_1x03_P2.54mm_RightAngle')
        if path.name.startswith('build_'):
            text=text.replace('(at -3.1 0) (size 2.4 2.0)','(at -3.25 0) (size 3.5 2.5)').replace('(at 3.1 0) (size 2.4 2.0)','(at 3.25 0) (size 3.5 2.5)')
        path.write_text(text,encoding='utf-8')
    # Rename footprint identity consistently; copper/pad geometry is unchanged.
    for path in (P/'kicad').glob('*.kicad_sch'):
        text=path.read_text(encoding='utf-8').replace('Conn_1x03_P2.54mm_Vertical','Conn_1x03_P2.54mm_RightAngle')
        path.write_text(text,encoding='utf-8')
    for directory in (P/'source-footprints',P/'kicad/DragonV1SS.pretty'):
        for path in list(directory.glob('*Conn_1x03_P2.54mm_Vertical.kicad_mod')):
            dest=path.with_name(path.name.replace('Vertical','RightAngle'))
            dest.write_text(path.read_text().replace('Conn_1x03_P2.54mm_Vertical','Conn_1x03_P2.54mm_RightAngle'),encoding='utf-8')
        for path in directory.glob('*CP_Elec_8x10.2_Compact.kicad_mod'):
            text=path.read_text().replace('KNSCHA RVT1000UF10V167RV0083, LCSC C5246577','ROQANG VT1A102M0810, LCSC C311227').replace('Honor RVT1A102M0810, LCSC C72498','ROQANG VT1A102M0810, LCSC C311227')
            text=text.replace('(at -3.1 0) (size 2.4 2.0)','(at -3.25 0) (size 3.5 2.5)').replace('(at 3.1 0) (size 2.4 2.0)','(at 3.25 0) (size 3.5 2.5)')
            path.write_text(text,encoding='utf-8')
    file=P/'kicad/DragonV1SuperSimple.kicad_pcb'
    board=pcb.LoadBoard(str(file))
    for f in board.GetFootprints():
        if f.GetReference()=='C1':
            f.SetLibDescription('ROQANG VT1A102M0810 / C311227; 1000uF 10V; negative stripe at pad 2 GND')
        if f.GetReference()=='J3':
            fid=f.GetFPID()
            fid.SetLibItemName(pcb.UTF8(fid.GetUniStringLibItemName().replace('Vertical','RightAngle')))
            f.SetFPID(fid)
            f.SetLibDescription('XFCN PZ254R-11-03P / C492411; right-angle 2.54mm; mating pins toward left board edge; pad 1 +3V3')
    for d in board.GetDrawings():
        if isinstance(d,pcb.PCB_TEXT) and d.GetText()=='3V3' and abs(pcb.ToMM(d.GetPosition().x)-107)<.01:
            d.SetText('3.3V')
    pcb.SaveBoard(str(file),board)
    path=P/'tools/route_board.py'
    path.write_text(path.read_text().replace('add_silk_text("3V3", 107.00','add_silk_text("3.3V", 107.00'),encoding='utf-8')

if __name__=='__main__':main()



