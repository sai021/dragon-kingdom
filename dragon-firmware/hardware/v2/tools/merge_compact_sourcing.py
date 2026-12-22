"""Merge reviewed evidence, keeping assembly snapshots distinct from retail stock."""
from pathlib import Path
import json
p=Path(__file__).resolve().parents[1]
old=json.loads((p/'lcsc-sourcing.json').read_text())
out={'checked_date':'2026-10-29','evidence_type':'A0-12 reviewed public evidence; JLC warehouse/available snapshots are not retail stock or PCBWay allocation.',
     'parts':old['parts'],'reference_selections':{},'assembly_inventory_snapshots':[]}
def walk(obj):
    if isinstance(obj,list):
        for x in obj:walk(x)
    elif isinstance(obj,dict):
        mpn=obj.get('mpn') or obj.get('MPN');code=obj.get('lcsc') or obj.get('LCSC')
        if mpn and code:
            prior=out['parts'].get(mpn,{})
            out['parts'][mpn]={**prior,'lcsc':code,'checked_date':'2026-10-29',
                              'status':'listing_found','source_url':'https://www.lcsc.com/product-detail/'+code+'.html',
                              'primary_source':obj.get('primary',prior.get('primary_source','')),
                              'assembly_availability':'See distinct A0-12 inventory snapshots; not allocated',
                              'lifecycle':prior.get('lifecycle','unverified')}
        for x in obj.values():
            if isinstance(x,(dict,list)):walk(x)
for filename in ['COMPACT-SOURCING-A0-12.json','COMPACT-BUCK-A0-12.json','COMPACT-PROTECTION-A0-12.json']:
    doc=json.loads((p/filename).read_text());walk(doc)
    out['assembly_inventory_snapshots']+=doc.get('inventory',[])
out['parts']['PTS810SJM250SMTRLFS']={
    'lcsc':'C116501','manufacturer':'C&K','status':'listing_found','checked_date':'2026-10-29',
    'source_url':'https://www.lcsc.com/product-detail/C116501.html',
    'primary_source':'https://www.ckswitches.com/media/1476/pts810.pdf',
    'assembly_availability':'JLC snapshot592 available, not allocated;PCBWay procurement unconfirmed',
    'lifecycle':'current manufacturer orderable, explicit lifecycle unverified',
    'note':'Compact reset/boot switch;nativePTS810 land independently compared with2026manufacturer drawing.'}
# Explicit selection guards are maintained separately from population generation.
for ref,value,fp,mpn in [
    ('U4','TPS56838RPAR','Local:TI_RPA0010A_TPS5683x','TPS56838RPAR'),
    ('R22','68.1k 0.1% 25ppm','Resistor_SMD:R_0603_1608Metric','RT0603BRD0768K1L'),
    ('R26','1.69k 0.1% 25ppm','Resistor_SMD:R_0603_1608Metric','RT0603BRD071K69L'),
    ('R23','10k 0.1% 25ppm','Resistor_SMD:R_0603_1608Metric','RT0603BRD0710KL')]:
    out['reference_selections'][ref]={'expected_value':value,'expected_footprint':fp,'mpn':mpn}
(p/'lcsc-compact-sourcing.json').write_text(json.dumps(out,indent=2)+'\n')
print('Merged compact evidence; no stock allocation or sourcing approval asserted.')
