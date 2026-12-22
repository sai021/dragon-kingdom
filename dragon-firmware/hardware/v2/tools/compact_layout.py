"""60x50mm functional placement draft. No routing/thermal qualification implied.

Connector access, module RF clearance and power-loop component proximity are
explicit. Small-part packing is provisional and must yield to final routing.
"""
requirements=json.loads((P/'requirements.json').read_text())
BW=60;BH=50;X0=40;Y0=40
assert BW<=requirements['board']['maximum_width_mm'] and BH<=requirements['board']['maximum_height_mm']
b=pcb.BOARD();b.SetCopperLayerCount(4)
nets={}
for n in sorted({v for c in components for v in c['nets'].values() if v}):
    net=pcb.NETINFO_ITEM(b,n);b.Add(net);nets[n]=net
def vec(x,y):return pcb.VECTOR2I(pcb.FromMM(x),pcb.FromMM(y))
def line(a,z,layer,width=.15):
    t=pcb.PCB_SHAPE();t.SetShape(pcb.SHAPE_T_SEGMENT);t.SetStart(vec(*a));t.SetEnd(vec(*z));t.SetLayer(layer);t.SetWidth(pcb.FromMM(width));b.Add(t)
def pcbtext(s,x,y,layer=pcb.F_SilkS,size=.8):
    t=pcb.PCB_TEXT(b);t.SetText(s);t.SetPosition(vec(x,y));t.SetTextSize(vec(size,size));t.SetTextThickness(pcb.FromMM(.12));t.SetLayer(layer)
    if layer==pcb.B_SilkS:t.SetMirrored(True)
    b.Add(t)
for a,z in zip([(40,40),(100,40),(100,90),(40,90)],[(100,40),(100,90),(40,90),(40,40)]):line(a,z,pcb.Edge_Cuts)
pcbtext('DRAGON V2 A0-12-ECO1',70,42.1,pcb.B_SilkS,size=.8)
pcbtext('60 x 50 mm / 45 W INPUT',70,44.3,pcb.B_SilkS,size=.8)
fps={}
for c in components:
    fp=pcb.FootprintLoad(str(fpdir),c['fp'].split(':')[1]);assert fp,c['ref']
    fp.SetReference(c['ref']);fp.SetValue(c['value']);fp.SetFPID(pcb.LIB_ID('DragonV2',c['fp'].split(':')[1]));fp.SetUuid(pcb.KIID(c['uuid']))
    path=pcb.KIID_PATH();path.push_back(pcb.KIID(rootuid));path.push_back(pcb.KIID(sheetuids[c['group']]));path.push_back(pcb.KIID(c['uuid']));fp.SetPath(path)
    if c['dnp']:fp.SetAttributes(fp.GetAttributes()|pcb.FP_DNP)
    for pad in fp.Pads():
        n=pad.GetNumber();net=c['nets'].get(n)
        if net:pad.SetNet(nets[net])
        elif n and n not in c['nets']:raise AssertionError((c['ref'],'footprint pin absent from symbol',n))
    fp.Reference().SetLayer(pcb.F_Fab);fp.Reference().SetVisible(True)
    fp.Reference().SetPosition(vec(0,0));fp.Reference().SetTextSize(vec(.6,.6));fp.Reference().SetTextThickness(pcb.FromMM(.1))
    fp.Value().SetVisible(False)
    b.Add(fp);fps[c['ref']]=fp
fixed={
 'U3':(70,53.2,0),'J1':(52,86.9,0),'J3':(93,82,0),'J5':(92.7,69.5,90),
 'J7':(43.7,57,270),'J6':(43.7,71,270),'J8':(96.3,53,90),
 'LDR1':(97,63,90),'SW1':(51.4,78.7,0),'SW2':(52,70,0),'J2':(65,86,90),
 'C1':(59.2,85.7,90),
 'D3':(53,81.65,0),'R5':(57.8,64.8,0),'R6':(57.8,63.1,0),
 'U1':(59.2,71.5,0),'C4':(64.7,67.8,0),'C5':(59.2,67.25,90),'C6':(57.15,67.25,90),
 'L1':(54,53.3,90),'U2':(54.5,60,0),'C8':(57.8,59.525,270),
 'C9':(50,60,180),'C10':(52.9,47.8,180),'C11':(56.6,47.8,0),
 'C13':(58.8,53.5,90),'C14':(59.3,49.2,90),
 'U6':(53.8,64.7,0),'C61':(51.2,64,270),
 'R18':(48.8,50.9,0),'C45':(48.3,53.6,270),'R67':(48.8,49.2,0),
 'R19':(48.6,56.4,0),'R68':(48.55,63.5,0),'R69':(48.55,65.2,0),
 'U12':(86,56,0),'C65':(89,56,90),
 'U4':(78,70.5,0),'L2':(78.4,78.25,270),
 'C21':(78.35,67.6,180),'C15':(82.7,70.5,0),'C16':(82.7,67.1,0),'C17':(87.9,69,0),
 'C18':(78.1,73.3,180),'R21':(74.2,67.6,180),'C20':(74.2,69.25,0),
 'R26':(74.2,70.95,0),'R23':(74.2,72.6,180),'R22':(70.8,69.25,0),
 'NT1':(75.75,73.7,0),'C19':(72,74.5,180),'R30':(72.5,83.1,180),
 'C31':(78.4,84.2,0),'C32':(83.5,84.2,0),'C33':(88.4,87,90),
 'C34':(73.5,86.5,0),'C35':(78.4,87.7,0),'C36':(83.5,87.7,0),
 'U9':(88.3,75.3,0),'U14':(65.2,80,0),'D1':(60.8,81.8,0),'F1':(59.6,77.5,0),
 'C48':(87.4,72.4,90),'C49':(89.75,72.4,90),
 'U7':(96.5,74.5,0),'R48':(91.4,75.1,0),'C47':(91.4,76.7,0),'R51':(92.4,73.5,0),
 'R53':(84.7,73.05,0),'R73':(84.7,74.65,0),'R54':(84.7,76.25,180),
 'R50':(84.7,77.85,0),'R49':(84.7,79.45,0),'R52':(84.7,81.05,0),
 'R61':(65.3,75.5,0),'R62':(65.3,77.25,0),
 'R63':(68.5,77.65,0),'R64':(68.5,76,0),'R65':(68.5,79.2,0),
 'C58':(68.5,80.8,0),'C59':(65.2,82.575,0),'C60':(68.95,82.575,0),
 'R66':(68.5,74.4,0),
 'TP1':(43.5,87,0),'TP2':(91.8,60.7,0),'TP3':(82.3,56.8,0),'TP4':(96,88.45,0),
 'TP5':(68,68.2,0),'TP6':(54.8,74,0),'TP7':(91.8,58.3,0),'TP8':(63.1,73.5,0),
 'TH1':(71.8,79.3,0),'TP9':(83,59.5,0),
 'C41':(85.75,59.75,0),'C42':(88.5,82.25,0),'C43':(81.5,48.0,0),
 'C44':(84.75,49.75,0),'C46':(88.0,49.75,0),'C51':(90.0,64.0,0),
 'C62':(81.5,53.25,0),'C63':(81.5,51.5,0),'C64':(84.75,64.5,0),
 'D4':(57.5,80.5,0),'R11':(71.75,77.5,0),'R13':(72.25,81.0,0),
 'R14':(43.5,78.25,0),'R15':(70.75,67.5,0),'R20':(81.5,64.5,0),
 'R24':(81.5,62.75,0),'R32':(84.75,62.75,0),'R36':(89.0,65.75,0),
 'R37':(84.75,53.25,0),'R38':(93.25,64.0,0),'R39':(89.0,62.25,0),
 'R4':(50.25,75.0,0),'R40':(81.5,49.75,0),'R41':(84.75,51.5,0),
 'R42':(84.75,48.0,0),'R43':(88.0,53.25,0),'R44':(88.0,51.5,0),
 'R45':(89.0,58.75,0),'R56':(89.0,60.5,0),'R7':(64.25,71.0,0),
 'R70':(45.75,48.75,0),'R71':(42.5,48.75,0),'R8':(69.0,72.25,0),
 'R9':(46.75,78.25,0),
}
for ref,(x,y,a) in fixed.items():
    fp=fps[ref];fp.SetPosition(vec(x,y));fp.SetOrientationDegrees(a)
def bounds(fp):
    if fp.GetReference()=='U3':
        q=fp.GetPosition();x=pcb.ToMM(q.x);y=pcb.ToMM(q.y)
        return x-9.75,y-13.2,x+9.75,y+13.45
    r=fp.GetBoundingBox(False,False)
    return tuple(pcb.ToMM(v) for v in [r.GetLeft(),r.GetTop(),r.GetRight(),r.GetBottom()])
def overlaps(a,z,gap=.05):return not(a[2]+gap<=z[0] or z[2]+gap<=a[0] or a[3]+gap<=z[1] or z[3]+gap<=a[1])
holes=[(43,82),(97,44)] # Provisional M2 datums; actual side-post locations unverified.
for i,ref in enumerate(fixed):
    for other in list(fixed)[i+1:]:
        assert not overlaps(bounds(fps[ref]),bounds(fps[other]),0),(ref,other,'fixed placement envelopes overlap')
occupied=[bounds(fps[r]) for r in fixed]
occupied += [(x-2.8,y-2.8,x+2.8,y+2.8) for x,y in holes]
occupied += [(46,40,94,46.5)]
# Reserve through-via banks and main power escapes before packing small parts.
# Fixed components define the island; ordinary automatic parts must yield.
occupied += [(86.7,76.55,89.4,81.4),(73.9,81.75,78.5,82.65),
             (62.2,80.2,63.35,83.25),(67.3,83.1,68.7,84.3),
             (50.2,67.05,51.35,68.1),(69.9,85.85,71.2,87.15),
             (81.5,81.7,83.25,82.7),(86,87.9,86.8,89.0)]
occupied += [(86.3,76.4,89.9,79.2)]
occupied += [(84,65.8,85.9,68),(84.6,70.2,85.9,72.1),(88.8,66.6,90,69.5)]
occupied += [(49.05,81.1,50.25,82.95),(53.8,81.95,55.65,83.0),
             (56.55,75.4,58.4,76.65),(58.6,88.4,59.8,89.4),(68.4,83.4,69.6,84.6)]
occupied += [(57.9,58.45,59.85,59.75)]
occupied += [(46.65,60.3,47.75,61.4),(47.7,47.25,48.8,48.35),
             (47.7,53.25,48.8,54.35),(59.55,48.65,60.65,49.75),
             (51.75,50.15,52.85,51.25),(52.75,62.5,53.65,63.2),
             (54.075,59.9,56.525,60.8),(91.65,75.45,92.8,76.4),(89.75,75.25,90.65,76.15)]
occupied += [(55.45,66.025,56.35,66.925),(59.75,66.025,60.65,66.925)]
occupied += [(54.4,66.15,55.3,67.05)]
probe_labels={'TP1':(43.5,88.7),'TP2':(93.5,62.2),'TP3':(81.7,54.9),'TP4':(93.3,88.7),
              'TP5':(68,69.9),'TP6':(54.8,75.8),'TP7':(91.5,56.5),'TP8':(60.8,74.9),'TP9':(83,61.3)}
for ref,(x,y) in probe_labels.items():
    occupied.append((x-1.2,y-.6,x+1.2,y+.6));pcbtext(ref,x,y)
# Functional regions determine preferences; this does not replace hand placement
# of the switching loop/quiet feedback during routing.
areas={'01-usb-entry':(62,80),'02-pd-control':(58,80),'03-controller':(56,61),
       '04-led-converter':(73,70),'06-led-output':(90,79),'07-peripherals':(52,60),'08-output-protection':(89,73)}
grid=[(x/4,y/4) for x in range(163,397) for y in range(187,357)]
movable=[c for c in components if c['ref'] not in fixed]
movable.sort(key=lambda c:-(bounds(fps[c['ref']])[2]-bounds(fps[c['ref']])[0])*(bounds(fps[c['ref']])[3]-bounds(fps[c['ref']])[1]))
for c in movable:
    fp=fps[c['ref']];px,py=areas[c['group']]
    if c['ref'] in ['R67','R68','R69','R70','R71','C61','C62','C63','C64']:px,py=53.8,64.4
    fp.SetPosition(vec(px,py))
    candidates=sorted(grid,key=lambda q:(q[0]-px)**2+(q[1]-py)**2)
    placed=False
    for angle in [0,90]:
        fp.SetOrientationDegrees(angle);l,t,r,bt=bounds(fp);off=(l-px,t-py,r-px,bt-py)
        for x,y in candidates:
            trial=x+off[0],y+off[1],x+off[2],y+off[3]
            if trial[0]<40.6 or trial[1]<46.7 or trial[2]>99.4 or trial[3]>89.4:continue
            if any(overlaps(trial,z) for z in occupied):continue
            fp.SetPosition(vec(x,y));occupied.append(trial);placed=True;break
        if placed:break
    if not placed:raise RuntimeError('No compact space for '+c['ref'])
for c in components:
    ref=c['ref']
    if not ref.startswith('J'):continue
    if ref=='J5':
        pcbtext(ref,96.6,64.75);occupied.append((95.8,64.15,97.4,65.35));continue
    l,t,r,bt=bounds(fps[ref]);cx=(l+r)/2;cy=(t+bt)/2;width=.8*len(ref)
    for x,y in sorted(grid,key=lambda q:(q[0]-cx)**2+(q[1]-cy)**2):
        trial=x-width/2,y-.6,x+width/2,y+.6
        if trial[0]<40.6 or trial[2]>99.4 or trial[1]<46.7 or trial[3]>89.4:continue
        if any(overlaps(trial,z,.2) for z in occupied):continue
        pcbtext(ref,x,y);occupied.append(trial);break
    else:raise RuntimeError('No compact silk space for '+ref)
for i,(x,y) in enumerate(holes,1):
    fp=pcb.FootprintLoad(str(K/'footprints/MountingHole.pretty'),'MountingHole_2.2mm_M2')
    fp.SetReference('H'+str(i));fp.SetValue('PROVISIONAL M2');fp.SetPosition(vec(x,y));fp.Reference().SetVisible(False);fp.Value().SetVisible(False);b.Add(fp)
z=pcb.ZONE(b);z.SetIsRuleArea(True);z.SetDoNotAllowTracks(True);z.SetDoNotAllowVias(True);z.SetDoNotAllowZoneFills(True)
layers=pcb.LSET();[layers.AddLayer(l) for l in [pcb.F_Cu,pcb.In1_Cu,pcb.In2_Cu,pcb.B_Cu]];z.SetLayerSet(layers)
poly=z.Outline();poly.NewOutline()
for x,y in [(46,40),(94,40),(94,46.5),(46,46.5)]:poly.Append(pcb.FromMM(x),pcb.FromMM(y))
b.Add(z)
