"""Generate V2 A0 native KiCad design. No fabrication release is implied.

Run using KiCad's Python (pcbnew) with sexpdata on PYTHONPATH.
Local libraries are copied, not referenced through absolute user paths.
"""
from pathlib import Path
import argparse, copy, csv, json, math, re, uuid, sys
sys.path.insert(0, str(Path(__file__).resolve().parents[4]/'.tools/v2-python'))
import sexpdata as sx
import pcbnew as pcb

P = Path(__file__).resolve().parents[1]
ROOT = P.parents[2]
ap = argparse.ArgumentParser()
ap.add_argument('--kicad-root', type=Path, default=ROOT/'.tools/KiCad/10.0')
ap.add_argument('--replace-generated', action='store_true')
ap.add_argument('--route-critical', action='store_true',help='Add reproducible locked critical routing;does not complete remaining routing')
ap.add_argument('--discard-promoted-routing',action='store_true',help='Explicitly discard a promoted routed PCB only after preserving it elsewhere')
args = ap.parse_args()
K = args.kicad_root/'share/kicad'
OUT = P/'kicad'
OUT.mkdir(exist_ok=True)
if (OUT/'Dragon-V2.kicad_pcb').exists() and not args.replace_generated:
    raise SystemExit('Existing design protected. Use --replace-generated only after preserving manual edits.')
if (P/'checks/routed-candidate-promoted.json').exists() and not args.discard_promoted_routing:
    raise SystemExit('Promoted routing is protected. Preserve the routed PCB and use --discard-promoted-routing only for an intentional fresh rebuild.')
S = sx.Symbol
def tag(x): return str(x[0]) if isinstance(x,list) and x else ''
def kids(x,t): return [a for a in x if tag(a)==t]
def kid(x,t): return next(a for a in x if tag(a)==t)
def uid(s): return str(uuid.uuid5(uuid.NAMESPACE_URL,'dragon-v2-a0/'+s))
def q(s): return json.dumps(str(s))
def eff(size=1.27,more=''): return f'(effects (font (size {size} {size})) {more})'
rawlibs={}; symbols={}; components=[]; usedfp={}

def library(lib):
    if lib not in rawlibs:
        rawlibs[lib]={a[1]:a for a in kids(sx.loads((K/'symbols'/f'{lib}.kicad_sym').read_text(encoding='utf-8')),'symbol')}
    return rawlibs[lib]

def resolve(lib,name):
    a=copy.deepcopy(library(lib)[name])
    if kids(a,'extends'):
        parent=kid(a,'extends')[1]; b=resolve(lib,parent)
        props={x[1]:x for x in kids(b,'property')}
        props.update({x[1]:x for x in kids(a,'property')})
        a=[S('symbol'),name]+[x for x in b[2:] if tag(x) not in ('property','symbol')]+list(props.values())+copy.deepcopy(kids(b,'symbol'))
        for u in kids(a,'symbol'): u[1]=str(u[1]).replace(parent+'_',name+'_',1)
    return a

def sym(libid):
    if libid not in symbols:
        lib,name=libid.split(':'); a=resolve(lib,name)
        # Remove KiCad-10-only presentation attributes; generated format is KiCad 9.
        a=[x for x in a if tag(x) not in ('embedded_fonts','in_pos_files','duplicate_pin_numbers_are_jumpers')]
        symbols[libid]=a
    return symbols[libid]

def custom(name,pins,fp,ds):
    # Explicit datasheet pin numbers. Pin positions only affect drawing, not footprint mapping.
    left=pins[:math.ceil(len(pins)/2)]; right=pins[len(left):]
    h=(len(left)+1)*2.54/2; w=15.24
    s=f'(symbol {q(name)} (in_bom yes) (on_board yes) (property "Reference" "U" (at 0 {h+5.08} 0) {eff()}) (property "Value" {q(name)} (at 0 {h+2.54} 0) {eff()}) (property "Footprint" {q(fp)} (at 0 0 0) {eff(more="(hide yes)")}) (property "Datasheet" {q(ds)} (at 0 0 0) {eff(more="(hide yes)")}) (symbol {q(name+"_0_1")} (rectangle (start {-w} {h}) (end {w} {-h}) (stroke (width 0.254) (type default)) (fill (type background)))) (symbol {q(name+"_1_1")} '
    for side,ps in [(-1,left),(1,right)]:
        for i,(num,n,typ) in enumerate(ps):
            y=h-2.54*(i+1)
            s+=f'(pin {typ} line (at {side*(w+2.54)} {y} {0 if side<0 else 180}) (length 2.54) (name {q(n)} {eff(1.0)}) (number {q(num)} {eff(1.0)}))'
    symbols['DragonV2:'+name]=sx.loads(s+'))')

def pininfo(libid):
    return [p for u in kids(sym(libid),'symbol') for p in kids(u,'pin')]
def fpdefault(libid):
    return next((x[2] for x in kids(sym(libid),'property') if x[1]=='Footprint'),'')

def add(ref,libid,value,nets,group,fp=None,mpn='',note='',dnp=False):
    a=sym(libid); pins=pininfo(libid); nums={str(kid(p,'number')[1]) for p in pins}
    nets={str(n):v for n,v in nets.items()}
    assert set(nets)<=nums,(ref,set(nets)-nums)
    c=dict(ref=ref,lib=libid,value=value,nets={n:nets.get(n) for n in nums},group=group,fp=fp or fpdefault(libid),mpn=mpn,note=note,dnp=dnp,uuid=uid(ref))
    assert c['fp'],ref
    assert not any(x['ref']==ref for x in components),ref
    components.append(c); return c

def two(ref,value,a,b,group,kind='R',fp=None,mpn='',note='',dnp=False):
    fps={'R':'Resistor_SMD:R_0603_1608Metric','C':'Capacitor_SMD:C_0603_1608Metric','L':'Inductor_SMD:L_0603_1608Metric','D':'Diode_SMD:D_SOD-123','D_Schottky':'Diode_SMD:D_SOD-123','D_TVS':'Diode_SMD:D_SMB','D_Zener':'Diode_SMD:D_SOD-123','Fuse':'Fuse:Fuse_1812_4532Metric','Thermistor_NTC':'Resistor_SMD:R_0603_1608Metric'}
    return add(ref,'Device:'+kind,value,{1:a,2:b},group,fp or fps[kind],mpn,note,dnp)
def cap(ref,value,rail,group,fp=None):return two(ref,value,rail,'GND',group,'C',fp)
def conn(ref,name,nets,group,fp,note=''):
    return add(ref,f'Connector_Generic:Conn_01x{len(nets):02d}',name,dict(enumerate(nets,1)),group,fp,note=note)
R0805='Resistor_SMD:R_0805_2012Metric'; C0805='Capacitor_SMD:C_0805_2012Metric'; C1210='Capacitor_SMD:C_1210_3225Metric'

# A0-12 replaces the superseded15A population; common CAD construction stays here.
exec(compile((P/'tools/compact_components.py').read_text(encoding='utf-8'),
             str(P/'tools/compact_components.py'),'exec'))

# Sourced exact passive selections. Bias/thermal screening is still required.
for c in components:
    if c['lib']=='Device:R' and c['fp']=='Resistor_SMD:R_0603_1608Metric' and not c['mpn']:
        c['mpn']={'10k':'0603WAF1002T5E','10k 1%':'0603WAF1002T5E','100k':'0603WAF1003T5E','4.7k':'0603WAF4701T5E','19.1k 1%':'0603WAF1912T5E'}.get(c['value'],'')
    if c['lib']=='Device:C' and c['fp']=='Capacitor_SMD:C_0603_1608Metric' and c['value'].split()[0]=='100n':
        c['mpn']='CC0603KRX7R9BB104'
    if c['lib']=='Device:C' and c['fp']==C0805:
        if c['value'] in ['22u 10V','22u 25V X5R']:c['value']='22u 25V X5R';c['mpn']='CL21A226MAYNNNE'
        elif c['value'] in ['10u 10V','10u 25V X5R']:c['value']='10u 25V X5R';c['mpn']='CL21A106KAYNNNE'
    if c['lib']=='Device:C' and c['value']=='1u':c['mpn']='CL10B105KA8NNNC'
    if c['lib']=='Device:C' and c['fp']==C0805 and c['value']=='1u 50V':c['mpn']='CL21B105KBFNNNE'
    if c['lib']=='Device:C' and c['fp']==C1210:
        if c['value']=='4.7u 50V X7R':c['mpn']='GRM32ER71H475KA88L'
        elif c['value']=='10u 50V':c['mpn']='CL32B106KBJNNNE'
        elif c['value']=='47u 10V X7R':c['mpn']='GRM32ER71A476KE15L'

source_document=json.loads((P/'lcsc-compact-sourcing.json').read_text())
for ref, selection in source_document.get('reference_selections', {}).items():
    c=next(c for c in components if c['ref']==ref)
    assert c['value']==selection['expected_value'], (ref, 'selection value changed')
    assert c['fp']==selection['expected_footprint'], (ref, 'selection package changed')
    c['mpn']=selection['mpn']
source_data=source_document['parts']
for c in components:c['lcsc']=source_data.get(c['mpn'],{}).get('lcsc','')

# ERC flags identify passive power paths through switches, filters and inductors.
# They do not represent extra physical components or assert electrical validation.
sym('power:PWR_FLAG')
# Write local libraries and references. Board/schematic use the same names and UUIDs.
for c in components:
    lib,name=c['fp'].split(':'); src=(P/'source-footprints'/f'{name}.kicad_mod') if lib=='Local' else K/'footprints'/f'{lib}.pretty'/f'{name}.kicad_mod'
    if not src.exists():raise FileNotFoundError(f'{c["ref"]}: {src}')
    localname=lib+'__'+name
    if localname not in usedfp:
        data=src.read_text(encoding='utf-8')
        # Strip non-portable 3D links; keep local CAD independently usable.
        a=sx.loads(data); a[1]=localname; a=[x for x in a if tag(x)!='model']
        # Use the instance Reference field on Fab once, avoiding duplicate REF text.
        a=[x for x in a if not(tag(x)=='fp_text' and len(x)>2 and x[1]=='user' and x[2]=='${REFERENCE}')]
        if lib=='Connector_JST' and name.startswith('JST_GH_'):
            for item in kids(a,'pad'):
                if item[1]=='MP':item[1]=''
        # Preserve manufacturer/library orientation and polarity silkscreen.
        if c['ref']=='J1':
            # Body overhang is shown in Fab; trim only silk to the chosen PCB edge.
            for item in list(a):
                if tag(item)!='fp_line' or kid(item,'layer')[1]!='F.SilkS':continue
                start=kid(item,'start');end=kid(item,'end');limit=2.5
                if float(start[2])>limit and float(end[2])>limit:a.remove(item);continue
                if float(start[2])>limit or float(end[2])>limit:
                    high,low=(start,end) if float(start[2])>limit else (end,start)
                    high[1]=float(low[1])+(float(high[1])-float(low[1]))*(limit-float(low[2]))/(float(high[2])-float(low[2]))
                    high[2]=limit
        usedfp[localname]=sx.dumps(a)
    c['source_fp']=c['fp'];c['fp']='DragonV2:'+localname
fpdir=OUT/'DragonV2.pretty';fpdir.mkdir(exist_ok=True)
for name,data in usedfp.items():(fpdir/f'{name}.kicad_mod').write_text(data,encoding='utf-8')
for c in components:
    c['local_lib']=c['lib'].replace(':','__')
local=[]
for libid,a0 in symbols.items():
    a=copy.deepcopy(a0); old=a[1];new=libid.replace(':','__');a[1]=new
    for u in kids(a,'symbol'):u[1]=str(u[1]).replace(old+'_',new+'_',1)
    local.append(sx.dumps(a))
(OUT/'DragonV2.kicad_sym').write_text('(kicad_symbol_lib (version 20241209) (generator "dragon_v2")\n'+'\n'.join(local)+')',encoding='utf-8')
(OUT/'sym-lib-table').write_text('(sym_lib_table (version 7) (lib (name "DragonV2")(type "KiCad")(uri "${KIPRJMOD}/DragonV2.kicad_sym")(options "")(descr "Local symbols; see LIBRARY-NOTICES.md")))')
(OUT/'fp-lib-table').write_text('(fp_lib_table (version 7) (lib (name "DragonV2")(type "KiCad")(uri "${KIPRJMOD}/DragonV2.pretty")(options "")(descr "Local footprints; see LIBRARY-NOTICES.md")))')

rootuid=uid('root'); groups=sorted({c['group'] for c in components}); sheetuids={g:uid('sheet/'+g) for g in groups}
def text(x,y,s,size=1.5):return f'(text {q(s)} (at {x} {y} 0) {eff(size,"(justify left bottom)")} (uuid {uid("text/"+str(x)+str(y)+s)}))'
def header(id,title,paper='A2'):
    return f'(kicad_sch (version 20250114) (generator "dragon_v2") (uuid {id}) (paper "{paper}") (title_block (title {q(title)}) (date "2026-10-29") (rev "A0 ENGINEERING - NOT FOR MANUFACTURE") (company "Dragon Kingdom"))'
for page,g in enumerate(groups,2):
    cs=[c for c in components if c['group']==g]; objects=[]; required={c['lib'] for c in cs}
    embedded=[]
    if g=='03-controller': required.add('power:PWR_FLAG')
    for libid in required:
        a=copy.deepcopy(symbols[libid]);old=a[1];name=libid.replace(':','__');a[1]='DragonV2:'+name
        for u in kids(a,'symbol'):u[1]=str(u[1]).replace(old+'_',name+'_',1)
        embedded.append(sx.dumps(a))
    objects.append(text(15,17,g.replace('-',' ').upper(),3))
    objects.append(text(15,25,'A0 circuit draft. Global net labels connect across sheets. Confirm all review holds before fabrication.',1.5))
    for i,c in enumerate(cs):
        x=55.88+(i%6)*91.44;y=83.82+(i//6)*73.66
        # Large MCU gets a full cell; all blocks use actual KiCad library geometry.
        a=symbols[c['lib']]; ref=c['ref']; ps=[]; pins=pininfo(c['lib'])
        top=max(float(kid(pin,'at')[2]) for pin in pins)
        for k,v in [('Reference',ref),('Value',c['value']),('Footprint',c['fp']),('MPN',c['mpn']),('LCSC',c['lcsc']),('DesignNote',c['note'])]:
            py=y-top-7.62 if k=='Reference' else y-top-5.08
            ps.append(f'(property {q(k)} {q(v)} (at {x} {py} 0) {eff(1.27 if k=="Reference" else 1.05,"" if k in ("Reference","Value") else "(hide yes)")})')
        pp=[];donecoords=set()
        for p in pins:
            n=str(kid(p,'number')[1]);at=kid(p,'at');px=round(x+float(at[1]),5);py=round(y-float(at[2]),5);angle=float(at[3]);net=c['nets'][n]
            pp.append(f'(pin {q(n)} (uuid {uid(ref+"/pin/"+n)}))')
            if (px,py) in donecoords:continue
            donecoords.add((px,py))
            if net is None:
                objects.append(f'(no_connect (at {px} {py}) (uuid {uid(ref+"/nc/"+n)}))');continue
            rad=math.radians(angle);ex=round(px-5.08*math.cos(rad),5);ey=round(py+5.08*math.sin(rad),5)
            objects.append(f'(wire (pts (xy {px} {py})(xy {ex} {ey})) (stroke (width 0)(type default)) (uuid {uid(ref+"/wire/"+n)}))')
            # Global labels orient outward from each symbol edge.
            la=(angle+180)%360
            objects.append(f'(global_label {q(net)} (shape input) (at {ex} {ey} {la}) {eff(1.0,"(justify left)")} (uuid {uid(ref+"/label/"+n)}) (property "Intersheetrefs" "${{INTERSHEET_REFS}}" (at {ex} {ey} {la}) {eff(1,"(hide yes)")}))')
        objects.append(f'(symbol (lib_id {q("DragonV2:"+c["local_lib"])}) (at {x} {y} 0) (unit 1) (in_bom yes) (on_board yes) (dnp {"yes" if c["dnp"] else "no"}) (uuid {c["uuid"]}) '+''.join(ps+pp)+f'(instances (project "Dragon-V2" (path "/{rootuid}/{sheetuids[g]}" (reference {q(ref)}) (unit 1)))))')
    if g=='03-controller':
        for i,net in enumerate(['PD_VDD','GND','AGND','VIN_PD','+3V3','LED_5V','LED_5V_RAW','VBUS_FUSED']):
            x=40.64+(i%8)*73.66;y=350.52+(i//8)*15.24
            ref='#FLG'+str(i+1);ident=uid(ref)
            objects.append(f'(symbol (lib_id "DragonV2:power__PWR_FLAG") (at {x} {y} 0) (unit 1) (in_bom no) (on_board no) (dnp no) (uuid {ident}) (property "Reference" {q(ref)} (at {x} {y} 0) {eff(1.27,"(hide yes)")}) (property "Value" "PWR_FLAG" (at {x} {y-5.08} 0) {eff(1.27)}) (pin "1" (uuid {uid(ref+"pin")})) (instances (project "Dragon-V2" (path "/{rootuid}/{sheetuids[g]}" (reference {q(ref)}) (unit 1)))))')
            objects.append(f'(global_label {q(net)} (shape input) (at {x} {y} 0) {eff(1,"(justify left)")} (uuid {uid(ref+"label")}))')
    (OUT/f'{g}.kicad_sch').write_text(header(uid('page/'+g),g)+'(lib_symbols '+''.join(embedded)+')\n'+'\n'.join(objects)+')',encoding='utf-8')

root=[text(20,20,'DRAGON KINGDOM V2 - INTEGRATED USB-C MATRIX CONTROLLER',3),text(20,30,'N16R8 / 100-board target / new enclosure / 45 W input / ~35 W LED target',2),text(20,40,'A0 DEVELOPMENT ONLY - circuit and placement review; no production approval.',2)]
for i,g in enumerate(groups):
    x=25+(i%3)*125;y=65+(i//3)*55
    root.append(f'(sheet (at {x} {y}) (size 105 35) (stroke (width 0.254)(type default)) (fill (color 0 0 0 0)) (uuid {sheetuids[g]}) (property "Sheetname" {q(g)} (at {x} {y-1} 0) {eff(1.5,"(justify left bottom)")}) (property "Sheetfile" {q(g+".kicad_sch")} (at {x} {y+36} 0) {eff(1.27,"(justify left top)")}) (instances (project "Dragon-V2" (path "/{rootuid}" (page "{i+2}")))))')
root.extend([text(20,245,'Power: USB-C -> PD/reverse-blocking switch -> 3.3 V controller + gated 5 V matrix converter',1.8),text(20,254,'Assembly: fitted main PCB + preassembled matrix, microphone, NFC and side-touch harnesses',1.8),text(20,263,'Review: DESIGN-REVIEW.md; supplied panel/module geometry and continuous power remain unverified.',1.6)])
(OUT/'Dragon-V2.kicad_sch').write_text(header(rootuid,'Dragon Kingdom V2','A3')+'(lib_symbols)\n'+'\n'.join(root)+'(sheet_instances (path "/" (page "1"))))',encoding='utf-8')

# Compact placement is maintained separately from the schematic population.
exec(compile((P/'tools/compact_layout.py').read_text(encoding='utf-8'),
             str(P/'tools/compact_layout.py'),'exec'))
if args.route_critical:
    exec(compile((P/'tools/compact_critical_routing.py').read_text(encoding='utf-8'),
                 str(P/'tools/compact_critical_routing.py'),'exec'))
pcb.SaveBoard(str(OUT/'Dragon-V2.kicad_pcb'),b)
(OUT/'Dragon-V2.kicad_dru').write_text('''(version 1)
(rule "JAE internal locator to own copper - reviewed 0.25mm process target"
 (condition "A.memberOfFootprint('J1') && B.memberOfFootprint('J1')")
 (constraint edge_clearance (min 0.25mm)))
''',encoding='utf-8')
(OUT/'Dragon-V2.kicad_pro').write_text(json.dumps({'meta':{'filename':'Dragon-V2.kicad_pro','version':1},'board':{'design_settings':{'rules':{'min_clearance':.15,'min_track_width':.15,'min_via_diameter':.45,'min_through_hole_diameter':.2}}},'net_settings':{'classes':[{'name':'Default','clearance':.2,'track_width':.25,'via_diameter':.6,'via_drill':.3,'diff_pair_width':.15,'diff_pair_gap':.25,'diff_pair_via_gap':.25}],'meta':{'version':4}}},indent=2),encoding='utf-8')
(P/'design-data.json').write_text(json.dumps(components,indent=2),encoding='utf-8')
with (P/'BOM-DRAFT.csv').open('w',newline='',encoding='utf-8-sig') as f:
    w=csv.writer(f);w.writerow(['Reference','Value','MPN','LCSC','Footprint','DNP','Review note'])
    for c in components:w.writerow([c[k] for k in ['ref','value','mpn','lcsc','source_fp','dnp','note']])
print(f'Generated {len(components)} components, {len(nets)} nets, {len(groups)+1} schematic pages. PCB IS UNROUTED.')








