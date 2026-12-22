from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor, white
import xml.etree.ElementTree as ET
from pathlib import Path
out=Path(__file__).parent
root=ET.parse(out/'netlist.xml')
nets={}
for n in root.findall('.//nets/net'):
 for node in n.findall('node'): nets[(node.get('ref'),node.get('pin'))]=n.get('name')
c=canvas.Canvas(str(out/'Dragon-readable-circuit.pdf'),pagesize=(1200,850))
ink=HexColor('#173049'); blue=HexColor('#007b83'); muted=HexColor('#516273')
def text(x,y,t,size=15,bold=False,color=ink):
 c.setFillColor(color);c.setFont('Helvetica-Bold' if bold else 'Helvetica',size);c.drawString(x,850-y,t)
def line(x,y,x2,y2):
 c.setStrokeColor(blue);c.setLineWidth(1.8);c.line(x,850-y,x2,850-y2)
def dot(x,y):
 c.setFillColor(blue);c.circle(x,850-y,3,stroke=0,fill=1)
def box(x,y,w,h):
 c.setFillColor(HexColor('#f4f7fa'));c.setStrokeColor(HexColor('#c7d3df'));c.roundRect(x,850-y-h,w,h,8,fill=1,stroke=1)
def start(title,sub,page):
 c.setFillColor(white);c.rect(0,0,1200,850,fill=1,stroke=0)
 text(40,50,title,28,True);text(40,80,sub,14,color=muted)
 line(40,102,1160,102)
 text(40,817,'DragonV1SuperSimple | Readable redraw of saved KiCad connectivity | 24 November 2026',11,color=muted)
 text(1120,817,str(page)+'/3',12)
def conn(ref,title,x,y,pins,w=320):
 box(x,y,w,55+len(pins)*26);text(x+15,y+26,ref+'  '+title,18,True)
 for i,p in enumerate(pins):
  n=nets[(ref,str(p))];n='NC (unconnected)' if n.startswith('unconnected-') else n
  text(x+15,y+56+i*26,str(p),13,True);text(x+62,y+56+i*26,n,14)
def resistor(x,y,ref,value):
 line(x,y,x+22,y);c.setStrokeColor(ink);c.setFillColor(white);c.rect(x+22,850-y-8,56,16,fill=1,stroke=1);line(x+78,y,x+100,y)
 text(x+20,y-20,ref+'  '+value,14,True)
def cap(x,y,ref,value):
 line(x,y,x,y+24);line(x-16,y+24,x+16,y+24);line(x-16,y+32,x+16,y+32);line(x,y+32,x,y+65)
 text(x+24,y+28,ref+'  '+value,14,True);text(x-15,y+88,'GND',13)
def branch_to_gnd(x,y,ref,val):
 line(x,y,x,y+28);c.setStrokeColor(ink);c.setFillColor(white);c.rect(x-8,850-y-80,16,52,fill=1,stroke=1);line(x,y+80,x,y+100)
 text(x+20,y+58,ref+'  '+val,14,True);text(x-15,y+122,'GND',13)
start('1. Power and USB-C','One shared +5V rail. There is no power-source isolation on this carrier.',1)
conn('J1','USB-C power input',40,130,['A4','A9','B4','B9','A5','B5'],340)
text(55,375,'Ground pins + shell: GND',14)
text(55,402,'D+, D-, SBU1 and SBU2: unconnected',13)
conn('J6','External 5V wire pads',40,455,['1','2'],340)
text(55,590,'J6 connector DNP; customer solders wires.',13)
text(465,150,'+5V (same net everywhere)',19,True)
line(465,178,1120,178)
for x,label in [(500,'J1 VBUS'),(685,'J6.1'),(860,'U1.1'),(1080,'J2.3')]:
 dot(x,178);line(x,178,x,210);text(x-20,235,label,15,True)
dot(700,178);line(700,178,700,280);cap(700,280,'C1','1000uF / 10V')
text(465,410,'C1 selected: KNSCHA C5246577',17,True)
text(465,438,'Positive = +5V; negative = GND.',15)
text(465,466,'PCB view: negative stripe faces RIGHT.',15)
text(465,520,'J1 CC1',15);line(550,515,600,515);resistor(600,515,'R1','5.1k');line(700,515,780,515);text(790,520,'GND',15)
text(465,585,'J1 CC2',15);line(550,580,600,580);resistor(600,580,'R2','5.1k');line(700,580,780,580);text(790,585,'GND',15)
box(40,660,1120,116)
text(60,690,'Power notes',17,True)
text(60,718,'The SuperMini supplies +3V3 from U1.3 to the light, touch, NFC and microphone circuits.',15)
text(60,746,'Never connect laptop USB and external/main power simultaneously. CC resistors do not establish USB 5A capability.',14)
c.showPage()
start('2. ESP32-C3 and analogue sensing','U1 numbers below are carrier header pins. GPIO numbers refer to the pictured ESP32-C3 SuperMini.',2)
conn('U1','SuperMini carrier header',40,130,[str(i) for i in range(1,17)],390)
gpios={4:'4',5:'3',6:'2',7:'1',8:'0',9:'5',10:'6',11:'7',12:'8',13:'9',14:'10',15:'20',16:'21'}
for p,g in gpios.items():text(340,186+(p-1)*26,'IO'+g,12,color=muted)
text(55,642,'U1 is DNP at factory; customer fits module/pins.',13)
text(490,155,'5V voltage sensing',20,True)
text(490,212,'+5V',16,True);line(540,207,570,207);resistor(570,207,'R4','100k');line(670,207,1020,207)
dot(730,207);branch_to_gnd(730,207,'R5','20k');dot(930,207);cap(930,207,'C2','100nF')
text(750,185,'VBUS_ADC',15,True);text(1030,212,'U1.7 / IO1',14)
text(490,370,'Divider: 5.00V input gives approximately 0.833V at IO1.',15)
text(490,435,'Ambient light sensing',20,True)
text(490,492,'+3V3',16,True);line(550,487,570,487);resistor(570,487,'LDR1','GL5528');line(670,487,1020,487)
dot(730,487);branch_to_gnd(730,487,'R6','10k');dot(930,487);cap(930,487,'C3','100nF')
text(750,465,'LIGHT_ADC',15,True);text(1030,492,'U1.8 / IO0',14)
text(490,650,'LDR1 is customer fitted. C2/C3 filter the ADC signals.',15)
box(40,700,1120,76);text(60,730,'Module orientation: match the actual 5V / GND / 3V3 pins.',17,True)
text(60,755,'The old C3:FLIP silkscreen is misleading. Pictured C3 fits component side up, USB toward the carrier top.',14)
c.showPage()
start('3. Matrix, touch, NFC and microphone','Matching net names connect electrically, even where no continuous wire is drawn between sections.',3)
conn('J2','Matrix wire pads',40,130,['1','2','3'],320)
text(400,156,'U1.5 / C3 IO3',16,True);line(400,180,540,180);resistor(540,180,'R3','330R');line(640,180,800,180)
text(400,207,'LED_DATA',14);text(670,207,'LED_DIN -> J2.2',14)
text(400,245,'J2 is DNP; customer solders wires.',14)
text(400,272,'Direct 3.3V data: confirm against actual matrix revision.',14)
conn('J3','Touch sensor header',40,325,['1','2','3'],320)
text(400,353,'TOUCH_OUT -> U1.6 / C3 IO2',16,True)
text(400,384,'C4: 100nF between +3V3 and GND.',15)
text(400,415,'Factory-fitted right-angle header, pins point LEFT.',14)
conn('J4','NFC (PN532)',40,520,['1','2','3','4'],320)
text(400,545,'J4.3 -> U1.12 / C3 IO8',16,True)
text(400,575,'J4.4 -> U1.13 / C3 IO9',16,True)
text(400,610,'R7: 4.7k from NFC_SDA_TX to +3V3.',15)
text(400,640,'R8: 4.7k from NFC_SCL_RX to +3V3.',15)
text(400,670,'C5: 100nF between +3V3 and GND.',15)
conn('J5','Microphone (INMP441)',830,325,['1','2','3','4','5','6'],330)
text(840,565,'SCK -> U1.11 / C3 IO7',15)
text(840,594,'WS -> U1.14 / C3 IO10',15)
text(840,623,'SD -> U1.15 / C3 IO20',15)
text(840,657,'R9: 100k, MIC_SD to GND.',14)
text(840,685,'C6: 100nF, +3V3 to GND.',14)
box(40,725,1120,58);text(60,750,'J4/J5 are factory fitted. Module wiring and firmware support must match these pin assignments.',14)
text(60,772,'This drawing explains connectivity; it does not establish physical current ratings or production readiness.',13)
c.showPage();c.save()
print('Created 3-page readable circuit from native netlist; header pin nets generated directly from XML.')
