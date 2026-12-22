"""Instantiate the reviewed compact protection proposal without hidden pin inference."""
proposal=json.loads((P/'COMPACT-PROTECTION-A0-12.json').read_text(encoding='utf-8'))
for item in proposal['components']:
    ref=item['reference'];g=item['group'];fp=item['footprint'];mpn=item.get('MPN') or ''
    nets=item['nets'];value=item['value'];note=item.get('note','See COMPACT-PROTECTION-A0-12.md; no physical qualification implied.')
    if ref.startswith('R'):
        two(ref,value,nets['1'],nets['2'],g,fp=fp,mpn=mpn,note=note)
    elif ref.startswith('C'):
        two(ref,value,nets['1'],nets['2'],g,'C',fp,mpn=mpn,note=note)
    elif ref.startswith('F'):
        two(ref,value,nets['1'],nets['2'],g,'Fuse',fp,mpn=mpn,note=note)
    else:
        pinlist=[]
        for number,name in item['pins'].items():
            typ='passive'
            if name in ['GND','GND_EP','VDD']:typ='power_in'
            if ref.startswith('U') and name=='IN':typ='power_in'
            if name in ['FLT_N','SPLYGD','AUXOFF','RESET_N']:typ='open_collector'
            if name in ['EN_UVLO','OVLO'] or name.startswith('SEL'):typ='input'
            if name=='NC':typ='no_connect'
            if ref=='U6' and name[0] in ['S','D'] and name[1:].isdigit():typ='bidirectional'
            pinlist.append((number,name,typ))
        url={'U14':'https://www.ti.com/lit/ds/symlink/tps25947.pdf',
             'U9':'https://www.ti.com/lit/ds/symlink/tps25948.pdf',
             'U6':'https://www.ti.com/lit/ds/symlink/tmux1511.pdf',
             'U12':'https://www.ti.com/lit/ds/symlink/tlv803e.pdf',
             'D1':'https://www.ti.com/lit/ds/symlink/tvs1800.pdf'}[ref]
        custom(mpn,pinlist,fp,url)
        add(ref,'DragonV2:'+mpn,value,nets,g,fp,mpn=mpn,note=note)
two('R32','0R','LED_ENABLE','BUCK_EN','04-led-converter',mpn='0603WAF0000T5E',
    note='Shared default-OFF MCU request. V2 firmware must verify actual PD contract before assertion and latch faults OFF until deliberate recovery.')
