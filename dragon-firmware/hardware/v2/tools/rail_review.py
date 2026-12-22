"""Repeatable DC/fault screens; findings are holds, not hardware qualification."""
from pathlib import Path
import itertools
import json

p=Path(__file__).resolve().parents[1]
parts={c['ref']:c for c in json.loads((p/'design-data.json').read_text())}
# Guard these calculations against silent circuit/part changes.
assert all(r not in parts for r in ['R16','R17','C7'])
assert parts['U3']['nets']['39'] is None
assert parts['U7']['mpn']=='SN74LVC1T45DBVR'
assert parts['U7']['nets']=={'1':'+3V3','2':'GND','3':'LED_DATA_3V3','4':'LED_DATA_BUF','5':'+3V3','6':'LED_5V'}
assert parts['D1']['mpn']=='ESDA25P35-1U1M'
assert parts['Q1']['mpn']=='CSD18540Q5B' and parts['Q2']['mpn']=='2N7002-7-F'
assert parts['U14']['mpn']=='TPS26631PWPR' and parts['U14']['nets']['16']=='GND'
assert parts['F2']['mpn']=='0456025.ER'
assert parts['U9']['mpn']=='TPS259830LNRGER'
for ref,value in {'R28':'3.83k','R29':'19.1k 1%','R30':'49.9R','R33':'1mR 1% >=1W'}.items():
    assert parts[ref]['value']==value, (ref,'update rail screen for changed value')
raw_min=.8*.99*(1+(19100*.99+49.9*.99)/(3830*1.01))
# Cold nominal fuse resistance is NOT a guaranteed hot maximum.
series_known=.001*1.01+.00192+.0045
buffer_floor=raw_min-15*series_known
out={
 'scope':'analytical findings; no transient or physical validation',
 'VBUS_ADC':{'removed_independent_source_path':True,
   'finding':'R16/R17/C7 removed; MCU pad39 NC. Actual PD contract/status read via STUSB4500; raw-VBUS ADC measurement unavailable.'},
 'LED_buffer':{'part':'SN74LVC1T45DBVR','Ioff_and_zero_rail_isolation_specified':True,
   'minimum_recommended_supply_V':1.65,
   'raw_static_low_corner_V':raw_min,
   'supply_at_15A_with_cold_nominal_fuse_and_max_hot_eFuse_V':buffer_floor,
   'finding':'TI dual-rail isolation specifies both ports high-Z if either rail is at GND. R56 holds DIN low. Supply ramp/partial-rail dynamics and physical LED operation remain pilot checks.'},
 'input_TVS':{'clamp_max_at_10A_8_20us_V':31,'clamp_max_at_35A_8_20us_V':41,
   'external_blocking_FET_VDS_rating_V':60,'input_eFuse_absolute_max_V':67,'coordination_approved':False,
   'finding':'Replaced30V PMOS pair with60V NFET and67Vabsolute-input eFuse. Both PDcontroller supply and sense are protected. DC OV cutoff improved; TVS clamping and charge injected before complete cutoff remain surge qualification holds.'},
 'review_gate_passed':False,
 'sources':['https://www.ti.com/lit/ds/symlink/sn74lvc1t45.pdf',
 'https://www.espressif.com/sites/default/files/documentation/esp32-s3_datasheet_en.pdf',
 'https://www.st.com/resource/en/datasheet/esda25p35-1u1m.pdf',
 'https://www.aosmd.com/sites/default/files/res/datasheets/AO4407A.pdf']}
(p/'checks/rail-review.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps(out,indent=2))
