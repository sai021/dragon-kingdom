"""Preliminary IPC-style microstrip estimate; not a field-solver/fab result."""
from pathlib import Path
import json, math
p=Path(__file__).resolve().parents[1]
h=.0994; er=4.1; copper=.035; width=.15; gap=.15
z0=87/math.sqrt(er+1.41)*math.log(5.98*h/(.8*width+copper))
zdiff=2*z0*(1-.48*math.exp(-.96*gap/h))
out={'status':'proposal only - NOT approved routing geometry',
 'source':'https://jlcpcb.com/impedance',
 'candidate':'JLC04161H-3313 published 4-layer 1.6mm, 1oz outer / 0.5oz inner',
 'published_copper_mm':[.035,.0152,.0152,.035],
 'published_dielectric_mm':[.0994,1.265,.0994],
 'dielectric_Dk':[4.1,4.6,4.1],
 'suggested_layer_roles':['components/signals/power pours','continuous GND','power/low-speed','power pours/signals'],
 'screen_geometry_mm':{'width':width,'edge_gap':gap,'copper':copper,'height_to_GND':h},
 'estimated_single_ended_ohm':z0,'estimated_differential_ohm':zdiff,
 'target_differential_ohm':90,'target_tolerance_percent':10,
 'omissions':['soldermask','trapezoidal etched cross-section','frequency dependence','fabrication tolerance','connector/via discontinuities'],
 'power_note':'One-ounce outer copper differs from earlier illustrative 70um example. Use wider/parallel pours and calculate vias; no 15A thermal approval.',
 'next':'Confirm chosen construction and 90-ohm width/gap in fabricator field solver; then encode native stackup and route.'}
(p/'checks/impedance-screen.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps(out,indent=2))
