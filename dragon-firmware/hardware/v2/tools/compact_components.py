"""A0-12 compact controller population; executed by build_design.py.

References retained where their function remains. Historical A0-11 power
components are intentionally absent. Reviewed protection/buck blocks are
loaded from their explicit local proposals, never inferred from package names.
"""
g='01-usb-entry'
add('J1','Connector:USB_C_Receptacle_USB2.0_16P','USB-C POWER + USB2',
    {'A1':'GND','A4':'VBUS_RAW','A5':'CC1','A6':'USB_DP_CONN','A7':'USB_DM_CONN','A9':'VBUS_RAW','A12':'GND',
     'B1':'GND','B4':'VBUS_RAW','B5':'CC2','B6':'USB_DP_CONN','B7':'USB_DM_CONN','B9':'VBUS_RAW','B12':'GND','SH':'GND'},g,
    'Connector_USB:USB_C_Receptacle_JAE_DX07S016JA1R1500',mpn='DX07S016JA1R1500',
    note='45W/3A input. Controlled JAE land retained;0.60mm locator-slot process needs factory acceptance.')
cap('C1','4.7u 50V X7R','VBUS_RAW',g,C1210)
add('D3','Power_Protection:TPD2EUSB30','TPD2EUSB30',{1:'USB_DP_CONN',2:'USB_DM_CONN',3:'GND'},g,mpn='TPD2EUSB30DRTR')
two('R5','22R','USB_DP_CONN','USB_DP',g,mpn='0603WAF220JT5E')
two('R6','22R','USB_DM_CONN','USB_DM',g,mpn='0603WAF220JT5E')

g='02-pd-control'
add('U1','Interface_USB:STUSB4500QTR','STUSB4500QTR',
    {1:'CC1',2:'CC1',4:'CC2',5:'CC2',6:'PD_RESET',7:'I2C_SCL',8:'I2C_SDA',9:'PD_DISCH',10:'GND',12:'GND',13:'GND',
     14:'PD_OK3_N',18:'PD_VBUS_SENSE',19:'PD_ALERT_N',21:'PD_1V2',22:'GND',23:'PD_2V7',24:'PD_VDD',25:'GND'},g,
    mpn='STUSB4500QTR',note='Factory-program15V3A sink PDO;LED permission requires actual sufficient contract, not merely a power-good flag.')
two('D4','BAT54WS','PD_VDD','VIN_PD',g,'D_Schottky','Diode_SMD:D_SOD-323',mpn='BAT54WS-7-F')
cap('C4','1u 50V','PD_VDD',g,C0805)
for ref,rail in [('C5','PD_1V2'),('C6','PD_2V7')]:cap(ref,'1u',rail,g)
for ref in ['R7','R8']:
    two(ref,'3k 0.25W','VIN_PD','PD_VBUS_SENSE',g,fp='Resistor_SMD:R_1206_3216Metric',mpn='RC1206FR-073KL',
        note='Parallel1.5k discharge;verify protected-rail15V-to5V timing.')
two('R4','1k 0.5W','VIN_PD','PD_DISCH',g,fp='Resistor_SMD:R_2010_5025Metric',mpn='RC2010FK-071KL')
for ref,value,a,b in [('R9','100k','PD_RESET','GND'),('R11','10k','PD_OK3_N','+3V3'),('R13','10k','PD_ALERT_N','+3V3'),
                       ('R14','4.7k','I2C_SCL','+3V3'),('R15','4.7k','I2C_SDA','+3V3')]:two(ref,value,a,b,g)

g='03-controller'
add('U2','Regulator_Switching:AP63203WU','AP63203WU-7',
    {1:'+3V3',2:'VIN_PD',3:'VIN_PD',4:'GND',5:'LOGIC_SW',6:'LOGIC_BST'},g,mpn='AP63203WU-7',
    note='2A logic buck;3.3V system allocation initially1A. It operates at defaultUSB5V with LEDs disabled.')
two('C8','100n','LOGIC_BST','LOGIC_SW',g,'C')
two('L1','4.7uH','LOGIC_SW','+3V3',g,'L','Local:TDK_SPM6530T',mpn='SPM6530T-4R7M',
    note='Retained reviewed land pending compact logic-inductor qualification;do not silently change Isat.')
cap('C9','10u 50V','VIN_PD',g,C1210)
for ref in ['C10','C11']:cap(ref,'22u 25V X5R','+3V3',g,C0805)
add('U3','RF_Module:ESP32-S3-WROOM-1','ESP32-S3-WROOM-1-N16R8',
    {1:'GND',2:'+3V3',3:'ESP_EN',4:'I2C_SDA',5:'I2C_SCL',6:'MIC_BCLK',7:'MIC_WS',8:'NFC_CS_N',9:'NFC_IRQ_N',10:'NFC_RESET_N',
     11:'PD_ALERT_N',12:'LIGHT_ADC',13:'USB_DM',14:'USB_DP',17:'LED_VOLT_ADC',18:'INPUT_IMON_ADC',19:'NFC_MISO',20:'LED_DATA_3V3',
     21:'TOUCH_OUT',22:'LED_ENABLE',23:'PD_OK3_N',24:'POWER_ALERT_N',25:'BUCK_PGOOD',27:'BOOT_N',31:'PD_RESET',32:'MIC_SD',
     33:'NFC_SCK',34:'NFC_MOSI',35:'EFUSE_PGOOD',36:'UART_RX',37:'UART_TX',38:'NTC_ADC',39:'LED_IMON_ADC',40:'GND',41:'GND'},g,
    mpn='ESP32-S3-WROOM-1-N16R8',note='ADC1 GPIO1/2/8/9/10 assigned telemetry/light/NTC. GPIO35/36/37 reserved for octalPSRAM;straps unused exceptBOOT. A0-12firmware pinmap differs.')
two('R18','10k','ESP_EN','+3V3',g)
# U12 supplies reset timing; an EN capacitor would delay its brownout assertion.
two('R19','10k','BOOT_N','+3V3',g)
cap('C13','10u 25V X5R','+3V3',g,C0805)
cap('C14','100n','+3V3',g)
for ref,net in [('SW1','ESP_EN'),('SW2','BOOT_N')]:
    add(ref,'Switch:SW_Push','RESET' if ref=='SW1' else 'BOOT',{1:net,2:'GND'},g,'Button_Switch_SMD:SW_SPST_PTS810',mpn='PTS810SJM250SMTRLFS')
conn('J2','FACTORY UART',['+3V3','GND','UART_TX','UART_RX','ESP_EN','BOOT_N'],g,'Local:Factory_UART_Pogo_2x03',
     note='Unfitted six-pad programming fixture;no purchase item.')['dnp']=True

# U4 converter and U14/U9/U6 protection/ADC isolation are supplied below from
# independently reviewed A0-12 blocks. Their files are checked before generation.
exec(compile((P/'tools/compact_power_components.py').read_text(encoding='utf-8'),
             str(P/'tools/compact_power_components.py'),'exec'))

g='06-led-output'
custom('SN74LVC1T45DBVR',[(1,'VCCA','power_in'),(2,'GND','power_in'),(3,'A','input'),(4,'B','output'),(5,'DIR','input'),(6,'VCCB','power_in')],
       'Package_TO_SOT_SMD:SOT-23-6','https://www.ti.com/lit/ds/symlink/sn74lvc1t45.pdf')
add('U7','DragonV2:SN74LVC1T45DBVR','SN74LVC1T45DBVR',
    {1:'+3V3',2:'GND',3:'LED_DATA_3V3',4:'LED_DATA_BUF',5:'+3V3',6:'LED_5V'},g,mpn='SN74LVC1T45DBVR',
    note='Retained specifiedIoff/zero-rail isolation. DIN pulldown defines off state.')
cap('C42','100n','LED_5V',g)
cap('C51','100n','+3V3',g)
two('R38','330R','LED_DATA_BUF','LED_DIN',g,mpn='0603WAF3300T5E')
two('R39','100k','LED_DATA_3V3','GND',g)
two('R56','100k','LED_DIN','GND',g)
conn('J3','MATRIX POWER',['LED_5V','GND'],g,'Connector_JST:JST_VH_B2P-VH_1x02_P3.96mm_Vertical',
     note='Single10A-ratedVH circuit with16AWG factory harness. FactoryYsplit to two matrix feeds;sample contact/temperature verification required.')['mpn']='B2P-VH(LF)(SN)'
conn('J5','MATRIX DATA',['LED_DIN','GND'],g,'Connector_JST:JST_PH_S2B-PH-K_1x02_P2.00mm_Horizontal',
     note='Signal only;never carriesLEDpower.')['mpn']='S2B-PH-K-S(LF)(SN)'

g='07-peripherals'
two('LDR1','GL5528','+3V3','LIGHT_ADC',g,'R_Photo','Local:JCHL_GL5528_P3.4mm',mpn='GL5528(10-20)',
    note='3.4mm leadpitch;factory forming/ambient calibration and matrix-light shielding required.')
two('R40','10k 1%','LIGHT_ADC','GND',g)
cap('C43','100n','LIGHT_ADC',g)
two('R37','10k 1%','+3V3','NTC_ADC',g)
two('TH1','10k B3950','NTC_ADC','GND',g,'Thermistor_NTC',mpn='CMFA 103F3950',note='Locate beside main converter;pilot determines thermal derating.')
cap('C41','100n','NTC_ADC',g)
gh='Connector_JST:JST_GH_SM{n:02d}B-GHS-TB_1x{n:02d}-1MP_P1.25mm_Horizontal'
conn('J6','INMP441',['+3V3','GND','MIC_BCLK','MIC_WS','MIC_SD','MIC_LR'],g,gh.format(n=6),
     note='FactoryGH-to-module harness;PCB pin order unchanged;local module bypass still required.')['mpn']='SM06B-GHS-TB(LF)(SN)'
two('R41','10k','MIC_LR','GND',g)
cap('C44','100n','+3V3',g)
conn('J7','PN532 SPI',['+3V3','GND','NFC_SCK','NFC_MOSI','NFC_MISO','NFC_CS_N','NFC_IRQ_N','NFC_RESET_N'],g,gh.format(n=8),
     note='Factoryharness includesauxiliaryRSTPD_N;never driveRSTOUT. SeeMODULE-HARNESSES.md.')['mpn']='SM08B-GHS-TB(LF)(SN)'
for ref,net in [('R42','NFC_CS_N'),('R43','NFC_IRQ_N'),('R44','NFC_RESET_N')]:two(ref,'10k',net,'+3V3',g)
cap('C45','10u 25V X5R','+3V3',g,C0805)
conn('J8','TTP223 SIDE',['GND','TOUCH_OUT','+3V3'],g,gh.format(n=3),
     note='FactoryGH-to-touchboard harness;side module is independently supported.')['mpn']='SM03B-GHS-TB(LF)(SN)'
two('R45','100k','TOUCH_OUT','GND',g)
cap('C46','100n','+3V3',g)
for n,net in enumerate(['GND','VIN_PD','+3V3','LED_5V','LED_ENABLE','I2C_SDA','I2C_SCL','PD_OK3_N','NTC_ADC'],1):
    add('TP'+str(n),'Connector:TestPoint',net,{1:net},g,'Local:Factory_TestPoint_D1.5mm',note='Factory1.0mm probe;1.5mm exposed pad. Confirm fixture alignment/access.')
