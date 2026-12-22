"""Averaged CCM analytical loop screen, explicitly not a switching simulation.

Ideal error amp, 15 V/V feedforward, actual compensation circuit impedances,
two output capacitor branches, lumped conduction loss and half-cycle PWM delay.
No parasitics, finite amplifier response, input-network interaction or DCM model.
"""
from pathlib import Path
import cmath, itertools, json, math
p=Path(__file__).resolve().parents[1]
parts={c['ref']:c for c in json.loads((p/'design-data.json').read_text())}
assert parts['R27']['value']=='1.5k' and parts['C27']['value']=='1u'
assert parts['R31']['value']=='49.9R' and parts['C29']['value']=='2.7n'
assert parts['R29']['value']=='19.1k 1%'
assert parts['U4']['mpn']=='LM5146QRGYTQ1'
assert all(parts[r]['mpn']=='PCR1V221MCL1GS' for r in ['C38','C57'])
assert all(parts['C'+str(n)]['mpn']=='CL32B106KBJNNNE' for n in range(31,38))
fs=1e10/46400
frequencies=[10**(1+i*4.3/2000) for i in range(2001)]
cases=[]
screen={'ceramic_scaled_curve_F_engineering_sensitivity_only':[59.4909932463e-6,72.7112139677e-6],
        'polymer_bank_F':[281.6e-6,352e-6,440e-6,528e-6,633.6e-6],
        'polymer_bank_ESR_Ohm':[0,.005,.0105,.021,.02625]}
for L,cc,cp,esr,load in itertools.product([1.848e-6,3.96e-6],
    screen['ceramic_scaled_curve_F_engineering_sensitivity_only'],
    screen['polymer_bank_F'],screen['polymer_bank_ESR_Ohm'],[5,15]):
    prev=None; phases=[]; crossings=[]
    for f in frequencies:
        s=2j*math.pi*f
        zcer=.002+1/(s*cc)
        zpoly=esr+1/(s*cp)
        zload=1/(1/(5/load)+1/zcer+1/zpoly)
        plant=zload/(s*L+.016+zload)
        zin=49.9+1/(1/19100+1/(49.9+1/(s*2.7e-9)))
        zfb=1/(s*150e-12+1/(1500+1/(s*1e-6)))
        t=15*plant*zfb/zin*cmath.exp(-s/(2*fs))
        db=20*math.log10(abs(t)); phase=math.degrees(cmath.phase(t))
        if phases:
            while phase-phases[-1]>180:phase-=360
            while phase-phases[-1]<-180:phase+=360
        phases.append(phase)
        if prev and prev[1]>=0 and db<0:
            ratio=prev[1]/(prev[1]-db)
            fc=math.exp(math.log(prev[0])+ratio*math.log(f/prev[0]))
            pm=180+prev[2]+ratio*(phase-prev[2])
            crossings.append({'crossover_Hz':fc,'phase_margin_deg':pm})
        prev=(f,db,phase)
    cases.append(dict(L_H=L,ceramic_effective_F=cc,polymer_F=cp,
        polymer_ESR_ohm=esr,load_A=load,downward_crossings=crossings))
allcross=[x for c in cases for x in c['downward_crossings']]
out={'model':'ideal-amplifier averaged CCM; no signoff',
     'inductance_note':'low sensitivity endpoint includes -20% initial tolerance and assumed further30% DC-bias drop; manufacturer45A Isat is30% drop, no operating-point curve yet',
     'capacitor_values':'Samsung typical bias curve scaled +/-10% as sensitivity only, not guaranteed temperature/aging lower bound. Nichicon PCR bank initial/endurance C and cold ESR cases; ideal equal parallel sharing. ESR held constant across frequency as sensitivity approximation.',
     'capacitor_primary_review':'COMPENSATION-REVIEW-A0-11.md; supersedes Panasonic output-bank proposal',
     'controller':'LM5146-Q1; ideal15V/V feedforward, compensation unchanged pending screen',
     'case_count':len(cases),'cases_without_downward_crossing':sum(not c['downward_crossings'] for c in cases),
     'minimum_screened_phase_margin_deg':min(x['phase_margin_deg'] for x in allcross),
     'crossover_range_Hz':[min(x['crossover_Hz'] for x in allcross),max(x['crossover_Hz'] for x in allcross)],
     'cases':cases}
(p/'checks/loop-screen.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps({k:v for k,v in out.items() if k!='cases'},indent=2))
