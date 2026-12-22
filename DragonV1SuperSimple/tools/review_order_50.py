"""14 Nov read-only connection/geometry audit; run using KiCad Python."""
from pathlib import Path
import sys,json,hashlib,csv
import pcbnew as pcb
P=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(P.parent/'output/local/antenna-repair-2026-11-11/python'))
import verify_antenna as v

def main():
    b=pcb.LoadBoard(str(v.FILE))
    expected={
      'U1':{str(i):n for i,n in {1:'+5V',2:'GND',3:'+3V3',5:'LED_DATA',6:'TOUCH_OUT',7:'VBUS_ADC',8:'LIGHT_ADC',11:'MIC_SCK',12:'NFC_SDA_TX',13:'NFC_SCL_RX',14:'MIC_WS',15:'MIC_SD'}.items()},
      'J2':{'1':'GND','2':'LED_DIN','3':'+5V'},'J6':{'1':'+5V','2':'GND'},
      'J3':{'1':'+3V3','2':'TOUCH_OUT','3':'GND'},
      'J4':{'1':'GND','2':'+3V3','3':'NFC_SDA_TX','4':'NFC_SCL_RX'},
      'J5':{'1':'+3V3','2':'GND','3':'MIC_SCK','4':'MIC_WS','5':'MIC_SD','6':'GND'},
      'LDR1':{'1':'+3V3','2':'LIGHT_ADC'},
    }
    for ref,pair in {'R1':('CC1','GND'),'R2':('CC2','GND'),'R3':('LED_DATA','LED_DIN'),
        'R4':('+5V','VBUS_ADC'),'R5':('VBUS_ADC','GND'),'R6':('LIGHT_ADC','GND'),
        'R7':('+3V3','NFC_SDA_TX'),'R8':('+3V3','NFC_SCL_RX'),'R9':('MIC_SD','GND'),
        'C1':('+5V','GND'),'C2':('VBUS_ADC','GND'),'C3':('LIGHT_ADC','GND'),
        'C4':('+3V3','GND'),'C5':('+3V3','GND'),'C6':('+3V3','GND')}.items():
        expected[ref]=dict(zip(('1','2'),pair))
    expected['J1']={**{n:'GND' for n in ['A1','A12','B1','B12','SH']},**{n:'+5V' for n in ['A4','A9','B4','B9']},'A5':'CC1','B5':'CC2'}
    fps={f.GetReference():f for f in b.GetFootprints()}
    audit=[]; memberships={}
    for ref,f in fps.items():
        for p in f.Pads():
            number=p.GetNumber();net=p.GetNetname()
            if number in expected.get(ref,{}):assert net==expected[ref][number],(ref,number,net)
            else:assert not net or net.startswith('unconnected-'),(ref,number,net)
            audit.append({'ref':ref,'pad':number,'net':net,'x_mm':pcb.ToMM(p.GetPosition().x),'y_mm':pcb.ToMM(p.GetPosition().y),'hole_mm':pcb.ToMM(p.GetDrillSize().x)})
            memberships.setdefault(net,[]).append(ref+'.'+number)
    for ref,nums in expected.items():assert set(nums)<=set(p.GetNumber() for p in fps[ref].Pads())
    pads={p.GetNumber():p for p in fps['U1'].Pads()}
    xy=lambda n:v.xy(pads[n].GetPosition())
    assert abs(xy('1')[0]-xy('9')[0]-15.24)<1e-6
    for row in (range(1,9),range(9,17)):
        for a,c in zip(row,list(row)[1:]):assert abs(xy(str(c))[1]-xy(str(a))[1]-2.54)<1e-6
    geometry=v.inspect(b,'saved PCB')
    ground=v.ground_connectivity(b)
    pcb.ZONE_FILLER(b).Fill(b.Zones())
    temp=P.parent/'output/local/order-50-2026-11-14/refill-roundtrip.kicad_pcb'
    pcb.SaveBoard(str(temp),b)
    roundtrip=v.inspect(pcb.LoadBoard(str(temp)),'refilled saved reopened')
    result={'expected_pin_nets_pass':True,'pads':audit,'net_memberships':memberships,'module_pitch_mm':2.54,'module_row_spacing_mm':15.24,'geometry':[geometry,roundtrip],'ground':ground}
    (P/'checks/order-50-2026-11-14-connections.json').write_text(json.dumps(result,indent=2))
    print('All expected pin nets pass;',len(audit),'pads audited; geometry/ground/refill roundtrip pass')

if __name__=='__main__':main()
