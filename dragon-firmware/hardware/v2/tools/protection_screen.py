"""Static OVP corners and event-level latch verification; not switching validation."""
from pathlib import Path
import itertools,json
p=Path(__file__).resolve().parents[1]
parts={c['ref']:c for c in json.loads((p/'design-data.json').read_text())}
assert parts['U9']['mpn']=='TPS259830LNRGER'
assert parts['U10']['mpn']=='TLV3201AIDBVR'
assert parts['U10']['nets']=={'1':'OV_GOOD','2':'GND','3':'OVP_REF_1V25','4':'OVP_SENSE','5':'+3V3'}
assert parts['U16']['nets']=={'1':None,'2':'OV_GOOD','3':'GND','4':'POWER_CLEAR_N','5':'+3V3'}
assert parts['U15']['nets']=={'1':'+3V3','2':'OVP_REF_1V25','3':'GND'}
assert parts['U17']['nets']['4']=='LED_RUN' and parts['U17']['nets']['6']=='CUTOFF_GATE'
assert parts['Q7']['mpn']=='CSD18540Q5B'
assert parts['Q7']['nets']['9']=='LED_5V_PRECUT' and parts['Q7']['nets']['1']=='LED_5V'
assert parts['D8']['nets']=={'1':'OVP_SENSE','2':None,'3':'OVP_REF_1V25'}
assert parts['U11']['nets']=={'1':'LED_ENABLE','2':'+3V3','3':None,'4':'GND','5':'POWER_PERMIT','6':'POWER_CLEAR_N','7':'+3V3','8':'+3V3'}
assert parts['U12']['nets']=={'1':'POWER_CLEAR_N','2':'+3V3','3':'GND'}
assert parts['U13']['nets']=={'1':'LED_ENABLE','2':'POWER_PERMIT','3':'GND','4':'LED_RUN','5':'+3V3'}
assert parts['R49']['nets']=={'1':'POWER_PERMIT','2':'EFUSE_EN'}
assert parts['R49']['value']=='10k' and parts['R50']['value']=='100k'
assert parts['Q6']['nets']['1']=='LED_RUN'
assert 'D6' not in parts
assert parts['R55']['value']=='31.2k 0.1% 25ppm'
assert parts['R57']['value']=='10k 0.1% 25ppm'
# Independent initial resistor tolerance plus pessimistic independent 100C TCR excursion.
def thresholds(tol,ref_tol):
    return [(ref+offset)*(1+31200*a/(10000*b)) for ref,offset,a,b in
            itertools.product([1.25*(1-ref_tol),1.25*(1+ref_tol)],[-.004,.004],[1-tol,1+tol],[1-tol,1+tol])]
initial=thresholds(.001,.0015); thermal=thresholds(.001+25e-6*100,.0015+30e-6*100)
# Independent100C drift/tolerance sum; input-current value is a sensitivity only.
bias_allowance=25e-9*31200
# A reset-dominant behavioural model: asynchronous clear beats a rising request.
q=0; prev=0; events=[]
for name,request,clear in [('POR',0,1),('early_arm_blocked',1,1),('settled_still_high',1,0),
                         ('prepare_arm',0,0),('arm',1,0),('normal_off',0,0),
                         ('normal_on',1,0),('OV',1,1),('OV_cleared_request_high',1,0),
                         ('prepare_rearm',0,0),('deliberate_rearm',1,0),('brownout',1,1)]:
    if clear:q=0
    elif request and not prev:q=1
    events.append({'event':name,'request':request,'asynchronous_clear':clear,'permit':q,'buck_run':q&request})
    prev=request
byname={x['event']:x for x in events}
assert byname['arm']['buck_run']==1
assert byname['normal_off']['buck_run']==0
assert byname['normal_on']['buck_run']==1
assert byname['OV_cleared_request_high']['permit']==0
assert byname['settled_still_high']['permit']==0
assert byname['deliberate_rearm']['buck_run']==1
assert byname['brownout']['permit']==0
out={'scope':'static tolerance and ideal logic event model; no analogue propagation, SPICE or physical validation',
 'supervisor':'TLV3201+REF3312,31.2k/10k0.1%divider; open-drain buffer clears latch; LTC7001 independently isolates LED rail',
 'precision_ov_nominal_V':5.15,'precision_ov_initial_corners_V':[min(initial),max(initial)],
 'precision_ov_100C_independent_25ppm_resistor_TCR_corners_V':[min(thermal),max(thermal)],
 'input_bias_allowance_ASSUMED_A':25e-9,'input_bias_allowance_upstream_shift_V':bias_allowance,
 'unclamped_sense_at26V_fault_V':26/4.12,
 'sense_clamp':'One BAV199 junction to1.25Vreference; reference supports sinking current.26V/31.2k<0.84mA.1k3V3bleed limits this powered-off injection branch below0.84V.',
 'zener_knee_path_removed':True,'eFuse_EN_driven_by_latch_not_LED_rail':True,
 'independent_OV_latch_ideal_logic_passed':True,'latch_event_cases':events,
 'MCU_contract_policy':'LED_ENABLE remains low until actual PD contract/current/cable status validated; deliberately low then high after POR release. Fault readback via GPIO41; require explicit recovery rather than periodic retry.',
 'eFuse_limit_caveat':'82R±1% nominal ~18A; exact worst-case limit needs manufacturer/pilot qualification.',
 'propagation_note':'Comparator55ns max requires20mV overdrive (82.4mVupstream). LTC7001 delay70ns max uses1nF testload.0.7us complete cutoff is engineering sensitivity including assumed80nC FETcharge at12V, not guaranteed system delay.',
 'guaranteed_peak_LED_voltage_V':None,'fault_energy_gate_passed':False,
 'physical_tests_performed':False,
 'sources':['https://www.ti.com/lit/ds/symlink/tlv3201.pdf','https://www.ti.com/lit/ds/symlink/ref33.pdf','https://www.analog.com/media/en/technical-documentation/data-sheets/7001fa.pdf','https://www.ti.com/lit/ds/symlink/sn74lvc1g74.pdf','https://www.ti.com/lit/ds/symlink/tlv803e.pdf','https://www.ti.com/lit/ds/symlink/tps25983.pdf']}
(p/'checks/protection-screen.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps(out,indent=2))
