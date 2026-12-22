"""Produce a complete sourcing worklist without treating a listing as approval."""
from pathlib import Path
from collections import Counter
import csv, json
p=Path(__file__).resolve().parents[1]
data=json.loads((p/'lcsc-compact-sourcing.json').read_text())
parts=json.loads((p/'design-data.json').read_text())
counts=Counter(c['mpn'] for c in parts if c['mpn'] and not c['dnp'])
snapshots={x['componentCode']:x for x in data.get('assembly_inventory_snapshots',[])}
fresh_files=sorted((p/'checks').glob('assembly-inventory-????-??-??.json'))
fresh=json.loads(fresh_files[-1].read_text()) if fresh_files else None
if fresh:snapshots.update({x['componentCode']:x for x in fresh['parts'] if 'error' not in x})
rows=[]
for c in parts:
    source=data['parts'].get(c['mpn'],{})
    virtual=c['ref'].startswith('NT') or c['ref'].startswith('TP')
    status='not_fitted' if c['dnp'] else 'pcb_feature' if virtual else source.get('status','unselected' if not c['mpn'] else 'not_yet_matched')
    needed=counts[c['mpn']]*110 if c['mpn'] and not c['dnp'] and not virtual else None
    reported=source.get('stock_reported')
    code=source.get('lcsc') or c.get('lcsc','')
    if source.get('lcsc') and c.get('lcsc'):assert source['lcsc']==c['lcsc'],(c['ref'],'Conflicting C-codes')
    snap=snapshots.get(code,{})
    if not virtual and not c['dnp'] and snap.get('exact_MPN_match') is True:
        status='exact_identity_confirmed_JLC_snapshot'
    rows.append({'Reference':c['ref'],'Value':c['value'],'MPN':c['mpn'],
        'LCSC':code,'Sourcing status':status,
        '100 boards plus 10 percent allowance':needed if needed is not None else '',
        'Reported quantity':reported if reported is not None else '',
        'JLC warehouse snapshot':snap.get('stockCount','unverified'),
        'JLC available snapshot':snap.get('canPresaleNumber','unverified'),
        'JLC snapshot date':snap.get('checked_at_UTC','historical snapshot'),
        'JLC available covers allowance':('yes' if snap['canPresaleNumber']>=needed else 'no') if needed is not None and isinstance(snap.get('canPresaleNumber'),(int,float)) else 'unverified',
        'Reported quantity covers allowance':('yes' if reported>=needed else 'no') if reported is not None and needed is not None else 'unverified',
        'LCSC URL':'https://www.lcsc.com/product-detail/'+code+'.html' if code else '',
        'Assembly availability':source.get('assembly_availability','unverified') if not virtual and not c['dnp'] else 'not applicable',
        'Lifecycle':source.get('lifecycle','unverified') if not virtual and not c['dnp'] else 'not applicable',
        'Evidence date':source.get('checked_date',data['checked_date']) if source else '',
        'Evidence URL':source.get('source_url',''),
        'Note':source.get('note','Select exact LCSC part and verify ratings/package') if not virtual else 'Manufactured PCB feature'})
with (p/'BOM-LCSC-REVIEW.csv').open('w',newline='',encoding='utf-8-sig') as f:
    writer=csv.DictWriter(f,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
summary={'policy':'All fitted purchased parts must be easily available from LCSC',
    'stock_evidence':data['evidence_type'],'counts':dict(Counter(r['Sourcing status'] for r in rows)),
    'sourcing_gate_passed':False,'assembly_availability_verified':False,
    'quantified_stock_rows':sum(r['Reported quantity']!='' for r in rows),
    'lifecycle_verified':False,
    'fresh_JLC_snapshot':str(fresh_files[-1].relative_to(p)) if fresh_files else None,
    'fresh_JLC_below_allowance':fresh.get('below_110_board_allowance',[]) if fresh else [],
    'reason':'Exact identities are selected; retail availability, lifecycle review, factory allocation and assembly quotation remain unverified. JLC snapshots are separate from LCSC retail and PCBWay sourcing.'}
(p/'checks/sourcing-review.json').write_text(json.dumps(summary,indent=2)+'\n')
print(json.dumps(summary,indent=2))
