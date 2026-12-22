"""A0-12 proposal topology/static screens. No switching or hardware qualification."""
from pathlib import Path
import json,math
p=Path(__file__).resolve().parents[1]
d=json.loads((p/'COMPACT-PROTECTION-A0-12.json').read_text())
cs={c['reference']:c for c in d['components']}
assert len(cs)==len(d['components'])
assert all(c['MPN'] and c['LCSC'] for c in cs.values())
assert cs['U9']['MPN']=='TPS259480AYWPR'
assert cs['U9']['nets']=={'1':'EFUSE_EN','2':'EFUSE_OVLO','3':'EFUSE_PGOOD','4':'POWER_ALERT_N','5':'LED_5V_RAW','6':'LED_5V','7':'EFUSE_DVDT','8':'GND','9':'EFUSE_IMON','10':None,'11':'LED_5V','12':'LED_5V_RAW'}
assert cs['U14']['MPN']=='TPS259470ARPWR'
assert cs['U14']['nets']['5']=='VBUS_FUSED' and cs['U14']['nets']['6']=='VIN_PD'
assert cs['D1']['MPN']=='TVS1800DRVR'
assert all(cs['D1']['nets'][str(n)]=='GND' for n in [1,2,3,7])
assert all(cs['D1']['nets'][str(n)]=='VBUS_FUSED' for n in [4,5,6])
assert cs['U12']['MPN']=='TLV803EA29VDBZR'
assert cs['U12']['nets']=={'1':'ESP_EN','2':'+3V3','3':'GND'}
assert all(cs['U6']['nets'][str(n)]=='ESP_EN' for n in [1,4,11])
assert cs['U6']['nets']['15']=='GND'
assert cs['R68']['value']=='150k 1%' and cs['R69']['value']=='10k 1%'
assert cs['C62']['nets']['1']=='LED_IMON_FILTERED'
assert cs['C63']['nets']['1']=='LED_VOLT_SENSE'
assert cs['C64']['nets']['1']=='INPUT_IMON_FILTERED'
assert all(c['nets']['1'] not in ['LED_IMON_ADC','LED_VOLT_ADC','INPUT_IMON_ADC'] for c in cs.values() if c['reference'].startswith('C'))
def parallel(a,b):return a*b/(a+b)
def ov(thermal=False):
    a=.001+(25e-6*100 if thermal else 0)
    b=.01+(100e-6*100 if thermal else 0)
    return [v*(1+(33200*(1+s*a)+549*(1+s*b))/(10000*(1-s*a)))+s*.1e-6*(33200+549) for v,s in [(1.18,-1),(1.23,1)]]
def fault_case(c,i):
    vin=15.75;v0=4.7874;l=2.64e-6;w=1/math.sqrt(l*c);z=math.sqrt(l/c)
    def v(t):return vin+(v0-vin)*math.cos(w*t)+i*z*math.sin(w*t)
    def at(target):
        lo=0;hi=30e-6
        for _ in range(70):
            mid=(lo+hi)/2
            if v(mid)<target:lo=mid
            else:hi=mid
        return hi
    t=at(5.25)
    return {'C_assumed_F':c,'initial_net_cap_current_A':i,'time5_25_to5_5_us':(at(5.5)-t)*1e6,'raw_V_after_typ1us':v(t+1e-6)}
out={'scope':'proposal topology/static corners/lossless fault sensitivity; not complete cutoff or physical validation',
 'components':len(cs),'all_exact_identities':True,'output_OV_nominal_V':1.2*(1+(33200+549)/10000),
 'output_OV_initial_corners_including_assumed100nA_leak_V':ov(),
 'output_OV_100C_independent_TCR_corners_V':ov(True),
 'normal_plus_assumed250mV_step_V':4.87+.25,
 'input_OV_nominal_V':1.2*(1+137000/10000),'input_UV_nominal_V':1.2*(1+23200/10000),
 'output_ILM_effective_ohm':parallel(604,110000),'output_ADC_nominal_V_per_A':133e-6*parallel(604,110000)*100/110,
 'input_ILM_effective_ohm':parallel(1050,110000),'input_ADC_nominal_V_per_A':182e-6*parallel(1050,110000)*100/110,
 'output_limit_nominal_loaded_A':4834/parallel(604,110000),'input_limit_nominal_loaded_A':3334/parallel(1050,110000),
 'output_limit_uncharged_filter_sensitivity_A':4834/parallel(604,10000),'input_limit_uncharged_filter_sensitivity_A':3334/parallel(1050,10000),
 'voltage_on_ratio':1+150000/parallel(10000,100000),'voltage_off_ratio':16,
 'nominal_LED_voltage_ADC_V':4.7874/17.5,'max30V_off_ADC_source_1percent_divider_V':30*10100/(148500+10100),
 'static_poweroff_ADC_residual_max_V':2e-6*101000,
 'mux_supervised_enable':True,'large_filters_on_mux_source_side':True,'remove_C12_required':True,
 'ordinary_brownout_only':'TLV80350usmax given10percentoverdrive/10pFload; no abrupt-short guarantee',
 'output_OV_recovery':'automatic; not a hardware fault latch','F2':'omitted, no UL replacement claim',
 'fault_sensitivity':[fault_case(c,i) for c in [30e-6,56.8e-6] for i in [0,7]],
 'guaranteed_max_LED_fault_voltage_V':None,'hardware_tests_performed':False}
(p/'checks').mkdir(exist_ok=True)
(p/'checks/compact-protection-screen.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps(out,indent=2))
