"""Compact A0-12 power blocks; shared generator supplies construction helpers."""
g='04-led-converter'
custom('TPS56838RPAR',[(1,'EN','input'),(2,'FB','input'),(3,'AGND','power_in'),(4,'PG','open_collector'),
       (5,'SS','passive'),(6,'SW','passive'),(7,'BOOT','passive'),(8,'VIN','power_in'),(9,'PGND','power_in'),(10,'MODE','passive')],
       'Local:TI_RPA0010A_TPS5683x','https://www.ti.com/lit/ds/symlink/tps56837.pdf')
add('U4','DragonV2:TPS56838RPAR','TPS56838RPAR',
    {1:'BUCK_EN',2:'BUCK_FB',3:'AGND',4:'BUCK_PGOOD',5:'BUCK_SS',6:'BUCK_SW',7:'BUCK_BOOT',8:'VIN_PD',9:'GND',10:'BUCK_MODE'},g,
    mpn='TPS56838RPAR',note='FCCM8A integrated converter,500kHz,30.1k high current-limit MODE.7A thermal/load-transient qualification required.')
two('L2','3.3uH','BUCK_SW','LED_5V_RAW',g,'L','Local:Coilank_APS0770',mpn='APS0770M3R3F',
    note='Coilank APS-F: 3.3uH +/-20%, DCRmax9.42mOhm25C; Isat19.4A TYP at40pct drop, Irms15.1A TYP at40C rise; 7mm max height. Hot bias/core loss and assembled 7A thermal qualification remain open.')
for ref in ['C15','C16','C17']:cap(ref,'10u 50V','VIN_PD',g,C1210)
cap('C21','100n','VIN_PD',g)
two('C18','100n','BUCK_BOOT','BUCK_SW',g,'C')
two('C19','47n','BUCK_SS','AGND',g,'C',mpn='CL10B473KB8NNNC')
for ref in ['C31','C32','C33','C34','C35','C36']:cap(ref,'10u 50V','LED_5V_RAW',g,C1210)
two('R20','10k','BUCK_EN','GND',g,note='DefaultOFF;GPIOresetpulls cannot enable the converter.')
two('R21','30.1k','BUCK_MODE','AGND',g,mpn='0603WAF3012T5E',note='High valley limit;10k low-limit mode is not approved at7A.')
two('R22','68.1k 0.1% 25ppm','FB_SENSE','FB_MID',g,mpn='RT0603BRD0768K1L')
two('R26','1.69k 0.1% 25ppm','FB_MID','BUCK_FB',g,mpn='RT0603BRD071K69L',note='Series69.79k total preserves~4.7874V.0R factoryoption gives4.686V only after matrix-voltage review.')
two('R23','10k 0.1% 25ppm','BUCK_FB','AGND',g,mpn='RT0603BRD0710KL')
two('R24','10k','BUCK_PGOOD','+3V3',g)
two('R30','0R','LED_5V_RAW','FB_SENSE',g,mpn='0603WAF0000T5E',note='Loop-injection link;default0R. Network analyzer substitution requires revised DC setpoint calculation.')
two('C20','150p C0G','FB_SENSE','BUCK_FB',g,'C',mpn='CL10C151JB8NNNC',note='Feed-forward reference starting value;attached panel capacitance must be included in stability testing.')
add('NT1','Device:NetTie_2','AGND Kelvin tie',{1:'AGND',2:'GND'},g,'NetTie:NetTie-2_SMD_Pad0.5mm',
    note='Quiet analog return to controller ground;no load current through AGND.')

# Protection/telemetry proposal is integrated explicitly here once the independent
# pin/threshold review is complete. Do not generate an incomplete power path.
exec(compile((P/'tools/compact_protection_components.py').read_text(encoding='utf-8'),
             str(P/'tools/compact_protection_components.py'),'exec'))
