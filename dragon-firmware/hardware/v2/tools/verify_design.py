"""Compare KiCad's actual exported electrical netlist to the design intent."""
from pathlib import Path
import json
import xml.etree.ElementTree as ET

p=Path(__file__).resolve().parents[1]
parts=json.loads((p/'design-data.json').read_text())
root=ET.parse(p/'checks/netlist.xml').getroot()
actual={}
for net in root.findall('./nets/net'):
    name=net.attrib['name'].lstrip('/')
    for node in net.findall('node'):
        key=(node.attrib['ref'],node.attrib['pin'])
        assert key not in actual, ('pin in multiple nets',key)
        actual[key]=name
count=0
j1=next(c for c in parts if c['ref']=='J1')
assert j1['mpn']=='DX07S016JA1R1500'
assert j1['source_fp']=='Connector_USB:USB_C_Receptacle_JAE_DX07S016JA1R1500'
for c in parts:
    for pin,net in c['nets'].items():
        got=actual.get((c['ref'],pin))
        if net is not None:
            assert got==net,(c['ref'],pin,net,got)
            count+=1
        else:
            assert got is None or got.startswith('unconnected-'),(c['ref'],pin,got)
# PSRAM and boot/USB reservations are checked independently of component count.
d3=next(c for c in parts if c['ref']=='D3')
assert d3['mpn']=='TPD2EUSB30DRTR'
assert d3['source_fp']=='Package_TO_SOT_SMD:Texas_DRT-3'
assert d3['nets']=={'1':'USB_DP_CONN','2':'USB_DM_CONN','3':'GND'}
# Espressif S3 hardware design checklist recommends initial 22/33-ohm USB resistors.
for ref in ['R5','R6']:
    assert next(c for c in parts if c['ref']==ref)['value']=='22R'
esp=next(c for c in parts if c['ref']=='U3')
assert all(esp['nets'][n] is None for n in ['28','29','30'])
assert esp['nets']['13']=='USB_DM' and esp['nets']['14']=='USB_DP'
assert esp['nets']['27']=='BOOT_N'
assert esp['nets']['39'] is None  # Removed independent raw-VBUS ADC injection path.
assert not any(c['ref'] in ['R16','R17','C7'] for c in parts)
front={c['ref']:c for c in parts}
assert front['U14']['mpn']=='TPS26631PWPR'
assert front['U14']['nets']=={'1':'FRONT_IN','2':'FRONT_IN','3':'FRONT_IN','4':'FRONT_GATE','5':'FRONT_DRV','6':'VBUS_FUSED','7':'FRONT_UV','8':'FRONT_OV','9':'GND','10':'FRONT_DVDT','11':'FRONT_ILIM','12':None,'13':None,'14':None,'15':None,'16':'GND','17':None,'18':'VIN_PD','19':'VIN_PD','20':'VIN_PD','21':'GND'}
assert front['Q2']['mpn']=='2N7002-7-F'
assert front['Q2']['nets']=={'1':'FRONT_DRV','2':'VBUS_FUSED','3':'FRONT_GATE'}
assert front['Q1']['mpn']=='CSD18540Q5B'
assert all(front['Q1']['nets'][n]=='FRONT_IN' for n in ['5','6','7','8','9'])
assert front['D4']['nets']=={'1':'PD_VDD','2':'VIN_PD'}
assert front['R7']['nets']=={'1':'VIN_PD','2':'PD_VBUS_SENSE'}
assert front['R8']['nets']==front['R7']['nets']
assert front['R7']['mpn']==front['R8']['mpn']=='RC1206FR-073KL'
assert not any(r in front for r in ['R1','R2','R3','C2','D2','R10','R12'])
translator=next(c for c in parts if c['ref']=='U7')
assert translator['mpn']=='SN74LVC1T45DBVR'
assert translator['nets']=={'1':'+3V3','2':'GND','3':'LED_DATA_3V3','4':'LED_DATA_BUF','5':'+3V3','6':'LED_5V'}
assert next(c for c in parts if c['ref']=='R56')['nets']=={'1':'LED_DIN','2':'GND'}
assert esp['nets']['12']=='LIGHT_ADC'  # Module pad12 = GPIO8 / ADC1_CH7
assert esp['nets']['32']=='MIC_SD'  # GPIO39 replaces former light interrupt
assert next(c for c in parts if c['ref']=='LDR1')['nets']=={'1':'+3V3','2':'LIGHT_ADC'}
assert next(c for c in parts if c['ref']=='LDR1')['source_fp']=='Local:JCHL_GL5528_P3.4mm'
u4=next(c for c in parts if c['ref']=='U4')
assert u4['mpn']=='LM5146QRGYTQ1'
assert u4['source_fp']=='Local:TI_RGY0020_LM514x_EP1.7x2.7'
assert u4['nets']['15']==u4['nets']['21']==u4['nets']['6']=='AGND'
assert u4['nets']['12']=='GND'
for ref in ['C1','C24']:
    c=next(c for c in parts if c['ref']==ref)
    assert c['mpn']=='GRM32ER71H475KA88L' and c['source_fp']=='Capacitor_SMD:C_1210_3225Metric'
for ref in ['C38','C57']:
    c=next(c for c in parts if c['ref']==ref)
    assert c['mpn']=='PCR1V221MCL1GS' and c['nets']=={'1':'LED_5V_RAW','2':'GND'}
assert next(c for c in parts if c['ref']=='R40')['nets']=={'1':'LIGHT_ADC','2':'GND'}
assert next(c for c in parts if c['ref']=='C43')['nets']=={'1':'LIGHT_ADC','2':'GND'}
assert next(c for c in parts if c['ref']=='R32')['nets']=={'1':'LED_ENABLE','2':'GND'}
q4=next(c for c in parts if c['ref']=='Q4')
assert all(q4['nets'][n]=='BUCK_SOURCE_SENSE' for n in ['1','2','3'])
assert next(c for c in parts if c['ref']=='R22')['nets']=={'1':'BUCK_SOURCE_SENSE','2':'BUCK_ILIM'}
assert next(c for c in parts if c['ref']=='R22')['value']=='866R 1%'
assert next(c for c in parts if c['ref']=='R47')['nets']=={'1':'BUCK_SOURCE_SENSE','2':'GND'}
ef=next(c for c in parts if c['ref']=='U9')
assert ef['nets']['25']=='LED_5V_FUSED' and ef['nets']['26']=='GND'
assert ef['mpn']=='TPS259830LNRGER' and ef['nets']['12']=='EFUSE_OVLO'
assert all(ef['nets'][str(n)]=='LED_5V_PRECUT' for n in range(17,25))
assert ef['nets']['7'] is None  # No overload blanking capacitor.
assert all(ef['nets'][str(n)]=='GND' for n in [10,11])  # latch-off, no handshake
supervisor=next(c for c in parts if c['ref']=='U10')
assert supervisor['mpn']=='TLV3201AIDBVR'
assert supervisor['nets']=={'1':'OV_GOOD','2':'GND','3':'OVP_REF_1V25','4':'OVP_SENSE','5':'+3V3'}
assert front['U17']['mpn']=='LTC7001IMSE#PBF'
assert front['U17']['nets']=={'1':'CUTOFF_12V','2':None,'3':'GND','4':'LED_RUN','5':'GND','6':'CUTOFF_GATE','7':'CUTOFF_PULLUP','8':'LED_5V','9':'CUTOFF_BST','10':None,'11':'GND'}
assert front['U18']['nets']=={'1':'CUTOFF_12V','2':'VIN_PD','3':'GND'}
assert front['U15']['nets']=={'1':'+3V3','2':'OVP_REF_1V25','3':'GND'}
assert front['Q7']['nets']=={'1':'LED_5V','2':'LED_5V','3':'LED_5V','4':'CUTOFF_GATE','5':'LED_5V_PRECUT','6':'LED_5V_PRECUT','7':'LED_5V_PRECUT','8':'LED_5V_PRECUT','9':'LED_5V_PRECUT'}
assert next(c for c in parts if c['ref']=='R55')['nets']=={'1':'LED_5V_FUSED','2':'OVP_SENSE'}
assert not any(c['ref']=='D6' for c in parts)
assert next(c for c in parts if c['ref']=='D1')['nets']=={'1':'VBUS_RAW','2':'GND'}
f1=next(c for c in parts if c['ref']=='F1')
f2=next(c for c in parts if c['ref']=='F2')
assert (f1['mpn'],f1['source_fp'],f1['nets'])==(
    '0453010.MR','Fuse:Fuse_Littelfuse-NANO2-451_453',
    {'1':'VBUS_RAW','2':'VBUS_FUSED'})
assert (f2['mpn'],f2['source_fp'],f2['nets'])==(
    '0456025.ER','Local:Littelfuse_456_20to30A',
    {'1':'LED_5V_SENSE','2':'LED_5V_FUSED'})
print(f'PASS: {count} intended pin/net connections match KiCad export; PSRAM and USB reservations verified.')
print('This does not verify component selection, routed copper, circuit function or manufacture readiness.')
