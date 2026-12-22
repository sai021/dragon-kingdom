"""First-order analytical screening; not SPICE, a field solver or thermal signoff."""
from pathlib import Path
import json, math
import itertools

p=Path(__file__).resolve().parents[1]
vin=20.0; vout=5.0; current=15.0
frequency=1e10/46400.0  # LM5145 equation 3 converted from kohm/kHz to ohm/Hz
inductance=3.3e-6
def ripple(v,l,f):return vout*(1-vout/v)/(l*f)
di=ripple(vin,inductance,frequency)
assert 100000 <= frequency <= 1000000
worst_l_ripple=ripple(21.0,inductance*.8*.7,frequency)
efficiency=.92; auxiliary=4.0
load_input=vout*current/efficiency+auxiliary
# Conservative on-resistance example at the specified gate bias, not hot Rds.
switch_r=.013*2
# Solve P_in = P_load + (P_in/V_in)^2 R_switch.
a=switch_r/vin**2
input_w=2*load_input/(1+math.sqrt(1-4*a*load_input))
rho=1.724e-8; length=.05; width=.01; copper=.000070
r_leg=rho*length/(width*copper)
result={
 'method':'analytical screening only; assumptions are not measured values',
 'nominal_switching_hz':frequency,
 'nominal_inductor_ripple_A_pp':di,
 'nominal_inductor_peak_A_at_15A':current+di/2,
 'inductor_ripple_A_pp_at_21V_minus20percent_initial_and_assumed30percent_bias_L':worst_l_ripple,
 'inductor_peak_A_at_21V_minus20percent_initial_and_assumed30percent_bias_L':current+worst_l_ripple/2,
 'output_feedback_nominal_V':.8*(1+(19100+49.9)/3830),
 'output_feedback_static_1percent_reference_and_resistor_range_V':[
     .792*(1+(19100+49.9)*.99/(3830*1.01)),
     .808*(1+(19100+49.9)*1.01/(3830*.99))],
 'uvlo_rising_nominal_V':1.2*(1+249000/18200),
 'uvlo_falling_nominal_V':1.2*(1+249000/18200)-10e-6*249000,
 'uvlo_rising_resistor1percent_and_threshold_limits_V':[
     1.164*(1+249000*.99/(18200*1.01)),
     1.236*(1+249000*1.01/(18200*.99))],
 'estimated_LED_converter_loss_W_at_assumed92percent':75/efficiency-75,
 'estimated_input_W_including_4W_aux_and_two_13milliohm_switches':input_w,
 'input_budget_caveat':'Estimate excludes F1 hot loss, eFuse, F2, connector/harness, PCB copper and real converter efficiency.',
 'estimated_PD_current_A_at20V':input_w/vin,
 'shunt_drop_V_at15A':current*.001,
 'shunt_loss_W_at15A':current**2*.001,
 'candidate_fuses_nominal_cold_only':{
     'F1_0453010.MR_resistance_ohm':.0056,
     'F1_loss_W_at_estimated_PD_current':(input_w/vin)**2*.0056,
     'F2_0456025.ER_resistance_ohm':.00192,
     'F2_loss_W_at15A':current**2*.00192,
     'caveat':'Datasheet resistance is measured at 10% rating, 25C. Hot loss, fault coordination and ambient derating remain unverified.'},
 'illustrative_50mm_by10mm_70um_copper_supply_and_return':{
     'temperature_assumption_C':20,'loop_resistance_ohm':2*r_leg,
     'drop_V_at15A':2*r_leg*current,'dissipation_W_at15A':2*r_leg*current**2,
     'excludes':'vias, pads, fuses, connectors, harness and temperature rise'},
 'current_limit_screen':{
     'mode':'external shunt, LM5145 Figure 8-9',
     'sense_resistance_ohm':.005,'RILIM_ohm':866,
     'valley_limit_nominal_A':.0001*866/.005,
     'average_limit_nominal_A':.0001*866/.005+di/2,
     'shunt_loss_W_at15A_20Vin':current**2*.005*(1-vout/vin),
     'bounds_note':'corner screen: source current 90-110uA, comparator -8 to +3.5mV, resistors +/-1%; shunt TCR and frequency uncertainty excluded; not signoff'},
 'not_verified':['full switching-level compensation phase/gain margin','MOSFET switching loss and SOA',
     'capacitor effective capacitance/ESR/ripple heating','PCB temperature rise',
     'USB impedance or routed copper','PD inrush/compliance','fault protection coordination']}
corners=[]
for vin_c,l_c,fs_c,iref,rset,rsense,vth in itertools.product(
    [19,21],[1.848e-6,3.96e-6],[frequency], [90e-6,110e-6],
    [866*.99,866*1.01],[.005*.99,.005*1.01],[-.008,.0035]):
    iv=(iref*rset-vth)/rsense
    corners.append(iv+ripple(vin_c,l_c,fs_c)/2)
result['current_limit_screen']['screened_average_range_A']=[min(corners),max(corners)]
(p/'checks/power-screen.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2))
