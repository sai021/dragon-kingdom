"""DC operating-envelope checks. No transient, firmware or thermal simulation."""
from pathlib import Path
import itertools, json
p=Path(__file__).resolve().parents[1]
# Limits are engineering acceptance targets. 1% divider tolerances; no ADC
# calibration/error model. Buck EN thresholds: TI LM5145 electrical table.
efuse_en=[v*(100000*b)/(10000*a+100000*b)
          for v,a,b in itertools.product([2.8,3.6],[.99,1.01],[.99,1.01])]
fuse_factors=[1,.95,.90]  # sensitivity cases, NOT digitised manufacturer curve
fuse_cases=[{'ambient_factor_assumed':k,'allowed_continuous_A':25*.75*k,
             'supports_15A':25*.75*k>=15} for k in fuse_factors]
out={'scope':'DC envelope only; component limits and assumptions require physical verification',
     'VBUS_ADC':'Removed R16/R17/C7 and disconnected MCU pad39. V2 uses STUSB4500 PD contract/status; no raw-VBUS GPIO path.',
     'EFUSE_EN_regulated_input_divider_range_V':[min(efuse_en),max(efuse_en)],
     'EFUSE_EN_above_1p23V_start_threshold':min(efuse_en)>1.23,
     'EFUSE_EN_source':'Latch Q through10k; no upstream LED supply pullup;100k pulldown',
     'F2_25A_continuous_derating_sensitivity':fuse_cases,
     'F2_15A_hot_operation_approved':False,
     'USB5V_matrix_policy':'Firmware keeps LED_ENABLE low; Q5 clamps buck EN. Even if firmware requests on, resistor UVLO nominal 17.62V prevents buck start at 5V.',
     'default_off_hardware':'R32 pulls Q6 gate low; R46 powers Q5 clamp from VIN_PD, with D5 gate zener. Startup timing and supply collapse require scope measurements.',
     'not_modelled':['MOSFET startup and parasitic gate coupling','GPIO reset leakage',
                    'USB negotiated current and firmware behaviour',
                    'OVP propagation and fault energy','enclosed thermal conditions']}
(p/'checks/operating-screen.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps(out,indent=2))
assert out['EFUSE_EN_above_1p23V_start_threshold']
