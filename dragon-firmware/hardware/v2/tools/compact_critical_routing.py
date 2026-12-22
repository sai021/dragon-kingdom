"""Reproducible locked critical routes; remaining nets still require routing.

ECO1 uses two external PGND vias and >=0.45mm ordinary via lands.
See manufacturing notes. Dimensions here are engineering proposals, not an
impedance or thermal qualification by the PCB manufacturer.
"""
def pin(ref,n):
    p=next(p for p in fps[ref].Pads() if p.GetNumber()==str(n))
    return pcb.ToMM(p.GetPosition().x),pcb.ToMM(p.GetPosition().y)
def trace(net,pts,width=.2,layer=pcb.F_Cu):
    for a,z in zip(pts,pts[1:]):
        if a==z:continue
        t=pcb.PCB_TRACK(b);t.SetStart(vec(*a));t.SetEnd(vec(*z));t.SetWidth(pcb.FromMM(width));t.SetLayer(layer);t.SetNet(nets[net]);t.SetLocked(True);b.Add(t)
def via(net,x,y,diam=.6,drill=.3,vip=False):
    v=pcb.PCB_VIA(b);v.SetPosition(vec(x,y));v.SetWidth(pcb.FromMM(diam));v.SetDrill(pcb.FromMM(drill));v.SetViaType(pcb.VIATYPE_THROUGH)
    v.SetLayerPair(pcb.F_Cu,pcb.B_Cu);v.SetNet(nets[net]);v.SetLocked(True)
    if vip:v.SetPrimaryDrillFilledFlag(True);v.SetPrimaryDrillCappedFlag(True)
    b.Add(v);return x,y

# HF input loop and two external PGND vias, outside the solder paste.
trace('VIN_PD',[pin('C21',1),(79.125,68.4),(78.95,68.575),pin('U4',8)],.3)
trace('GND',[pin('C21',2),(77.79,67.815),pin('U4',9)],.35)
for x,y in [(77.65,68.4),(78.25,68.5)]:
    via('GND',x,y,.6,.3)
    trace('GND',[(77.79,68.8),(x,y)],.4)
trace('VIN_PD',[pin('C15',1),(80.3,70.5),(79.42,70.25)],.6)
trace('VIN_PD',[pin('C16',1),pin('C15',1)],.7)
trace('VIN_PD',[pin('C17',1),(86.425,68.8),(81.225,68.8)],.3)
for x,y in [(85.25,70.8),(85.25,71.5),(85.25,67.1),(85.25,66.4),(89.375,67.2)]:
    via('GND',x,y)
trace('GND',[pin('C15',2),(85.25,70.8),(85.25,71.5)],.5)
trace('GND',[pin('C16',2),(85.25,67.1),(85.25,66.4)],.5)
trace('GND',[pin('C17',2),(89.375,67.2)],.5)

# Bootstrap and short SW escape; broaden immediately below the fine-pitch area.
trace('BUCK_BOOT',[pin('U4',7),pin('C18',1)],.2)
# Dedicated broad SW copper is defined in compact_power_routing.py; the
# bootstrap return is a side branch, never the full inductor current path.
trace('BUCK_SW',[pin('C18',2),(77.65,73.3)],.25)

# Quiet feedback island. R30 picks RAW at the first output-capacitor terminal.
trace('BUCK_FB',[pin('U4',2),(75.9,70.25),(75.9,69.25),pin('C20',2)],.15)
trace('BUCK_FB',[(75.9,70.25),(75.9,72.6),pin('R23',1)],.15)
trace('BUCK_FB',[pin('R26',2),(75.9,70.95)],.15)
trace('FB_MID',[pin('R22',2),(71.625,70.95),pin('R26',1)],.15)
trace('BUCK_MODE',[pin('R21',1),(76,67.6),(77.07,68.67),pin('U4',10)],.15)
trace('LED_5V_RAW',[pin('C31',1),(76.925,83.1),pin('R30',1)],.2)
for ref,n,x,y in [('R30',2,72,84.1),('R22',1,69.2,69.25),('C20',1,72.65,69.25)]:
    trace('FB_SENSE',[pin(ref,n),(x,y)],.15);via('FB_SENSE',x,y,.45,.2)
trace('FB_SENSE',[(72,84.1),(69.2,81.3),(69.2,69.25),(72.65,69.25)],.15,pcb.B_Cu)

# AGND has only the physical net-tie connection to the load-return ground.
for ref,n,x,y in [('U4',3,77.1,70.75),('R23',2,72.7,72.6),('C19',2,70.5,74.5),('R21',2,72.7,67.6),('NT1',1,74.75,74.2)]:
    trace('AGND',[pin(ref,n),(x,y)],.15);via('AGND',x,y,.45,.2)
trace('AGND',[(74.75,74.2),(74.75,73.1),(77.1,70.75)],.2,pcb.B_Cu)
trace('AGND',[(72.7,72.6),(73,72.6),(74.6,74.2),(74.75,74.2)],.2,pcb.B_Cu)
trace('AGND',[(70.5,74.5),(70.5,75.5),(73.45,75.5),(74.75,74.2)],.2,pcb.B_Cu)
trace('AGND',[(72.7,67.6),(74.5,67.6),(74.5,70.8),(72.7,72.6)],.2,pcb.B_Cu)
trace('GND',[pin('NT1',2),(76.25,74.35)],.25);via('GND',76.25,74.35,.45,.2)
for ref,n,x,y in [('U4',5,76.5,72.5),('C19',1,73.5,74.5)]:
    trace('BUCK_SS',[pin(ref,n),(x,y)],.15);via('BUCK_SS',x,y,.45,.2)
trace('BUCK_SS',[(76.5,72.5),(73.5,72.5),(73.5,74.5)],.15,pcb.In2_Cu)

# USB full-speed route, with ESD close to the connector and series resistors
# beside the ESP32. The short connector fanout is intentionally asymmetric.
trace('USB_DP_CONN',[pin('J1','A6'),pin('J1','B6')],.15)
trace('USB_DP_CONN',[pin('J1','B6'),(52.25,83),(52.65,82.6),pin('D3',1)],.15)
trace('USB_DM_CONN',[pin('J1','B7'),(51.25,84.65),(52.75,84.65),pin('J1','A7')],.15)
trace('USB_DM_CONN',[pin('J1','A7'),(52.75,83.2),(53.35,82.6),pin('D3',2)],.15)
for net,ref,n,x,y in [('USB_DP_CONN','D3',1,52.3,81.3),('USB_DM_CONN','D3',2,53.7,81.3),
                       ('USB_DP_CONN','R5',1,55.7,64.8),('USB_DM_CONN','R6',1,55.7,63.1)]:
    p=pin(ref,n)
    bend=(x,81.725) if ref=='D3' else (x,p[1])
    trace(net,[p,bend,(x,y)],.15);via(net,x,y)
trace('USB_DP_CONN',[(52.3,81.3),(52.3,80.3),(55.4,77.2),(55.4,65.1),(55.7,64.8)],.15,pcb.B_Cu)
trace('USB_DM_CONN',[(53.7,81.3),(53.7,80.5),(55.8,78.4),(55.8,65.9),(56.3,65.4),(56.3,63.7),(55.7,63.1)],.15,pcb.B_Cu)
trace('USB_DP',[pin('R5',2),(60,64.8),pin('U3',14)],.15)
trace('USB_DM',[pin('R6',2),(60,63.1),pin('U3',13)],.15)
trace('GND',[pin('D3',3),(53,80.75)],.25);via('GND',53,80.75)

exec(compile((P/'tools/compact_power_routing.py').read_text(encoding='utf-8'),
             str(P/'tools/compact_power_routing.py'),'exec'))

# Ground planes are filled after all routes. In1 is reserved for GND; In2 also
# supplies an uninterrupted reference corridor under the bottom USB pair.
outline=[(40.5,40.5),(45.8,40.5),(45.8,46.7),(94.2,46.7),(94.2,40.5),(99.5,40.5),(99.5,89.5),(40.5,89.5)]
for layer in [pcb.F_Cu,pcb.In1_Cu,pcb.In2_Cu,pcb.B_Cu]:
    zone=pcb.ZONE(b);zone.SetLayer(layer);zone.SetNet(nets['GND']);zone.SetLocalClearance(pcb.FromMM(.2))
    zone.SetMinThickness(pcb.FromMM(.15));zone.SetPadConnection(pcb.ZONE_CONNECTION_THERMAL)
    zone.SetThermalReliefGap(pcb.FromMM(.2));zone.SetThermalReliefSpokeWidth(pcb.FromMM(.5))
    poly=zone.Outline();poly.NewOutline()
    for x,y in outline:poly.Append(pcb.FromMM(x),pcb.FromMM(y))
    b.Add(zone)
for fp in fps.values():
    for p in fp.Pads():
        if p.GetAttribute()==pcb.PAD_ATTRIB_SMD:p.SetLocalZoneConnection(pcb.ZONE_CONNECTION_FULL)
z=pcb.ZONE(b);z.SetLayer(pcb.In2_Cu);z.SetIsRuleArea(True);z.SetDoNotAllowTracks(True);z.SetDoNotAllowVias(False);z.SetDoNotAllowZoneFills(False)
poly=z.Outline();poly.NewOutline()
for x,y in [(51.3,82),(54.7,82),(57.2,78),(57.2,62),(54,62),(54,77)]:poly.Append(pcb.FromMM(x),pcb.FromMM(y))
b.Add(z)
pcb.ZONE_FILLER(b).Fill(b.Zones())
print('Locked critical routes added; high-current buses and remaining signals are incomplete.')
