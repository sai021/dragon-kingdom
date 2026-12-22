"""Read-only public JLC assembly inventory snapshot, separate from allocation.

Only explicit identity/quantity fields are retained. Retail LCSC availability,
PCBWay procurement, lifecycle and assembly acceptance are not inferred.
"""
from pathlib import Path
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timezone
import argparse,json,urllib.request
P=Path(__file__).resolve().parents[1]
ap=argparse.ArgumentParser();ap.add_argument('--date',required=True);a=ap.parse_args()
parts=json.loads((P/'design-data.json').read_text());counts=Counter(x['lcsc'] for x in parts if x.get('lcsc') and not x['dnp'])
identities={x['lcsc']:x['mpn'] for x in parts if x.get('lcsc') and not x['dnp']}
def fetch(code):
    url='https://jlcpcb.com/api/overseas-pcb-order/v1/smtComponentShopCart/getComponentDetail?componentCode='+code
    row={'componentCode':code,'expected_MPN':identities[code],'required_100_plus_10percent':counts[code]*110,'source_url':url}
    try:
        with urllib.request.urlopen(url,timeout=25) as r:response=json.load(r)
        assert response.get('code')==200 and isinstance(response.get('data'),dict),'Detail unavailable'
        d=response['data']
        for key in ['componentModelEn','componentBrandEn','stockCount','overseasStockCount','canPresaleNumber','componentLibraryType']:row[key]=d.get(key)
        row['exact_MPN_match']=row['componentModelEn']==identities[code]
        available=row['canPresaleNumber'];row['available_covers_allowance']=available>=row['required_100_plus_10percent'] if isinstance(available,(int,float)) else None
    except Exception as exc:row['error']=str(exc)
    row['checked_at_UTC']=datetime.now(timezone.utc).isoformat()
    return row
with ThreadPoolExecutor(max_workers=4) as pool:rows=list(pool.map(fetch,sorted(identities)))
result={'client_local_date':a.date,'scope':'Public JLC assembly inventory, not retail LCSC stock or factory allocation',
        'stock_reserved':False,'PCBWay_procurement_verified':False,'lifecycle_verified':False,'parts':rows,
        'unique_codes':len(rows),'exact_matches':sum(x.get('exact_MPN_match',False) for x in rows),
        'below_110_board_allowance':[x['componentCode'] for x in rows if x.get('available_covers_allowance') is False],
        'errors':[x['componentCode'] for x in rows if 'error' in x]}
out=P/'checks'/f'assembly-inventory-{a.date}.json';out.write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({k:v for k,v in result.items() if k!='parts'},indent=2))
