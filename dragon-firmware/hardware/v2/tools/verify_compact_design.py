"""Compare native exported connectivity and independent A0-12 critical pin maps."""
from pathlib import Path
import json
import xml.etree.ElementTree as ET
p=Path(__file__).resolve().parents[1]
parts={c['ref']:c for c in json.loads((p/'design-data.json').read_text())}
root=ET.parse(p/'checks/netlist.xml').getroot();actual={};count=0
for net in root.findall('./nets/net'):
    name=net.attrib['name'].lstrip('/')
    for node in net.findall('node'):
        key=node.attrib['ref'],node.attrib['pin'];assert key not in actual,key
        actual[key]=name
for ref,c in parts.items():
    for pin,net in c['nets'].items():
        got=actual.get((ref,pin))
        assert got==net if net is not None else (got is None or got.startswith('unconnected-')),(ref,pin,net,got)
        count+=net is not None
assert parts['D3']['nets']=={'1':'USB_DP_CONN','2':'USB_DM_CONN','3':'GND'}
assert parts['D3']['mpn']=='TPD2EUSB30DRTR'
assert all(parts[r]['value']=='22R' for r in ['R5','R6'])
assert parts['U4']['mpn']=='TPS56838RPAR'
assert parts['U4']['nets']=={'1':'BUCK_EN','2':'BUCK_FB','3':'AGND','4':'BUCK_PGOOD','5':'BUCK_SS','6':'BUCK_SW','7':'BUCK_BOOT','8':'VIN_PD','9':'GND','10':'BUCK_MODE'}
assert parts['C18']['nets']=={'1':'BUCK_BOOT','2':'BUCK_SW'}
assert parts['R21']['value']=='30.1k'
assert parts['R22']['mpn']=='RT0603BRD0768K1L' and parts['R26']['mpn']=='RT0603BRD071K69L'
assert parts['R22']['nets']=={'1':'FB_SENSE','2':'FB_MID'}
assert parts['R26']['nets']=={'1':'FB_MID','2':'BUCK_FB'}
assert parts['C20']['nets']=={'1':'FB_SENSE','2':'BUCK_FB'}
assert parts['R32']['nets']=={'1':'LED_ENABLE','2':'BUCK_EN'}
assert parts['R20']['value']=='10k' and parts['R20']['nets']=={'1':'BUCK_EN','2':'GND'}
esp=parts['U3']['nets']
for n in ['15','16','26','28','29','30']:assert esp[n] is None,(n,esp[n])
expected={'4':'I2C_SDA','5':'I2C_SCL','12':'LIGHT_ADC','13':'USB_DM','14':'USB_DP','17':'LED_VOLT_ADC','18':'INPUT_IMON_ADC',
          '27':'BOOT_N','33':'NFC_SCK','34':'NFC_MOSI','38':'NTC_ADC','39':'LED_IMON_ADC'}
assert all(esp[n]==v for n,v in expected.items())
assert parts['U14']['nets']['5']=='VBUS_FUSED' and parts['U14']['nets']['6']=='VIN_PD'
assert parts['U14']['mpn']=='TPS259470ARPWR'
assert parts['U9']['mpn']=='TPS259480AYWPR'
assert all(parts['U9']['nets'][n]=='LED_5V_RAW' for n in ['5','12'])
assert all(parts['U9']['nets'][n]=='LED_5V' for n in ['6','11'])
assert parts['U9']['nets']['8']=='GND' and parts['U9']['nets']['2']=='EFUSE_OVLO'
assert parts['D1']['nets']=={'1':'GND','2':'GND','3':'GND','4':'VBUS_FUSED','5':'VBUS_FUSED','6':'VBUS_FUSED','7':'GND'}
assert parts['U12']['nets']=={'1':'ESP_EN','2':'+3V3','3':'GND'}
assert parts['U6']['nets']['16']=='+3V3' and parts['U6']['nets']['8']=='GND'
assert all(parts['U6']['nets'][n]=='ESP_EN' for n in ['1','4','11'])
assert parts['U6']['nets']['15']=='GND'
assert 'C12' not in parts
for ref,net in [('C62','LED_IMON_FILTERED'),('C63','LED_VOLT_SENSE'),('C64','INPUT_IMON_FILTERED')]:
    assert parts[ref]['nets']=={'1':net,'2':'GND'}
assert not any(c['mpn'] in ['LM5146QRGYTQ1','INA226AIDGSR','LTC7001IMSE#PBF','TPS259830LNRGER'] for c in parts.values())
assert parts['U7']['nets']=={'1':'+3V3','2':'GND','3':'LED_DATA_3V3','4':'LED_DATA_BUF','5':'+3V3','6':'LED_5V'}
assert parts['J3']['nets']=={'1':'LED_5V','2':'GND'}
assert 'J4' not in parts and 'F2' not in parts
print(f'PASS: {count} native pin/net connections and independent compact safety/pin-map assertions.')
print('Not a circuit, routed-copper, assembly or physical qualification.')
