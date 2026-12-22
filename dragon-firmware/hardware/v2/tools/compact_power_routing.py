"""Locked power routing proposals. Native DRC and pilot thermal checks required.

RAW and protected LED current use broad bottom copper, with six external
0.30 mm drill vias at each complete layer transfer. Ordinary vias here are
outside solder paste; only the separately declared U4 PGND vias require VIP.
"""
def power_zone(net,layer,points):
    z=pcb.ZONE(b);z.SetLayer(layer);z.SetNet(nets[net]);z.SetAssignedPriority(10)
    z.SetLocalClearance(pcb.FromMM(.2));z.SetMinThickness(pcb.FromMM(.15))
    z.SetPadConnection(pcb.ZONE_CONNECTION_FULL)
    poly=z.Outline();poly.NewOutline()
    for x,y in points:poly.Append(pcb.FromMM(x),pcb.FromMM(y))
    b.Add(z)

power_zone('BUCK_SW',pcb.F_Cu,[(78.245,71.3),(78.495,71.3),
    (78.495,72.3),(78.15,72.7),(78.15,74.25),(79.8,75),
    (79.8,76.7),(76.9,76.7),(76.9,74.7),(77.45,74.1),
    (77.45,72.4),(77.55,71.4)])

# Two independent WCSP power columns escape below the outer signal rows.
# Broad flares feed compact 2x3 arrays rather than a long, serial via chain.
# Current sharing is still unequal; six vias are not six guaranteed 1.2 A paths.
for n in [5,12]:trace('LED_5V_RAW',[pin('U9',n),(87.824,76.45)],.28)
for n in [6,11]:trace('LED_5V',[pin('U9',n),(88.776,76.45)],.28)
power_zone('LED_5V_RAW',pcb.F_Cu,[(87.68,76.35),(87.96,76.35),
    (87.96,78.95),(86.6,78.95),(86.6,77.05)])
power_zone('LED_5V',pcb.F_Cu,[(88.636,76.35),(88.916,76.35),
    (89.6,77.05),(89.6,78.95),(88.3,78.95),(88.3,77.05)])
for y in [77.2,77.9,78.6]:
    for x in [86.9,87.6]:via('LED_5V_RAW',x,y)
    for x in [88.6,89.3]:via('LED_5V',x,y)

# The inductor-to-first-reservoir copper is top-side and deliberately broad.
power_zone('LED_5V_RAW',pcb.F_Cu,[(75.4,79.8),(81.3,79.8),(81.3,81.9),
    (78.2,83.2),(78.2,85.3),(75.7,85.3),(75.7,83),(74.2,82.7),(74.2,81.8)])
trace('LED_5V_RAW',[(74.5,82.55),(78,82.55)],.7)
for x in [74.5,75.2,75.9,76.6,77.3,78.0]:via('LED_5V_RAW',x,82.55)
power_zone('LED_5V_RAW',pcb.B_Cu,[(74,81.5),(81.8,81.5),(85.6,77),
    (88,77),(88,81),(84.5,85.5),(89.8,85.5),(89.8,89.3),(71,89.3),(71,85.6),(74,85.6)])
power_zone('LED_5V',pcb.B_Cu,[(88.35,77),(89.2,77),(94.5,80),
    (94.5,83.8),(91.5,83.8),(88.35,81.2)])
# J3 is through-hole and joins the broad bottom output directly.

# Broad logic distribution above the power island. In1 remains GND and the
# separate In2 ground-reference corridor under bottom USB remains unchanged.
power_zone('+3V3',pcb.B_Cu,[(40.6,46.7),(99.4,46.7),(99.4,66.5),(40.6,66.5)])
power_zone('+3V3',pcb.F_Cu,[(53.2,47.4),(56.3,47.4),(56.3,51),(53.2,51)])
for x in [54.5,55.2]:via('+3V3',x,49)
# Quiet regulator sensing and cap-bank/ESP supply fanout to the broad plane.
trace('+3V3',[pin('U2',1),(52.8,59.05),(52.8,58.2)],.15);via('+3V3',52.8,58.2,.45,.2)
trace('+3V3',[(52.8,58.2),(52.8,56.9)],.2,pcb.B_Cu)
trace('GND',[pin('C10',2),(50.9,47.8)],.5);via('GND',50.9,47.8)
trace('GND',[pin('C11',2),(58.65,47.1)],.4);via('GND',58.65,47.1)
trace('+3V3',[pin('C13',1),(59.8,54.45)],.3);via('+3V3',59.8,54.45,.45,.2)
trace('GND',[pin('C13',2),(57.8,52.55)],.3);via('GND',57.8,52.55,.45,.2)
trace('+3V3',[pin('C14',1),(60.1,49.975),(60.1,49.21),pin('U3',2)],.3);via('+3V3',60.1,49.21,.45,.2)
trace('GND',[pin('C14',2),(60.1,48)],.3);via('GND',60.1,48,.45,.2)
trace('+3V3',[pin('U6',16),(53.18,62.88)],.2);via('+3V3',53.18,62.88,.45,.2)
trace('+3V3',[pin('C61',1),(52.3,63.225),(52.7,63.5),pin('U6',16)],.15)
trace('GND',[pin('C61',2),(50.3,64.775)],.3);via('GND',50.3,64.775,.45,.2)
trace('+3V3',[pin('C45',1),(49.3,52.65)],.3);via('+3V3',49.3,52.65,.45,.2)
trace('GND',[pin('C45',2),(49.3,54.55)],.3);via('GND',49.3,54.55,.45,.2)

# Local output protection support: isolated ILM branches leave the local
# current-set node through R51, and dVdt is on the signal side of the IC.
trace('EFUSE_IMON',[pin('U9',9),(90.15,75.075),pin('R48',1)],.15)
trace('EFUSE_IMON',[(90.15,75.075),(90.575,74.65),pin('R51',1)],.15)
trace('EFUSE_DVDT',[pin('U9',7),(89.36,76.4),(90,76.7),pin('C47',1)],.15)
trace('GND',[pin('U9',8),(89.9,75.525),(89.9,75.9),(92.225,75.95)],.15)
trace('GND',[pin('R48',2),(92.225,75.95),pin('C47',2)],.3);via('GND',92.225,75.95)
trace('EFUSE_OV_TOP',[pin('R53',2),(85.525,73.85),(83.875,73.85),pin('R73',1)],.15)
trace('EFUSE_OVLO',[pin('R73',2),(86,75.075),pin('U9',2)],.15)
trace('EFUSE_OVLO',[pin('R73',2),pin('R54',1)],.15)

# Input ILM isolation occurs at U14, before the long filtered telemetry run.
trace('FRONT_IMON',[pin('U14',9),(66.9,79.775),pin('R65',1)],.15)
trace('FRONT_IMON',[pin('R65',1),(66.825,78.35),(66.825,74.4),pin('R66',1)],.15)

# Internal PD-regulator bypasses are immediately north of their pins, with
# independent short ground drops. No signal runs through the capacitor return.
trace('PD_1V2',[pin('C5',1),(59.45,68.65),pin('U1',21)],.15)
trace('PD_2V7',[pin('C6',1),(58.45,68.65),pin('U1',23)],.15)
trace('GND',[pin('C5',2),(60.2,66.475)],.25);via('GND',60.2,66.475,.45,.2)
trace('GND',[pin('C6',2),(55.9,66.475),(55.775,66.6),(54.85,66.6)],.15)
via('GND',54.85,66.6,.45,.2)

# Input eFuse: two-via IN/OUT transfers and a dedicated inner VIN trunk.
trace('VIN_PD',[pin('U14',6),(65.45,78.3),(66.2,78.3)],.25)
for x in [65.45,66.2]:via('VIN_PD',x,78.3)
trace('VIN_PD',[(65.45,78.3),(70.5,78.3),(73,80.8),(82.2,80.8),(82.2,73),(80.3,71.2)],1.2,pcb.In2_Cu)
for y in [70.5,71.2]:via('VIN_PD',80.3,y)
trace('VIN_PD',[(80.3,70.5),(80.3,71.2)],.7,pcb.In2_Cu)
trace('VIN_PD',[(80.3,70.5),pin('C15',1)],.7)
trace('VIN_PD',[(80.3,71.2),(80.3,70.5)],.7)
trace('VBUS_FUSED',[pin('U14',5),(64.95,81.65),(63.4,81.65),pin('C59',1)],.25)
for x in [63.4,64.95]:via('VBUS_FUSED',x,81.65)
power_zone('VBUS_FUSED',pcb.B_Cu,[(61.9,76.5),(64,76.5),(65.1,78),
    (65.1,82.1),(61.9,83)])
trace('VBUS_FUSED',[pin('F1',2),(62.055,80)],1.2)
trace('VBUS_FUSED',[(62.055,80),pin('D1',6),pin('D1',5),pin('D1',4)],.5)
trace('VBUS_FUSED',[(62.55,80.7),(62.55,82.8)],.7)
for y in [80.7,81.4,82.1,82.8]:via('VBUS_FUSED',62.55,y)
trace('VBUS_FUSED',[pin('D1',6),(62.55,81.15)],.4)

# Local input/output bypasses use short stubs; the main load uses via banks.
trace('VIN_PD',[pin('C60',1),(68,82.9),(68.8,83.7),(69,84)],.5);via('VIN_PD',69,84)
trace('VIN_PD',[(69,84),(67,82),(67,78.3),(66.2,78.3)],.7,pcb.In2_Cu)
for ref,n,x,y in [('C48',1,87.1,74.05),('C49',1,89.8,74.05)]:
    net='LED_5V_RAW' if ref=='C48' else 'LED_5V'
    trace(net,[pin(ref,n),(x,y)],.25);via(net,x,y,.45,.2)
trace('LED_5V_RAW',[(87.1,74.05),(86.5,74.5),(86.5,76.7),(87.5,77.7)],.4,pcb.B_Cu)
trace('LED_5V',[(89.8,74.05),(90.3,74.4),(90.3,78.3),(88.7,79.9)],.4,pcb.B_Cu)

# Local 3.3 V converter switch/bootstrap/input island. Its separate output
# distribution is a low-current route; the LED path never passes through it.
power_zone('LOGIC_SW',pcb.F_Cu,[(54.1,56.6),(54.9,56.6),(54.9,59.6),(55.7,59.6),(55.7,60.325),(54.1,60.325)])
trace('LOGIC_SW',[pin('U2',5),(56.6,60.3),pin('C8',2)],.4)
trace('LOGIC_BST',[pin('U2',6),(56.2,59.05),(56.5,58.75),pin('C8',1)],.2)
trace('VIN_PD',[pin('C9',1),(52.3,60),(52.3,60.95),pin('U2',3)],.5)
trace('VIN_PD',[pin('U2',2),pin('U2',3)],.3)
trace('GND',[pin('U2',4),(56.5,61.4),(57.2,61.4)],.5)
for x,y in [(56.5,61.4),(57.2,61.4),(47.3,59.65),(47.3,60.35)]:via('GND',x,y)
trace('GND',[pin('C9',2),(47.3,60),(47.3,59.65)],.6)
trace('GND',[(47.3,60),(47.3,60.35)],.6)

# Remaining RAW reservoir branches. Vias sit outside the paste apertures.
trace('LED_5V_RAW',[pin('C32',1),(82.025,82.55),(82.725,82.55)],.6)
for x in [82.025,82.725]:via('LED_5V_RAW',x,82.55)
trace('LED_5V_RAW',[pin('C34',1),(70.65,86.5)],.6);via('LED_5V_RAW',70.65,86.5)
trace('LED_5V_RAW',[(70.65,86.5),(72,86.5)],.6,pcb.B_Cu)
for ref,x in [('C35',76.925),('C36',82.025)]:
    trace('LED_5V_RAW',[pin(ref,1),(x,86)],.6);via('LED_5V_RAW',x,86)
trace('LED_5V_RAW',[pin('C33',1),(86.4,88.475)],.6);via('LED_5V_RAW',86.4,88.475)
for p in fps['J3'].Pads():p.SetLocalZoneConnection(pcb.ZONE_CONNECTION_FULL)

# USB 3 A main input: both VBUS contact groups feed the fuse independently.
# The bottom bus passes above the shield stakes and below the data vias.
trace('VBUS_RAW',[pin('J1','A4'),(49.65,82.4),(49.65,81.7)],.4)
trace('VBUS_RAW',[pin('J1','A9'),(54.35,82.4),(55.05,82.4)],.4)
for x,y in [(49.65,82.4),(49.65,81.7),(54.35,82.4),(55.05,82.4)]:via('VBUS_RAW',x,y)
trace('VBUS_RAW',[(49.65,81.7),(49.65,82.4),(55.05,82.4),(55.8,81.5)],.8,pcb.B_Cu)
trace('VBUS_RAW',[(55.8,81.5),(58.5,81.5),(58.5,76),(57.145,75.6)],1.2,pcb.B_Cu)
trace('VBUS_RAW',[pin('F1',1),(57.145,75.6),(57.845,75.6)],.8)
for x in [57.145,57.845]:via('VBUS_RAW',x,75.6)
trace('VBUS_RAW',[pin('C1',1),(59.2,89)],.6);via('VBUS_RAW',59.2,89)
trace('VBUS_RAW',[(59.2,89),(59.2,82.2),(58.5,81.5)],.8,pcb.B_Cu)

print('Power-route proposals added; branches and remaining signals need completion.')
