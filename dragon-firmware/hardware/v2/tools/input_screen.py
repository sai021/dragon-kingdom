"""Guard actual front-end nets and calculate conditional DC/charge envelopes.

Current and delay sensitivities are not a guaranteed pass-FET turnoff model.
"""
from pathlib import Path
import itertools,json
p=Path(__file__).resolve().parents[1]
d={c['ref']:c for c in json.loads((p/'design-data.json').read_text())}
assert d['U14']['mpn']=='TPS26631PWPR'
assert d['U14']['nets']['16']=='GND'
assert d['Q2']['nets']['2']=='VBUS_FUSED'
assert d['U1']['nets']['16'] is None
assert d['D4']['nets']['2']=='VIN_PD'
assert d['R7']['value']==d['R8']['value']=='3k 0.25W'
assert d['R7']['nets']==d['R8']['nets']
def divider(top,bottom):
    return [v*(1+top*a/(bottom*b)) for v,a,b in
            itertools.product([1.176,1.224],[.99,1.01],[.99,1.01])]
uv=divider(249000,100000);ov=divider(178000,10000)
ilim=[i*3000/(3320*k) for i,k in itertools.product([5.58,6.42],[.99,1.01])]
ovmax=max(ov)+150e-9*178000
# 47u +/-20% bulk + a sensitivity-only20u effective ceramics.
cmin=47e-6*.8+20e-6
chargecases=[]
for current,delay in [(max(ilim),14e-6),(3*max(ilim),4.5e-6)]:
    chargecases.append({'assumed_current_A':current,'assumed_delay_s':delay,
                        'additional_charge_C':current*delay,
                        'conditional_rail_V':ovmax+current*delay/cmin})
out={'scope':'DC and conditional charge only, not transient qualification',
 'UVLO_initial_corners_V':[min(uv),max(uv)],
 'OVP_initial_corners_before_leakage_V':[min(ov),max(ov)],
 'OVP_max_150nA_leakage_sensitivity_V':ovmax,
 'ILIM_scaled_3k_table_screen_A':[min(ilim),max(ilim)],
 'ILIM_not_strict_USB5A_limit':True,
 'PGTH_grounded_disables_2x_pulse_support_per_TI_sections_8p3p2_8p3p7p1p2':True,
 'MODE_open_latch_off':True,
 'minimum_operating_voltage_V':4.5,
 'USB5V_cable_drop_boot_margin_not_qualified':True,
 'protected_capacitance_sensitivity_min_F':cmin,
 'charge_sensitivities':chargecases,
 'charge_note':'14us OVP published endpoint is FLT low, not guaranteed zero current. Fasttrip3x threshold is not peak ceiling. No computed rail value is a guaranteed bound.',
 'STUSB4500_absolute_VDD_limit_V':28,
 'discharge_20to5_s_at106p4uF_and1p5k':1500*106.4e-6*1.38629436112,
 'R7_R8_each_initial20V_dissipation_W':20**2/3000,
 'eFuse_5A_loss_at31mOhm_typ_W':25*.031,
 'eFuse_5A_loss_at53mOhm_hot_screen_W':25*.053,
 'release_gate_passed':False,
 'remaining':['source surge waveform and complete cutoff time','PD downshift and detach discharge','USB5V minimum cable corner/inrush','hot copper and SOA'],
 'sources':['https://www.ti.com/lit/ds/symlink/tps2663.pdf','https://www.ti.com/lit/ds/symlink/csd18540q5b.pdf','https://www.st.com/resource/en/datasheet/stusb4500.pdf']}
(p/'checks/input-screen.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps(out,indent=2))
